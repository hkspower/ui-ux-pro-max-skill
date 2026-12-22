/* SAUD — Kuwait Fighter
   STAGES — the nine places of AL-HALQA, plus survival.

   `len` is how far the area runs in world px; `waves` are the ambushes and
   `at` is the x that triggers each one. A wave with `at:-1` spawns the moment
   the one before it clears, which is how survival works. `gates` are the
   sealed routes inside an area — always against the back wall, so an area is
   completable without them. `theme` picks the backdrop and the lighting rig
   from THEME in index.html; `tier` picks the difficulty band.

   How the areas CONNECT is world.js, not this file. This is what is inside
   each one.

   Loaded as a plain script before the game, so it works opened straight off
   disk with no build step and no server. Edit the numbers here; the game
   reads them and never keeps its own copy.
   ========================================================================== */
window.ASSET_STAGES = [
  { name:'SOUQ AL-DAWAR', ar:'سوق الدوار', theme:'souq', len:3000, tier:0,
    hint:'Ask about the hole. Nobody looks up.',
    gates:[{at:1150, type:'wall', reward:{xp:450}}],
    story:['He asks where the hole is. Nobody answers.',
           'One stall hangs the gloves of men who asked before him. A crew leans on the trader. He steps in.'],
    storyAr:'يسأل عن الحفرة، ولا أحد يجيب',
    /* He has only just landed. The first wave is almost immediate -- the
       souq does not give him time to work out where he is. */
    waves:[ {at:300,  e:[['thug',2]]},
            {at:1250, e:[['thug',2],['brawler',1]]},
            {at:2350, e:[['brawler',2],['thug',1]]} ] },

  { name:'BAYT AL-DARB', ar:'بيت الضرب', theme:'gym', len:2600, tier:0,
    hint:'Six rounds. They want to see him.',
    gates:[{at:2000, type:'stash', reward:{ability:'vault'}}],
    story:['The striking house wants to see the stranger. Six rounds, and they cheer every one.',
           'Then they hand him VAULT. He takes it for a way up.'],
    storyAr:'ست جولات، والبيت كله يراقب',
    /* Six short rounds with barely a walk between them, because the story
       text has always said six rounds and the stage used to give three. */
    waves:[ {at:280,  e:[['thug',1]]},
            {at:680,  e:[['brawler',1]]},
            {at:1080, e:[['kicker',1],['thug',1]]},
            {at:1480, e:[['brawler',2]]},
            {at:1880, e:[['kicker',2]]},
            {at:2250, e:[['kicker',1],['brawler',2]]} ] },

  { name:'MARSA AL-FAJR', ar:'مرسى الفجر', theme:'fishmarket', len:3600, tier:1,
    hint:'Dawn. Snatchers who will not stand still.',
    gates:[{at:1050, type:'ledge', reward:{ability:'dashleap'}}],
    story:['Dawn on the water. He asks the fishermen the way out. They point at the next fight.',
           'The stone is wet and the runners will not stand still.'],
    storyAr:'يسأل عن الطريق فيدلونه على قتال',
    /* The longest area in the game and only three ambushes in it. Runners
       break and regroup, so the harbour is mostly walking and watching. */
    waves:[ {at:700,  e:[['runner',2],['thug',1]]},
            {at:2000, e:[['runner',2],['brawler',2]]},
            {at:3250, e:[['bouncer',1],['runner',2]]} ] },

  { name:'ABRAJ AL-MALIH', ar:'أبراج المالح', theme:'towers', len:2800, tier:1,
    hint:'Night. Climb. See where the road goes.',
    gates:[{at:1600, type:'wall', reward:{xp:500}}],
    story:['Night on the salt towers. From the top he will see the way out.',
           'He takes them one by one. From the top he sees the road, and it is round.'],
    storyAr:'من القمة يرى الطريق، وهو دائرة',
    /* A raid, not a patrol: two large contacts with a long quiet between,
       and the cache sits in the middle of that quiet. */
    waves:[ {at:800,  e:[['kicker',2],['brawler',2],['thug',1]]},
            {at:2200, e:[['grappler',1],['kicker',2],['brawler',1]]} ] },

  { name:'AL-HILAL', ar:'الهلال', theme:'marina', len:2200, tier:2,
    hint:'AL-SAQR runs the crescent.',
    gates:[{at:950, type:'gap', reward:{ability:'powerkick'}}],
    story:['AL-SAQR runs the neon crescent. All legs, no patience.',
           'He fell too, and he once asked what Saud asks. He says so once. Saud does not hear it.'],
    storyAr:'الصقر سقط قبله، وكف عن السؤال',
    boss:true,
    /* Tightest area in the game. Two contacts close together and then him,
       because a boss strip should feel like a corridor closing. */
    waves:[ {at:450,  e:[['capo',1],['runner',2]]},
            {at:1150, e:[['bouncer',1],['capo',1]]},
            {at:1900, e:[['saqr',1]]} ] },

  { name:'JAZIRAT AL-HAJAR', ar:'جزيرة الحجر', theme:'failaka', len:2500, tier:2,
    hint:'Grapplers hold the stone.',
    gates:[{at:2150, type:'shutter', reward:{xp:600}}],
    story:['They fall back to the stone island. Grapplers hold the ruins.',
           'He came for the open sea, and the sea only goes round. Nowhere to run out here.'],
    storyAr:'لا مهرب هنا، لا لهم ولا له',
    /* Short and packed. "Nowhere to run out here" should be true of the
       stage and not only of the line -- there is no long walk anywhere. */
    waves:[ {at:500,  e:[['grappler',1],['brawler',1]]},
            {at:1200, e:[['grappler',2],['kicker',1]]},
            {at:1850, e:[['grappler',2],['capo',1]]} ] },

  { name:'AL-TARIQ AL-MASDUD', ar:'الطريق المسدود', theme:'highway', len:3400, tier:3,
    hint:'The road is blocked. Walk it anyway.',
    gates:[{at:1100, type:'shutter', reward:{ability:'haymaker'}}],
    story:['Trucks sit across both lanes and ZAYOS stands behind them.',
           'Every man on this road was going somewhere once. Saud stops asking. He joins the queue.'],
    storyAr:'كلهم كانوا ذاهبين إلى مكان ما',
    /* Five small blocks at even spacing. The road is not an ambush, it is a
       queue of them, and the evenness is the point. */
    waves:[ {at:600,  e:[['runner',2]]},
            {at:1250, e:[['bouncer',1],['runner',1]]},
            {at:1900, e:[['capo',1],['kicker',1]]},
            {at:2500, e:[['bouncer',1],['kicker',1]]},
            {at:3050, e:[['zayos',1]]} ] },

  { name:'MUKHAYYAM AL-NIRAN', ar:'مخيم النيران', theme:'desert', len:3000, tier:3,
    hint:'The contenders wait. West is the souq.',
    gates:[{at:1150, type:'wall', reward:{ability:'hawk', xp:250}}],
    story:['By these fires they pick who fights for the belt. He never asked to be on the list.',
           'He is glad he is. The last wall puts HAWK FIST in his hands.'],
    storyAr:'لم يطلب اللقب، لكنه يريده الآن',
    /* Two fights, both heavy. The camp is not a patrol route -- it is where
       the contenders are sitting, and they get up together. */
    waves:[ {at:900,  e:[['kicker',2],['brawler',2],['capo',1]]},
            {at:2300, e:[['champ',2],['grappler',1]]} ] },

  { name:'AL-HALQA', ar:'الحلقة', theme:'arena', len:1600, tier:4,
    hint:'The door his hands fit. No way up.',
    story:['The door off the souq knows these hands. They were AL-WAHSH\'s.',
           'The house shouts Saud\'s name. It used to shout another. Nobody remembers it.'],
    storyAr:'تهتف باسمه، وقد نسيت اسم الوحش',
    boss:true,
    waves:[ {at:420,  e:[['champ',2]]},
            {at:900,  e:[['boss',1]]} ] },

  // Unlocked after the title fight. Endless, so it has no exit and no length.
  { name:'BILA NIHAYA', ar:'بلا نهاية', theme:'arena', len:1400, tier:0, survival:true,
    hint:'No end. Just the next wave.',
    story:['The belt is his. Every wave wants it.',
           'He holds it so no one else has to.'],
    storyAr:'يحمل اللقب كي لا يحمله غيره',
    waves:[ {at:-1, e:[['thug',2]], tier:0} ] }
];
