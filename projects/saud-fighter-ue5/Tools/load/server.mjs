/* The live API under load: Tools/api/server.mjs on a free port of 127.0.0.1,
   with its own temporary copy of the balance and its own save folder, then
   100 and 1000 clients.

     node server.mjs PROJECT WORKDIR VERDICTS [--timed]

   Run by run.sh. In a round every client opens the live socket, fetches the
   config, is told when a number changes, fetches the new one, writes a save
   and reads it back. Then the server is stopped and started again under 100
   clients, and every save written is read once more. Needs Node 22 (its own
   WebSocket); nothing is installed, and nothing outside WORKDIR is written
   but the verdict. */
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { appendFileSync, copyFileSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:net';
import { join } from 'node:path';

const [PROJECT, WORK, VERDICTS] = process.argv.slice(2);
const TIMED = process.argv.includes('--timed');
const CONFIG = join(WORK, 'config.json'), SAVES = join(WORK, 'saves');
const PATIENCE = 60000;                  // ms: a step that takes longer has lost something

const sleep = ms => new Promise(r => setTimeout(r, ms));
const now = () => performance.now();
const ms = since => `${Math.round(now() - since)} ms`;
const problems = [];
const written = new Map();               // save id -> the text written
let port = 0, base = '', child = null, errors = '', revision = '';

/* a step's promise, or an error when it has not settled in time */
function patiently(promise, what){
  let timer;
  const late = new Promise((_, no) => { timer = setTimeout(() => no(new Error(what + ' took over ' + PATIENCE / 1000 + ' s')), PATIENCE); });
  return Promise.race([promise, late]).finally(() => clearTimeout(timer));
}

/* how many of the steps came out true; the first that did not says why */
async function count(steps, what){
  const done = await Promise.allSettled(steps.map(s => patiently(s, what)));
  const good = done.filter(d => d.status === 'fulfilled' && d.value === true).length;
  if(good !== steps.length){
    const why = done.find(d => d.status === 'rejected')?.reason;
    problems.push(`${what}: ${good} of ${steps.length}` + (why ? ` (${why.cause?.code || why.message})` : ''));
  }
  return good;
}

/* ------------------------------------------------------------- the server */
const freePort = () => new Promise((ok, no) => {
  const s = createServer().on('error', no);
  s.listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); });
});

async function start(){
  // an environment of its own: no SAVE_TOKEN, no portal, nothing of the caller's
  child = spawn(process.execPath, [join(PROJECT, 'Tools/api/server.mjs')], {
    env: { PATH: process.env.PATH, PORT: String(port), HOST: '127.0.0.1', SAUD_CONFIG: CONFIG, SAUD_SAVES: SAVES },
    stdio: ['ignore', 'ignore', 'pipe']
  });
  child.stderr.on('data', d => { errors += d; });
  for(let i = 0; i < 100; i++){
    if(child.exitCode !== null) break;
    try { if((await fetch(base + '/health')).ok) return; } catch(e){ /* not up yet */ }
    await sleep(100);
  }
  throw new Error('the server did not answer: ' + errors.split('\n')[0]);
}

async function stop(){
  if(!child || child.exitCode !== null || child.signalCode !== null) return;
  const gone = new Promise(ok => child.once('exit', (code, signal) => ok(signal || code)));
  child.kill('SIGTERM');
  const how = await Promise.race([gone, sleep(10000).then(() => 'late')]);
  if(how === 'late'){ child.kill('SIGKILL'); await gone; problems.push('the server did not stop on SIGTERM in 10 s'); }
  else if(how !== 0) problems.push('the server left with ' + how);
}
process.on('exit', () => { if(child && child.exitCode === null) child.kill('SIGKILL'); });
for(const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => process.exit(130));

/* what the exporter does when a number changes: a new Revision (the content's
   own hash, export.mjs) and a new GeneratedAt, the file put in place whole */
function exportAgain(change){
  const { Revision, GeneratedAt, ...body } = JSON.parse(readFileSync(CONFIG, 'utf8'));
  change(body);
  body.Revision = createHash('sha256').update(JSON.stringify(body)).digest('hex').slice(0, 16);
  body.GeneratedAt = new Date().toISOString();
  writeFileSync(CONFIG + '.new', JSON.stringify(body, null, 2) + '\n');
  renameSync(CONFIG + '.new', CONFIG);
  return body.Revision;
}

/* ------------------------------------------------------------- the clients */
function client(){
  const c = { told: [], hear: () => {}, gone: null };
  c.open = () => new Promise((ok, no) => {
    const ws = c.ws = new WebSocket(`ws://127.0.0.1:${port}/v1/live`);
    let left;
    c.gone = new Promise(r => { left = r; });
    ws.onmessage = e => {
      const m = JSON.parse(e.data);
      if(m.Type === 'hello') ok(m.Revision === revision);
      if(m.Type === 'revision'){ c.told.push(m.Revision); c.hear(); }
    };
    ws.onerror = () => no(new Error('the live socket failed'));
    ws.onclose = () => { left(true); no(new Error('the live socket closed')); };
  });
  return c;
}

/* the config, byte for byte as it is on disk, under its own revision */
async function wholeConfig(disk){
  const r = await fetch(base + '/v1/config');
  const text = await r.text();
  return r.status === 200 && r.headers.get('etag') === `"${revision}"` && text === disk;
}

async function savedBack(id){
  const r = await fetch(`${base}/v1/saves/${id}`);
  return r.status === 200 && (await r.text()) === written.get(id);
}

async function writeAndRead(id, i){
  const text = JSON.stringify({ SchemaVersion: 1, Progress: { Experience: 1000 + i, CurrentStage: 'BaytAlDarb', Id: id } });
  const r = await fetch(`${base}/v1/saves/${id}`, { method: 'PUT', body: text });
  const j = await r.json();
  if(r.status !== 201 || j.bytes !== Buffer.byteLength(text)) return false;
  written.set(id, text);
  return savedBack(id);
}

const health = async () => (await fetch(base + '/health')).json();

async function round(n){
  const clients = Array.from({ length: n }, client);
  let t = now();
  const on = await count(clients.map(c => c.open()), `${n} clients, connected`);
  const times = [`connect ${ms(t)}`];
  const live = (await health()).live;
  if(live !== n) problems.push(`${n} clients: the server counts ${live} on the socket`);

  t = now();
  const disk = readFileSync(CONFIG, 'utf8');
  const whole = await count(clients.map(() => wholeConfig(disk)), `${n} clients, got the config whole`);
  times.push(`config ${ms(t)}`);

  const waits = clients.map(c => new Promise(ok => { c.hear = () => ok(now()); }));
  t = now();
  revision = exportAgain(b => { b.Attacks[0].Damage += 1; });
  const heard = [];
  await count(waits.map((w, i) => w.then(at => { heard.push(at - t); return clients[i].told[0] === revision; })), `${n} clients, told of the change`);
  await sleep(700);                              // a second telling would have come by now
  const told = clients.filter(c => c.told.length === 1 && c.told[0] === revision).length;
  if(told !== n) problems.push(`${n} clients: ${told} told exactly once`);
  heard.sort((a, b) => a - b);
  times.push(`told after ${Math.round(heard[heard.length >> 1] ?? 0)} ms at the middle, ${Math.round(heard.at(-1) ?? 0)} at the last (the file is looked at every 500)`);

  const after = readFileSync(CONFIG, 'utf8');
  const again = await count(clients.map(() => wholeConfig(after)), `${n} clients, got the new config`);

  t = now();
  const saves = await count(clients.map((_, i) => writeAndRead(`load-${n}-${i}`, i)), `${n} clients, save written and read back`);
  times.push(`saves ${ms(t)}`);

  for(const c of clients) c.ws.close();
  for(let i = 0; i < 100 && (await health()).live > 0; i++) await sleep(50);
  const left = (await health()).live;
  if(left) problems.push(`${n} clients: ${left} still counted after they left`);

  console.log(`  ${String(n).padStart(4)} clients: ${on} connected, ${whole} got the config whole, ${told} told once of a changed number,` +
              ` ${again} got the new one, ${saves} saves read back`);
  if(TIMED) console.log('          ' + times.join('; '));
}

async function restart(){
  const clients = Array.from({ length: 100 }, client);
  await count(clients.map(c => c.open()), 'before the restart, connected');
  let t = now();
  await stop();
  const down = ms(t);
  const saw = await count(clients.map(c => c.gone), 'clients that saw the server go');
  t = now();
  await start();
  const up = ms(t);
  const back = clients.map(client);
  t = now();
  const on = await count(back.map(c => c.open()), 'after the restart, connected with the same revision');
  const reconnect = ms(t);
  const disk = readFileSync(CONFIG, 'utf8');
  const whole = await count(back.map(() => wholeConfig(disk)), 'after the restart, got the config whole');
  t = now();
  const kept = await count([...written.keys()].map(savedBack), 'after the restart, saves read back');
  const read = ms(t);
  for(const c of back) c.ws.close();
  console.log(`  restart, 100 on: ${saw} saw it go, ${on} back on the same revision, ${whole} got the config whole,` +
              ` ${kept} of ${written.size} saves read back`);
  if(TIMED) console.log(`          stopped in ${down}; answering again in ${up}; all back in ${reconnect}; ${kept} saves in ${read}`);
}

console.log('SERVER, Tools/api/server.mjs on 127.0.0.1, with its own temporary copy of the balance and save folder.');
try {
  mkdirSync(WORK, { recursive: true });
  copyFileSync(join(PROJECT, 'Content/Data/config.json'), CONFIG);
  revision = JSON.parse(readFileSync(CONFIG, 'utf8')).Revision;
  port = await freePort();
  base = `http://127.0.0.1:${port}`;
  await start();
  await round(100);
  await round(1000);
  await restart();
} catch(e){
  problems.push(e.message);
}
await stop();
if(errors) problems.push('the server wrote an error: ' + errors.trim().split('\n')[0]);
for(const p of problems) console.log('  FAIL  ' + p);
appendFileSync(VERDICTS, (problems.length ? 'FAIL' : 'PASS') + '  ' + 'server'.padEnd(12) + ' ' +
  (problems.length ? problems.length + ' thing(s) lost or wrong (above)' : '100 and 1000 clients and one restart: nothing lost, no error') + '\n');
process.exit(0);
