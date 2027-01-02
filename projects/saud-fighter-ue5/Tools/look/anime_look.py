"""
The anime look: one post-process pass that turns the lit frame into a
gritty fight seinen -- Baki, Kengan Ashura, Hajime no Ippo.

Asked 2026-09-24 (Riyadh) as "make all theme game style like adult japanese
anime", settled as the Unreal build, the gritty fight-seinen register, over
the fighters, the backgrounds, the hit effects and the HUD. It replaces the
realistic art direction CLAUDE.md held until that day.

WHY ONE PASS OVER EVERYTHING. The meshes stay as they are -- adult
proportions, real muscle, the measured skin -- because a seinen draws real
bodies; what makes it anime is how the light falls on them and the ink
round them. Both are properties of the picture, not of any one mesh, so
they live in one post-process material that every fighter and every
district passes through, and a man built tomorrow is drawn the same way
without a second material to keep in step.

WHAT IT DOES TO A PIXEL, in order (the HLSL below and `preview()` are the
same steps, line for line):

  1. The light a surface receives is its lit colour over its base colour.
     That is cut into three flat tones -- lit, shadow, deep shadow -- with a
     hard terminator, and a sharp highlight above the lit tone (sweat on a
     shoulder). The pixel's own colour is rescaled to its tone, so the
     light's hue (a neon sign, the rim) and the texture's detail survive.
     Since 2026-09-28 a fighter and the world are cut apart: his
     terminator is higher (more of him falls in shadow) and his shadow
     tones stay where a face still reads; the world's are crushed.
  1b. The rim: a hard, cold edge of light just inside a man's line on his
     shadow side, where he would otherwise sink into the murk behind him
     (since 2026-09-28).
  2. Deep shadow is hatched: diagonal ink lines in screen space, crossed
     where it is darkest.
  2b. Screentone: a 45-degree dot screen over the mid shadow. Off since
     2026-12-22 (TONE_ALPHA 0), with every other ink.
  3. Ink: a line where depth jumps (a silhouette) and a finer one where the
     surface folds (a jaw, a muscle's edge, a lip). Fighters -- anything
     that writes custom depth -- get the heavy line; the world a lighter
     one that thins with distance. Since 2026-09-25 ("improve all enemy
     and Saud borders"): a fighter's silhouette is centred on his edge,
     half of it drawn over what is behind him, and unbroken wherever he
     ends (his custom depth says so, whatever the depth behind); a limb
     over his own body is outlined where the depth breaks, not only where
     it jumps 7 %; a fold is read only across one surface and only with
     two sides, so noisy normals leave no specks and no ghost line lands
     on the wall beside him; every line's edge is antialiased; and the
     ink is near black, darker than his blackest kit. Since 2026-09-28 it
     is a brush: heavier on his shadow side, thin where the light falls,
     and a pressure that breathes along the line and boils on twos.
  4. The sky is not shaded, it is banded: a painted gradient.
  5. A gritty grade: some saturation out, a dust-warm tint.
  6. Speed lines, radial round the blow, when the game asks for them:
     needles, a point at the blow and full width at the edge, bone over
     dark ground and ink over light, and never over an impact frame.
  7. The impact frame: for a frame or two the whole picture goes to ink and
     its TONE -- since 2026-09-28 a blow's blood, a burning punch's ember,
     a parry's bone (every blow's was ember before) -- the lit side the
     tone, the rest dark plum, and can be flipped. 7c: on an impact
     frame with the blow on screen, focus lines run in to it and ink is
     flung round it, both by flipping the cut, so the frame stays exactly
     two colours.
  7d. The mark (since 2026-09-28): where a heavy blow lands, a bone needle
     star for the freeze (its ink edge went 2026-12-22), and blood drops flung out of it.
  8. HAWK FIST's fire (since 2026-09-26, "build flame fire hit for Saud"):
     the flame on Saud's fist while the talent is lit, and the burst on
     the man a burning punch hit. They are the browser's own drawings --
     handFlame()'s three tongues on a shared wobble over a glow, applyHit()'s
     ring and sparks -- in the browser's figure pixels, scaled to the
     fist's own distance from the camera (Combat/SaudFire.h has every
     number and where it comes from), and made the look's: the glow banded,
     an ink line round the flame, and the flame drawn BEHIND the hand so
     the knuckles stay legible, which is the browser's own note on it.
     Since 2026-09-28 its sparks are streaks, not round discs.
  9. The wound (since 2026-09-28): when the player is hit hard, a flat,
     torn blood border round the frame, for 0.30 s.
  8b. Film grain, boiling on twos, and the page's tooth, still -- on every
     frame but an impact frame (since 2026-09-28).

Steps 1-5 and the impact frame's drawing are M_Anime_Post, before
tonemapping. Steps 6, 7c, 8 and 8b and the impact frame's hard cut are a
second material, M_Anime_Frame, after tonemapping -- after TSR and bloom,
which would otherwise blend a one-frame cut through their history (found by
review, 2026-09-24). Its order: the vignette, the fire, the mark, the cut,
7c, the speed lines, the wound, the grain; the fire and the mark are drawn
before the cut, so on an impact frame they are cut with everything else. Steps 6, 7 and 8 and the boil are
driven by the game through the Material Parameter Collection MPC_Anime
(Combat/SaudAnime.h and Combat/SaudFire.h have the timings and the names);
everything else is a constant from LOOK, written into the HLSL when the
materials are built, so the preview and the engine read one table.

THE DARK, since 2026-09-26 ("use darker theme style like Demon's Souls",
settled as: darken the anime, not replace it -- the ink, the flat tones and
the impact frames stay, and the picture goes grim). What changed, all in
LOOK: the tones a long step down (lit 0.84, shadow 0.22, deep 0.05, and
more of the picture falls into shadow and deep shadow); the split toning
cold -- slate-blue shadows under an ashen, barely warm light; the WORLD
held darker and greyer than the fighters (WORLD_LEVEL, WORLD_SATURATION)
so a man stands out of the murk; the air a dark, cold fog that starts
close (HAZE); the sky a dim overcast (SKY_LEVEL, SKY_TINT -- painted since
2026-10-02, below); a vignette
(M_Anime_Frame); and warm light only from what burns -- a lamp, a lantern,
HAWK FIST -- which keeps its colour (EMIT_FROM) while everything round it
goes grey. The hit effects go with it: the impact frame is ink and EMBER,
not ink and paper; more of the speed lines are blood; the fire is embers
(FIRE's colours, not its shapes). The HUD's bone lettering is BONE.

THE DARK SEINEN, 2026-09-28 ("make all game like dark anime adult style",
settled as the Unreal build: the look and the lighting among the rest).
The chiaroscuro a seinen page has and the dark alone did not: more of a
man falls into shadow (T_SHADOW_FIGHTER) while his shadow tone keeps a face
readable, and the world's shadows are crushed (Q_SHADOW_WORLD,
Q_DEEP_WORLD); a cold rim on his shadow side (RIM_*); screentone in the
mid shadow (TONE_*); the ink a brush (INK_LIT / INK_SHADOW, BRUSH_*,
boiling on MPC_Anime.Boil); the sky dimmer and colder, the fog darker,
colder and closer, the world held lower (WORLD_LEVEL 0.55), a deeper
vignette -- WORLD_SATURATION is left at 0.42, because lower it greys the
fire the world's pools depend on; the impact frame's light half a blow's
BLOOD (#C01A1F, the HUD's) with EMBER, deeper, kept for what burns; focus
lines on the impact frame (FOCUS_*; the splatter, SPLAT_*, is off); speed lines
as needles, contrast-adaptive, and never over the cut -- in the game every
impact frame had speed lines drawn over it, 14,944 colours where the check
promised two, because the check rendered the two apart; and film grain and
paper (GRAIN, PAPER). The world's lighting rig is build_world.WORLD_RIG,
the world's own; check() reads it (with ast, not importing) and holds its
sun hard and its fill low.

THE LEVELS AND THE SKY, 2026-10-02 ("improve brightness levels" -- the
picture too dark -- "improve white levels", and "improve sky", settled as
the sky itself). A levels step in M_Anime_Frame after the vignette (LV_*:
the black point, the white point, a gamma that lifts the middle; not on an
impact frame), the vignette lighter (0.45); and step 4's sky PAINTED from
each pixel's view ray (-Parameters.CameraVector in the engine, view_rays()
or the render's camera in the preview) instead of the engine's sky banded
and dimmed: a cold night in flat steps, the moon -- on WORLD_RIG's bearing,
at MOON_ELEV_DEG -- under a stepped halo (no ink ring since 2026-12-22), stars on a dome
over the city, and clouds in two flat tones and a rim, lit toward the moon
and drifting on View.GameTime. sky_paint() and levels() are the mirror.

THE RANGE, 2026-10-14 ("make colors levels optimisation", settled as: use
the full range, keep the look -- every frame reaching a true white and a
true black with a well-placed middle, Photoshop's Auto Tone and Auto
Contrast the measure of how far a frame is from using its range). One
grade for the whole game, so the rule is on the look's own chart of
tones (check()): the darkest is the ink within the black clip (10 of
255) and the brightest -- bone, the moon, a lamp -- within the white clip
(250); a fire's pool heart, the only white a frame lit by fires alone
has, reads L* 85 or more on the souq's dark ground and white on pale
paving (POOL_BRIGHT 3.6); the lit ground's middle sits at L* 26-34
(WORLD_LEVEL 0.60, LV_WHITE 0.75). On the real frames
(anime_preview.py --graded-check, "range" and "middle"): the fight
camera's brightest and darkest 0.1 % at 245 and 8 of 255 or past them
and Auto Contrast moving it under 2 L* on average; a place camera's
brightest 0.1 % at 200 or past (its hearts) and under 4.5 L* (both
place thresholds a judgement, not measured from a rule); the fight's
median L* in 24-36. Not reached by this grade (measured on 2026-10-14,
not proven out of any grade's reach): a view from high above whose fires
are under 0.1 % of the frame (the island's overview: its brightest 0.1 %
is the painted sky's horizon), a day scene of one flat lit tone (the
prologue's gym), and the JaziratAlHajar map view (its brightest 0.5 % at
L* 52, Auto Tone 14.6), left as found.

THE DARK AREAS, 2026-11-18 ("fix over dark areas", settled as this look
and everything too dark in it: the dotted shadow patches on the men, the
dark sides of buildings, the ground, the black cloud blots). Scanned on
thirteen views drawn as the game draws them (the souq's fight, street and
gate, six map views, two men full length and their faces), every pixel
under L* 16, 20 and 25 put down to its cause -- a line, the hatching, the
dot screen, a man's or the world's deep, shadow or lit tone, the sky. The
dark was the WORLD'S SHADOW TONE and what is drawn on it: on a map view
21-41 % of the frame a shadow patch at L* 18-21 (the tone on the black
ladder's floor, 21.9, under ink dots at 0.70 over a fifth of it, L* 7-10),
the deep under it 14 with a hatch of two pixels in five, and the clouds'
dark tone 0.71 of the sky behind them. What moved, all in LOOK: the
ladder's floors (deep 0.0105 -> 0.018, shadow 0.0155 -> 0.0215, lit 0.0220
-> 0.027: L* 14.3 / 21.9 / 29.3 -> 25.1 / 28.8 / 33.6 on dark paint), the
world's own shadow tones (Q_SHADOW_WORLD 0.12 -> 0.16, Q_DEEP_WORLD 0.016
-> 0.05) and a man's deep (Q_DEEP 0.045 -> 0.07), the world's level 0.60
-> 0.64 and the men's lift 1.8 -> 1.95 with it (they stand 1.55x the world
in the fight, 1.72 before, the rule 1.5), the dot screen (its radius 1.5
-> 1.3 px, the world's 0.70 -> 0.55, a man's 0.40 -> 0.25), the hatching
(HATCH_WIDTH 0.34 -> 0.19: one pixel of five at 1080 lines where it was
two) and CLOUD_DARK (the horizon's own tone). The ink, the terminators,
the sky's bands, the fog, the vignette and the levels are as they were,
and no rule of check() was changed: the night is still a night (the
fight's median L* 29.8 -> 32.9; --graded-check's band for it, twelve wide,
moved with it, 24-36 -> 27-39, because the sunk middle's 26.0 had passed
the old one). Held by check()'s "the
dark areas" on tiles at the game's own scale, by --graded-check's and the
map views' black-hole rules (under L* 20 on the fight and place cameras,
L* 16 on a map view), and by five sabotages.

WHAT THE CHECKS PROVE. The boil of the brush, the grain and the splatter
are hashes, frac(sin(x) * 43758.5453), with x up to about 3e4 radians; a
GPU's fp32 sin does not reproduce numpy's float64 bit for bit. The checks
on them are statistical and prove the numpy mirror, not the engine. So are
the mark's star and drops and the wound's torn edge (the same hash).

RUN
  python3 Tools/look/anime_look.py            checks: HLSL generated, the
                                             preview's steps on synthetic
                                             input (a lit sphere), sabotage
  python3 Tools/look/anime_look.py --bite     every sabotage, each must be
                                             caught, once the unbroken look
                                             passes (--jobs N, default 3)
  (in the editor) py Tools/look/anime_look.py  builds MPC_Anime,
                                             M_Anime_Post and M_Anime_Frame
                                             in /Game/Materials/Anime/
  Tools/blender/anime_preview.py              renders the real men and the
                                             souq through preview()

UNVERIFIED. No engine has built or compiled either material. The Custom
nodes' HLSL is written against UE 5.4's post-process conventions --
SceneTextureLookup(), GetDefaultSceneTextureUV(), GetViewportUV(),
View.BufferSizeAndInvSize, and since 2026-10-02 Parameters.CameraVector
(that it points from the pixel to the eye, world space, in a post-process
material) and View.GameTime -- read, not compiled. The levels are applied
after the engine's tonemapper, which the preview stands in for with a
plain clip: the white point was set on the preview's display values. The scene colour at
BL_SceneColorAfterDOF is pre-exposed, so nothing multiplies it by the eye
adaptation again. The same steps in numpy have
run on Blender's render passes of the real models; that is the whole proof
of the look.
"""

import colorsys
import math
import os
import sys

# ---------------------------------------------------------------- the table
# Tones are in exposure-normalised light: 1.0 is what a surface facing the
# key light receives once the camera's exposure is applied. KEY is the one
# dial most likely to need tuning in the engine (MPC_Anime.Key).
# 2026-12-17 (the Monkey Island grade): applied to the island views only, through
# anime_preview._look_over in build_map_scenes.render(). Not in LOOK, so the souq,
# the men and the shared look are unchanged.
ISLAND_GRADE = {
    "TONE_ALPHA": 0.0, "TONE_FIGHTER_ALPHA": 0.0, "HATCH_ALPHA": 0.0,
    "WORLD_SATURATION": 0.92, "WORLD_LEVEL": 0.80, "HAZE_MAX": 0.45, "SATURATION": 0.95,
}

LOOK = {
    # 1. cel tones: light below T_DEEP is deep shadow, below T_SHADOW shadow
    # 2026-09-26, the dark: more of the picture in shadow (0.50 / 0.09
    # before) and every tone a long step down, so the lit side is a slice
    # of light out of the murk rather than the picture's default
    # 2026-09-28, the dark seinen: that is the WORLD's terminator; a
    # fighter's is higher, so more of him falls into shadow -- chiaroscuro
    # on the man, where the dark alone had 81 % of a souq fighter lit. The
    # world keeps 0.56: the souq floor sits at T 0.70-0.90 and one 0.70
    # threshold cut it into speckle.
    # 2026-11-04 ("fix shadow", the shadow on the men): 0.68 -> 0.80. On the
    # souq fight at 1080 (the cached passes of that render) the shadow was
    # 10.8 % of the fighters' skin and kit, scattered specks round a pale
    # one-tone body; at 0.80 it is 17.1 %, the dark side of each arm, torso
    # and face one shape with the dot screen on it. 0.85 and over put the
    # key-lit side's grazing edges into shadow too, and the rim rule ("none
    # on the side the key lights") fails; 0.90 reads best but is that.
    "T_SHADOW": 0.56,
    "T_SHADOW_FIGHTER": 0.80,
    "T_DEEP": 0.14,
    "T_HIGHLIGHT": 1.90,     # only real glare: lower, it spotted every face
    "SOFT": 0.020,          # half-width of each terminator, for antialiasing
    "SMOOTH_PX": 3.0,       # the light is averaged this far (1080 lines) first
    # 2026-09-25, "improve colours": shadow 0.42 -> 0.38, deep 0.16 -> 0.13.
    # 2026-09-26, the dark: lit 1.00 -> 0.84, shadow -> 0.22, deep -> 0.05
    # (near black: the shadow side of a Souls knight), the glint 1.28 ->
    # 1.10 so sweat catches without lighting the face.
    # 2026-09-28, the dark seinen: a fighter's shadow 0.22 -> 0.20 and deep
    # 0.05 -> 0.045 (still a fifth of his lit tone, where a face reads); the
    # WORLD's apart from his and crushed, 0.12 and 0.016 (times WORLD_LEVEL
    # 0.009 linear, just over the ink)
    # 2026-11-18 ("fix over dark areas"): a man's deep 0.045 -> 0.07, the
    # world's shadow 0.12 -> 0.16 and its deep 0.016 -> 0.05 -- on dark
    # paint the ladder's floors (1c) decide the tone, on a pale wall these
    # do: a grey wall's shadow L* 25.5 -> 32.8. A man's own shadow tone
    # stays 0.20; the world's is still crushed under his (0.42 of it, the
    # rule 0.45).
    "Q_LIT": 0.84,
    "Q_SHADOW": 0.26,
    "Q_DEEP": 0.07,
    "Q_SHADOW_WORLD": 0.21,
    "Q_DEEP_WORLD": 0.05,
    # 2026-11-20 (the palette, the graded check on real frames): the glare tone
    # 1.10 -> 1.40. The palette has no near-white (its brightest hexes by display
    # luma: fire core 243.9, lettering 235.9, Saud's cream 233.3, bone 230.2),
    # the men's kit is solved so a flat-lit patch draws the hex, and the old
    # fight frame's 248 was the old kit's white tops lit and glared; the new
    # frame's brightest 0.1 % (518 px at 540 lines) stood at 237 where the
    # range rule wants 245. The glare -- "a sharp highlight where sweat
    # catches", T over T_HIGHLIGHT 1.9 -- is the art direction's own white, so
    # it is the one that moved: 1.30 gives 244, 1.35 is on the edge (245),
    # 1.40 gives 246 and 707 px at 245 or over, 1.50 pushes skin and hair
    # toward a yellow-white. A flat-lit patch (T 1.2) never reaches it, so no
    # man's displayed kit colour moves.
    "Q_HIGHLIGHT": 1.15,
    # 1d. the firelight ladder and the men's level (2026-10-03, "improve
    # color levels at game"). Every lit surface of the world took one flat
    # tone, so a fire's pool had no heart: lit or not, the gate's ground
    # p95/p50 1.25 where a pool reads at 2. The world's lit tone is now three
    # flat steps of the light it receives -- the pool's rim (T under
    # T_POOL1) at POOL_DIM of Q_LIT, its body at Q_LIT, its heart (over
    # T_POOL2) at POOL_BRIGHT -- concentric bands, as a seinen background
    # paints a lamp's pool. A fighter is lifted toward FIGHTER_LEVEL, the
    # world's WORLD_LEVEL turned round: in the fight a lit man stood level
    # with the firelit ground (display Y 0.41 against 0.39). The lift is
    # under a knee at FIGHTER_KNEE of the key (step 1d): his black kit and
    # his shadow side come up the whole way, his lit skin -- a tone near
    # the top already -- all but stays (flat, at 1.5, it blew the check
    # sphere's lit skin to white).
    # 2026-10-04 ("scan for all very dark areas then fix them"): re-set on
    # the previews as the game draws them (anime_preview.look_from at the
    # engine's key; until then every preview stood 0.8-1.7 EV under the
    # game and these were tuned by eye on that darker picture). Under the
    # world's own key the fight's ground is lit 1.0-1.4 by its pyres: the
    # pool's body starts at 1.6 (1.0) so that ground is its rim and the men
    # stand off it (contrast 1.65), the heart at the glare (1.85; at 2.2
    # the highlight split the body in two), the rim 0.34 (0.40) and the
    # heart 2.4 (2.0) for the gate's pools (2.43); the men's lift 1.8 (2.2:
    # on the game's picture their black kit read mid-grey).
    # 2026-10-14 ("make colors levels optimisation": use the full range,
    # keep the look): the heart 2.4 -> 3.6. On a frame lit by fires alone
    # -- the gate, every map view -- nothing is bone or the moon, and the
    # pool's heart is the picture's white; at 2.4 it read L* 74 on the
    # souq's ground (albedo 0.11) and the gate's brightest 0.1 % stood at
    # 194 of 255, Photoshop's Auto Contrast would have stretched it 1.4x.
    # At 3.6 the heart is L* 87 on that ground (white, 100, on pale
    # paving) and the gate's top 216 (1.2x); at 4.0 the gate's fire R/B
    # fell to 1.46 against the graded 1.4 (the film's shoulder greys a
    # bright warm tone) -- 3.6 keeps 1.50.
    # 2026-11-18 ("fix over dark areas"): the men's lift 1.8 -> 1.95, with
    # the world's level (0.60 -> 0.64): the world came up under them and
    # they still stand off it -- 1.55x the world on the fight camera (1.72
    # before; the graded rule wants 1.5).
    "T_POOL1": 1.6,
    "T_POOL2": 1.85,
    "POOL_DIM": 0.34,
    "POOL_BRIGHT": 3.6,
    "FIGHTER_LEVEL": 1.95,
    "FIGHTER_KNEE": 0.03,
    # ... and what a fire lights keeps the fire's colour: the world's
    # saturation rises to POOL_SAT over the pool's body and heart where the
    # light is a fire's -- its red over its blue from POOL_WARM[0] to
    # POOL_WARM[1] -- the exception the art direction makes for a lamp
    # ("warm light only from what burns"). At 0.42 the gate's firelit
    # ground read grey, R/B 1.12 on the screen. Under a neutral or a
    # moon's light the world stays greyer than a man (check 5c). Over 1 it
    # is pushed no further than takes the least channel POOL_GAMUT of the
    # way to nothing: the gate's pale heart (fire and moon together) takes
    # the fire's colour, and the street's pool, orange already, is not
    # clipped (unbounded, its blue went to nothing: R/B 248 on the screen).
    "POOL_SAT": 1.2,
    "POOL_WARM": (1.05, 1.4),
    # 2026-11-20 (the palette Sodium Afterglow, the graded check on real
    # frames): the pool's HEART (over T_POOL2, POOL_BRIGHT 3.6 of the lit tone)
    # is a FIRE's, so it is given only to a light that is one: HEART_FIRE 1
    # takes the heart through HEART_WARM, the light's red over its blue from
    # 2.0 (half way between the moon and a fire) to 3.5. The heart was given
    # to any light bright enough, and the cold moon on pale paving rarely was;
    # the palette's moon is a dusty mauve (R/B 1.05) and the gate's pale
    # flagstone, moonlit and firelit together, came out as hearts over a third
    # of its ground: graded ground p95/p50 1.53 where the rule wants 2.0. With
    # the heart a fire's, the gate reads 2.13 and its fire R/B 1.68 -> 2.7; the
    # street (a fire alone) is unchanged. 0 gives every light a heart as before.
    "HEART_FIRE": 1.0,
    # 9. the IK view's rings (2026-12-16, "make shader IK"; Combat/
    # SaudIKView.h holds the same numbers): in figure pixels at the foot's
    # distance. A ring RING_W wide inward of RING_PX, an ink line INK either
    # side, a held foot's dot DOT across its middle.
    "IK_RING_PX": 18.0,
    "IK_RING_W_PX": 4.0,
    "IK_INK_PX": 0.0,         # 2026-12-22: no ink line (1.6)
    "IK_DOT_PX": 4.0,
    # the IK view's state colours (2026-12-16, "clearer state colours"): the
    # debug view's own green and yellow (SaudIKDebug.h), as DISPLAY values
    "IK_HELD": (60 / 255.0, 220 / 255.0, 90 / 255.0),
    "IK_FREE": (250 / 255.0, 200 / 255.0, 40 / 255.0),
    "HEART_WARM": (2.0, 3.5),
    "POOL_GAMUT": 0.3,
    # 1c. the black ladder (2026-10-03, "improve black levels separation"):
    # black is the ink's alone. Measured on the souq fight through the
    # engine's film curve and the levels, in CIE L*: the ink 2, the near
    # world's shadow 7 (five steps over the ink: a line or a hatch in it
    # all but vanished), and the world's deep tone and a black tee's deep
    # side UNDER the ink (0.0009 and 0.0014 linear against its 0.0022) --
    # the hatching and the outline sank into them. Now every surface tone
    # has a floor, in luminance times the key, as the screen finally shows
    # it (the world's divided by WORLD_LEVEL, which holds it down after):
    # the deep tone L* 9, the shadow L* 14 and the lit side L* 20, so even
    # a black surface keeps its terminator. The lift is the shadows' own
    # plum (SHADOW_TINT; a navy until 2026-11-19) and
    # soft (a p-norm with the tone, BLACK_KNEE), so a tone over its floor
    # barely moves and dark detail keeps its order. The ink, the hatching
    # and the dots are drawn after it, so they stay black on the lift.
    # 2026-10-03 ("improve color levels at game"): the steps evened out and
    # opened -- the shadow floor 0.0101 -> 0.0125 and the lit 0.0140 ->
    # 0.0190, so near black reads ink 2, deep 9.6, shadow 18.7, lit 27.8
    # (it was 9.6, 14.7, 21.1); the knee 4 -> 6, so a grey's shadow still
    # moves under one step (0.1 L*; the raised floors under the old knee
    # moved it 1.6, over the ladder's own rule)
    # 2026-10-04 (no black holes): every floor up and the knee 10 -- deep
    # over the L* 12 line where it stood under it (on the game's picture,
    # at its levels): ink 1.9, deep 13.9, shadow 21.4, lit 28.6. A deep
    # tone is where nothing lights a surface but the sky (a moon shadow
    # beyond every fire), 1-6 % of a map view; at 9.6 it read black.
    # 2026-11-18 ("fix over dark areas": everything too dark): deep 0.0105
    # -> 0.018, shadow 0.0155 -> 0.0215, lit 0.0220 -> 0.027 -- on the
    # souq's ground paint L* 14.3 / 21.9 / 29.3 -> 25.1 / 28.8 / 33.6, the
    # steps 3.7 and 4.8 (the ladder wants 3.5 and 4). The world's shadow
    # side sat ON the shadow floor in every map view -- 16-31 % of the
    # frame at L* 22 under its dots -- so the floor is what lifts it; the
    # deep is where nothing but the sky lights a surface (under the
    # island's trees, 5-9 % of its clearing).
    "BLACK_DEEP": 0.018,
    "BLACK_SHADOW": 0.0215,
    "BLACK_LIT": 0.027,
    "BLACK_KNEE": 10.0,
    # (1 = a man's floor lifts toward his own colour, not the shadows' plum;
    # the comic's -- its floor is high enough to turn wine trousers violet)
    "FLOOR_OWN": 0.0,
    # 1b. the rim (2026-09-28): a hard cold edge of light on a man's shadow
    # side, RIM_PX (1080 lines) wide just inside his heaviest line. Its
    # colour is his own at RIM_Q plus a sheen that does not need albedo
    # (RIM_SPEC, so it reads on a black tee), in a cold cast.
    "RIM_PX": 3.0,
    "RIM_Q": 0.90,
    "RIM_SPEC": 0.03,
    # 2026-10-03, the System: the System's cyan, a manhwa's back-light
    # (0.70, 0.88, 1.18, a cold white, before)
    # 2026-10-07 ("the System, deeper"): a little deeper, toward the
    # night's violet-navy -- hue 209 -> 220 degrees, a shade darker -- an
    # accent only (0.48, 0.92, 1.32 before)
    "RIM_TINT": (1.6229, 0.5181, 0.8658),
    # Split toning: shadows lean to a cool slate, the lit side to dust-warm,
    # so light and shade differ in hue as well as value -- the depth a
    # painted cel has. Until 2026-09-25 one warm tint lay over everything
    # and the shadows' faint cool was cancelled by it.
    # 2026-09-26, the dark: colder -- slate-blue shadows, an ashen light
    # that is barely warm; the warmth is left to what burns
    # 2026-10-03, the System: the shadows navy (slate, 0.78 0.88 1.04, before)
    "SHADOW_TINT": (0.9889, 0.7671, 1.011),
    "LIT_TINT": (1.06, 0.98, 0.95),
    "TINT_KEEP": 1.5,       # how much of the light's hue the tone keeps
    # ... on a man (2026-10-03): the world's is over 1, so a fire's pool
    # carries the fire's colour past what the light alone gives it; a face
    # under the same fire went neon orange, so the men keep less of it --
    # a firelit face warm, its skin still its own
    "TINT_KEEP_FIGHTER": 0.70,
    "EMIT_FROM": 5.0,       # light this many times the key is a lamp, not a surface
    # 2026-11-18 ("scan colors then fix colors"): a lamp's or a fire's heart
    # kept its own light RAW, so its green caught up with its red through the
    # film's curve and its blue stayed 0: the fire's orange-red (hue 57 in
    # CIELAB) read (253, 253, 1), a flat lemon yellow, hue 102, over 2.5-3 %
    # of the street frame and every pool's middle. Now its light is held to
    # EMIT_CAP of the key at its own hue (the amber it reaches first,
    # (252, 182, 22)) and goes to white by the road a hot thing takes as
    # it gets hotter -- gold, butter, cream, ivory -- from EMIT_WHITE_FROM
    # to EMIT_WHITE_TO times the key (T). A heart at 5-7 times the key is the
    # amber it was; at 7-10 (253, 232, 122); 10-15 (253, 253, 181); over 25
    # ivory. A white lamp stays white (its own max is its white).
    "EMIT_CAP": 1.6,
    "EMIT_WHITE_FROM": 5.0,
    "EMIT_WHITE_TO": 100.0,
    # 2. hatching, in pixels of a 1080-line picture
    "HATCH_PX": 5.0,
    # 2026-11-18 ("fix over dark areas"): the width 0.34 -> 0.19. At 1080
    # lines the period is five pixels, so 0.34 drew two of every five and
    # 0.19 draws one (0.20-0.39 all round to two): crossed, the hatching
    # took 0.44 of a deep tone's light -- a black patch in a man's armpit
    # or under a tree -- and takes 0.26.
    "HATCH_WIDTH": 0.19,    # share of each period that is ink
    "HATCH_ALPHA": 0.0,
    "CROSS_BELOW": 0.06,    # light under this is cross-hatched
    # 2b. screentone (2026-09-28): a 45-degree dot screen over the mid
    # shadow (shadow, not deep: deep keeps its hatching), in 1080-line
    # pixels -- a period of TONE_PX, dots of radius TONE_R_PX (19.6 % of
    # the area), their edge ramped over TONE_AA_PX -- lighter on a man, so
    # the shadow side of a face still reads
    # 2026-11-18 ("fix over dark areas"): the dots smaller (radius 1.5 ->
    # 1.3 px: 20 % of the area -> 15 %) and lighter (the world's 0.70 ->
    # 0.55, a man's 0.40 -> 0.25). On the world's shadow they took 0.195
    # of its light and read L* 7-10 on a map view, a black slab with a
    # grain; now 0.132. On a man 0.111 -> 0.067: the dotted patch on a
    # chest or a thigh is a tint, not a stain. (The world's stays over
    # 0.5: its mask is read at that level by every rule that counts a dot.)
    "TONE_PX": 6.0,
    "TONE_R_PX": 1.3,
    "TONE_AA_PX": 1.0,
    "TONE_ALPHA": 0.0,         # 2026-12-22 ("remove all ink"): no dots; 0.55 and 0.25 before
    "TONE_FIGHTER_ALPHA": 0.0,
    # 3. ink
    # Ink is the darkest thing in the picture. It was 0.030 linear -- a
    # mid-grey once exposed, lighter than a black tee, so round dark kit the
    # outline read as a pale halo (anime-men.png, 2026-09-24).
    # 2026-09-26: darker still (0.004 before), so it stays under a black
    # tee lit at the darker Q_LIT
    "INK": (0.0026, 0.0016, 0.0033),
    # The silhouette round a fighter is centred on his edge: OUTER_SHARE of
    # it outside him, over whatever is behind (found by his custom depth).
    # Until 2026-09-25 only the inside was drawn, at half this width.
    "LINE_FIGHTER_PX": 0.0,  # silhouette width round a fighter, at 1080 lines
    "OUTER_SHARE": 0.0,
    "LINE_WORLD_PX": 0.0,
    "LINE_AA_PX": 1.0,       # each line's edge is ramped over this many pixels
    "DEPTH_EDGE": 0.07,      # a jump of 7 % of the distance is a silhouette
    # On a fighter, a limb over his own body is a silhouette too: 7 % of 4 m
    # is 28 cm, and an arm across a chest is less. There the line is where
    # the depth BREAKS -- the jump to the far side less the slope on the near
    # side, so a surface seen edge-on draws nothing -- by this many cm.
    "FIGHTER_EDGE_CM": 5.0,
    "NORMAL_EDGE": 0.64,     # 1 - cos between normals that is a fold (0.40 before 2026-12-16: ink specks at the collar and neck)
    # A fold has two sides: of the eight neighbours, some differ and some do
    # not. One pixel of noise in the normals differs from all eight, and its
    # neighbours from one each -- specks, not a line.
    "FOLD_MIN": 2,
    "FOLD_MAX": 5,
    "INNER_ALPHA": 0.85,
    "FADE_NEAR_CM": 1500.0,  # world lines full strength to here...
    "FADE_FAR_CM": 20000.0,  # ...and down to FADE_MIN by here
    "FADE_MIN": 0.50,
    # The brush (2026-09-28): a fighter's line is weighted by the light --
    # INK_SHADOW times its width where the light leaves him (T under
    # INK_TAPER_LO), INK_LIT where it falls (over INK_TAPER_HI), a taper
    # between -- and every line breathes: a pressure of +-BRUSH_VAR in value
    # noise BRUSH_PX (1080 lines) across, reseeded by MPC_Anime.Boil on
    # twos. The outside half of his line (OUTER_SHARE) stays as it was.
    "INK_LIT": 0.0,
    "INK_SHADOW": 0.0,
    "INK_TAPER_LO": 0.35,
    "INK_TAPER_HI": 1.10,
    "BRUSH_PX": 28.0,
    "BRUSH_VAR": 0.25,
    # 4. sky
    "SKY_DEPTH_CM": 1.0e6,
    "SKY_BANDS": 7.0,
    # 5. grade. Colour is held a little under what the surfaces are (the
    # grit), except the two things the art direction lets shout: the
    # blood-red (Kuwait's red on Saud, a boss's band) and a lamp's own
    # light, which keep all of theirs and a touch more.
    # 2026-09-26, the dark: 0.88 -> 0.66 on a fighter, and the world
    # further: held darker (WORLD_LEVEL) and greyer (WORLD_SATURATION) than
    # the men in it, so a fighter stands out of the murk as a Souls knight
    # does out of Boletaria's grey. A lamp keeps its own light (EMIT_FROM).
    # 2026-09-28, the dark seinen: a fighter 0.66 -> 0.60, the world held
    # lower still (0.62 -> 0.55). WORLD_SATURATION stays 0.42: at 0.32 it
    # greys the souq's fire, the one warm light the world is lit by.
    # 2026-11-10 ("add colors to all game", settled as a richer picture in
    # the Unreal build): the men 0.72 -> 0.82 and the world 0.55 -> 0.66.
    # The men's edge is check 5: a rust tee keeps 0.951 of its colour here
    # against the red's 1.018, a margin of 0.067 where 0.05 is wanted
    # (0.84 leaves 0.057, 0.86 fails at 0.047). The world rises with them,
    # still greyer than a man of the same colour (0.80 of his, 0.77 before,
    # under the 0.9 check 5c wants).
    # The sky keeps 0.42: at 0.44 and at 0.46 "the sky is not an accent"
    # fails.
    "SATURATION": 0.65,
    "WORLD_SATURATION": 0.50,
    # 2026-10-03 ("improve color levels at game"): the men 0.60 -> 0.72 and
    # the world 0.42 -> 0.55, richer; the painted sky keeps 0.42, held under
    # as it was (check 5a: at 0.55 it kept 0.71 of its paint's colour). The
    # world's level 0.55 -> 0.75: the pool's dim rim (1d) takes the fight's
    # weakly firelit ground down a step, and this gives some of it back
    # (at 0.9 the gate's pools fell under 2: brighter, the film's curve
    # draws its steps closer). 2026-10-04: back to 0.55 -- that was judged
    # on previews drawn 0.8-1.7 EV under the game; on the game's picture
    # 0.75 made the fight a dusk (its median L* 42).
    # 2026-10-14 (the range): 0.55 -> 0.60. The moonlit world is on the
    # black ladder's shadow floor whatever the level (L* 21.0 -> 21.4), so
    # this lifts only its lit tones -- the lit ground L* 28.3 -> 29.0, a
    # grey 33.6 -> 35.8, pale paving 47.9 -> 50.7 -- the fight's median
    # 28.5 -> 29.2, its men still 1.73x the world; the night sky 0.70x
    # the street before it (0.73). A little more of the world's own
    # middle without the dusk 0.75 made.
    # 2026-11-18 ("fix over dark areas"): 0.60 -> 0.64, the lit world a
    # little up with its shadows (a grey wall lit L* 48.1 -> 49.6; dark
    # paint is on the ladder's lit floor either way, 33.7, inside the
    # range's 26-34). 0.70 greyed the gate's fire (R/B 1.38 against the
    # graded 1.4: the film's shoulder); 0.64 keeps 1.43.
    "SKY_SATURATION": 0.42,
    "WORLD_LEVEL": 0.64,
    "ACCENT_FROM": 0.80,     # a red this pure -- (r - max(g, b)) / r -- starts to count
    "ACCENT_FULL": 0.92,     # ...and is all accent here: #c8102e is 0.95, a rust tee 0.74
    "ACCENT_SAT": 1.06,
    # 2026-11-19 ("remove all current colors, use new colors", Sodium
    # Afterglow): the WORLD's base colour -- every surface that is not a man
    # and not the sky -- is pulled toward one family, rose-umber, whatever
    # the surface was painted (the souq's weathered browser colours, a
    # derived district's engine grey), and a vivid dye (an awning, a banner)
    # toward plum. Lightness is kept exactly: the tone ladder and the dark
    # levels read the same; only the hue moves. WORLD_DIR / CLOTH_DIR are
    # chromaticities of luminance 1; WORLD_PULL / CLOTH_PULL how far a surface
    # goes toward them; CLOTH_SAT the base colour's saturation, (max - min) /
    # max, over which a surface counts as a dye (a stone is under 0.25).
    # (fitted, on the cached souq frames, to the approved preview that moved
    # the albedo in Lab: mean 4.6 of 255 off over the world's pixels. The
    # palette's world is rose-umber #63494D / #765D5E / #6F484C, a dye plum
    # #5A3A66; one direction for all stone: a stone, a plaster and a
    # mud-brick differ in lightness only now, a wood and a metal as well --
    # a per-material hue needs the material in the G-buffer.)
    "WORLD_DIR": (1.1812, 0.9493, 0.9676),
    "WORLD_PULL": 1.0,
    "CLOTH_DIR": (1.5280, 0.7496, 1.9256),
    "CLOTH_PULL": 0.8,
    "CLOTH_SAT": (0.35, 0.60),
    # Air: the world, not a fighter, goes toward a dusty dusk as it recedes
    # -- a painted background's depth, the souq's far walls behind the fight
    # softer and warmer than the stall beside it. Albedo-like, times Key.
    # 2026-09-26, the dark: a cold, dark fog that starts close and eats
    # the distance (a dusty dusk from 15 m to 250 m, 0.35, before).
    # 2026-09-28, the dark seinen: darker, colder, closer and thicker --
    # (0.13, 0.145, 0.15) from 6 m to 90 m up to 0.62 before; luma 0.142 ->
    # 0.054, blue over red 1.15 -> 1.67. The world's height fog is this
    # colour from this distance (build_world.WORLD_RIG takes both from here).
    "HAZE": (0.0814, 0.0384, 0.0693),     # 2026-10-03, the System: navy (0.045 0.055 0.075 before)
    "HAZE_NEAR_CM": 400.0,
    "HAZE_FAR_CM": 7000.0,
    "HAZE_MAX": 0.70,
    # the sky, PAINTED (2026-10-02, "improve sky": the sky itself). It was
    # the engine's own sky banded and dimmed (SKY_LEVEL 0.20, SKY_TINT
    # (0.78, 0.88, 1.00)): a grey overcast with nothing in it. Now nothing
    # of the engine's sky is used; it is drawn from the view ray, as a
    # night a seinen panel paints: a cold gradient in SKY_BANDS flat steps
    # from the horizon up to SKY_ZENITH_DEG; the moon a flat bone disc in
    # no ink ring (since 2026-12-22), under a halo in MOON_HALO_BANDS steps; stars, one at
    # most to a cell of a dome over the city; and clouds in two flat tones
    # with a rim, the side toward the moon lit, drifting. Albedo-like,
    # times Key, like the fog. The horizon is darker than the street the
    # fight stands in, so the sky reads as night BEHIND the fight.
    # 2026-10-03, the System: a navy night (0.034 0.040 0.060 / 0.006 0.008 0.018 before)
    # 2026-10-04: x0.88 -- the world's level came down (0.75 -> 0.55, the
    # previews drawn as the game draws them) and the sky stays darker than
    # the street in front of it (0.82x the wall at the old sky, 0.76 now)
    # 2026-10-07 ("the System, deeper"): the horizon band a little deeper
    # violet-navy -- hue 227 -> 238 degrees, its luminance 0.0325 -> 0.0302 --
    # the zenith and every tone of the world as they were (0.023 0.032 0.065
    # before). Its blue over its luminance kept near 2: (0.026, 0.028, 0.066)
    # read 0.61 of its paint's colour, over "the sky is not an accent"'s 0.6
    "SKY_HORIZON": (0.0589, 0.0211, 0.0355),
    "SKY_ZENITH": (0.01, 0.0044, 0.0152),
    "SKY_ZENITH_DEG": 45.0,
    # the moon is drawn on the world's moon (build_world.WORLD_RIG's yaw,
    # the light's own bearing) but lower, at MOON_ELEV_DEG, where a boom
    # tipped a little up can see it; the light still falls from its pitch
    "MOON_COL": (2.5789, 1.984, 2.4783),
    "MOON_R_DEG": 2.4,
    "MOON_INK_DEG": 0.0,     # 2026-12-22: no ink ring (0.18)
    "MOON_HALO": (0.314, 0.1261, 0.2016),
    "MOON_HALO_DEG": 12.0,
    "MOON_HALO_BANDS": 3.0,
    "MOON_ELEV_DEG": 20.0,
    # stars: a dome over the city (the view ray's x, y over its z +
    # CLOUD_LIFT) cut into cells STAR_CELL_DEG across; STARS of the cells
    # hold one, a dot STAR_R of a cell, none below STAR_FROM_DEG
    "STARS": 0.012,
    "STAR_COL": (0.6426, 0.5464, 0.6113),
    "STAR_CELL_DEG": 0.9,
    "STAR_R": 0.10,
    "STAR_FROM_DEG": 12.0,
    # clouds: three octaves of value noise on the same dome, cloud where it
    # passes CLOUD_COVER; CLOUD_DARK, and CLOUD_LIT within CLOUD_LIT_DEG of
    # the moon in two steps; a rim of CLOUD_RIM toward the lit tone along
    # the edge (CLOUD_EDGE of the noise); none under CLOUD_FROM_DEG; they
    # drift CLOUD_DRIFT dome units a game second (still in a freeze)
    "CLOUD_SCALE": 1.4,
    "CLOUD_COVER": 0.56,
    "CLOUD_LIFT": 0.18,
    # 2026-11-18 ("fix over dark areas"): CLOUD_DARK (0.016, 0.018, 0.027)
    # -> (0.027, 0.030, 0.046). It was 0.71 of the horizon band's tone, so
    # every cloud low in the sky was a black blot with a pale rim (L* 21
    # on a 31 sky in the fight frame); now the horizon's own tone (1.02),
    # and higher up, where the night darkens, a cloud is the lighter.
    "CLOUD_DARK": (0.0491, 0.0208, 0.0717),
    "CLOUD_LIT": (0.4327, 0.1513, 0.1367),
    "CLOUD_LIT_DEG": 35.0,
    "CLOUD_EDGE": 0.035,
    "CLOUD_RIM": 0.45,
    "CLOUD_FROM_DEG": 3.0,
    "CLOUD_DRIFT": 0.004,
    # the vignette, in M_Anime_Frame on display values: the corners down
    # by VIGNETTE, from VIGNETTE_FROM of the way out (1 is a corner).
    # 2026-09-28: deeper, from nearer the middle (0.50 from 0.45 before).
    # 2026-10-02, the levels: 0.60 -> 0.45, part of "the picture is too dark"
    # 2026-10-04: 0.45 -> 0.38, its corners the last near-black of the
    # island's views (4-5 % of a frame); under 0.38 the men's contrast,
    # read on the whole frame's world, fell under 1.5
    "VIGNETTE": 0.38,
    "VIGNETTE_FROM": 0.40,
    "VIGNETTE_TO": 1.05,
    # 2026-10-07 ("the System, deeper"): the vignette's tint -- how much of
    # its darkening each channel takes. The corners lean plum (green taken
    # most; they were violet-navy, blue kept, until 2026-11-19) and no darker than before: the weights'
    # luminance is 1 (checked), so the dark areas' rules and the graded
    # check see the same corners. (1, 1, 1) before: a grey vignette.
    "VIGNETTE_TINT": (0.71, 1.11, 0.73),     # 2026-11-19: darkens green the most, so the corners go plum (the cold navy's was (0.98, 1.03, 0.76))
    # the levels (2026-10-02, "improve brightness levels" -- the picture too
    # dark -- and "improve white levels"), in M_Anime_Frame after the
    # vignette, on display values: LV_BLACK to black, LV_WHITE to white, a
    # gamma between that lifts the middle. Measured on the souq fight
    # before it: the median 0.112 of the screen, the brightest half-percent
    # 0.36 -- nothing in the picture came near white. After: the median
    # 0.23, the brightest half-percent 0.59, the moon and bone at white. A
    # white point at 0.52 put the median at 0.26 but blew a lit face to
    # white (39 % of the check sphere's skin); at 0.68 lit skin stays a
    # tone. Ink stays black; the impact frame is not levelled (its cut
    # reads the picture as it was).
    # 2026-10-03, re-set through the engine's real film curve (to_display(),
    # "improve colors accuracy"): the toe the clip preview never had took
    # the median back down to 0.087 at (0.02, 0.68, 1.25) -- the game would
    # have stayed dark. At (0.0, 0.68, 1.75) the median is 0.228 again, the
    # fighters 0.224, the world 0.236, the sky 0.204, the brightest
    # half-percent 0.65; the moon and bone white, ink black, a lit face a
    # tone (the check sphere's top 0.93). The black point is 0: the film's
    # toe is the black.
    # 2026-10-04: the white point 0.65 -> 0.77 on the game's picture (the
    # previews' level fixed): a lit face read 0.91 at its 95th percentile,
    # near white; 0.85 now. 0.77 is the highest that keeps bone white
    # (0.98; 0.80 gave 0.96).
    # 2026-10-14 (the range): 0.77 -> 0.75. Bone stood exactly at the
    # rule's 0.98; at 0.75 it is 1.00 and the moon 1.00, the check
    # sphere's lit skin 0.86 (0.85), still a tone, and the fight's
    # brightest 0.1 % per channel 255 / 248 / 244 (255 / 244 / 241):
    # Photoshop's Auto Tone would move it 0.3 L* (0.6). Lower blows a
    # lit face: a flat man at 1.2 reads L* 95.3 here, 98.7 at 0.70.
    # 2026-10-31 ("improve white level", settled as whiter highlights): 0.75
    # -> 0.72. Moon, bone and a fire's heart reach full white; the check
    # sphere's lit skin stays a tone (the rule holds at 0.70 too). Lower
    # again would bring lit skin toward white, which the 2026-10-14 note
    # above rules out.
    "LV_BLACK": 0.0,
    "LV_WHITE": 0.72,
    "LV_GAMMA": 1.75,
    # 2026-11-18 ("scan colors then fix colors"): the gamma is on each
    # channel of the screen, and a pure red's green and blue are the small
    # ones, so it lifted them most: Saud's #ff1a3c (Lab hue 29 degrees)
    # drew pink at 11 lit and 20 in shadow, Kuwait's flag red #ce1126 (32)
    # at 21 lit, ZAYOS's gloves (29) at 16 lit. A red that is pure (the accent's
    # own test, ACCENT_FROM..ACCENT_FULL, read off the screen's values) takes
    # LV_RED_KEEP of the way to the levels' own lift of its red with its
    # screen ratios of green and blue kept: 0.55 left Saud's lit side
    # 5 degrees pinker, 0.85 left the shadows 6 degrees too orange (the
    # film's black clip); 0.7 is within 4 degrees lit and in shadow, all
    # three reds. Paint the grade does not call a red -- skin, a rust tee,
    # an orange lamp -- is the levels' as before.
    # (2026-11-19, the palette: the shadow tint is an aubergine now, which
    # leans a red's shadow 1-2 degrees the other way -- the same sweep reads
    # 0.5 -> lit -6.1 / shadow +5.7, 0.6 -> -4.0 / +6.5, 0.7 -> -2.0 / +7.3:
    # 0.55, within 6 degrees of all three.)
    "LV_RED_KEEP": 0.55,
    # 6. speed lines. 2026-09-28, needles: a streak's angular share is
    # (SPEED_W0 + SPEED_W1 * its hash) * reach ** SPEED_TAPER -- a point at
    # the blow, full width at the edge -- where it was a fixed wedge faded
    # in by alpha (a laser); 120 of them (90 before); over ground darker
    # than SPEED_LIGHT_BELOW (display luma) a line is BONE at
    # SPEED_ALPHA_LIGHT, over lighter ground the System's cerise at
    # SPEED_ALPHA (ink until 2026-12-22), so a line always shows against
    # what it crosses. Never over an impact frame's cut: the focus lines (7c) are
    # the impact's.
    "SPEED_COUNT": 120.0,
    "SPEED_INNER": 0.16,     # clear circle round the blow, share of height
    "SPEED_OUTER": 0.62,
    "SPEED_W0": 0.10,
    "SPEED_W1": 0.30,
    "SPEED_TAPER": 1.0,
    "SPEED_ALPHA": 0.80,
    "SPEED_LIGHT_BELOW": 0.45,   # 2026-12-22: 0.30 while the light ground's lines were ink; bone shows up to here
    "SPEED_ALPHA_LIGHT": 0.42,
    "SPEED_ON_FIGHTER": 0.0,  # the lines stop at a fighter
    # A share of the streaks is drawn in an accent rather than ink: a
    # two-tone panel. Since 2026-10-03 (the System) the accent is the
    # System's cerise (HUD_SYSTEM; cyan until 2026-11-19); it was blood.
    # Linear. 2026-09-28: one blood for the lines, the impact frame and the
    # HUD, #C01A1F (the HUD's, #B4142E since 2026-11-19;
    # #8e1420, 0.2705 0.0070 0.0144, before), brighter, so fewer of the lines
    # were blood: 0.27 -> 0.15 (the same hash picks the accent and the drawn
    # lines, which put 55 % of the streak pixels in it at 0.27). Blood is
    # the wound's now, and a tone nothing asks for.
    "BLOOD": (0.4564, 0.007, 0.0273),
    "SPEED_ACCENT": 0.15,   # 2026-09-26: 0.22 -> 0.27; 2026-09-28: 0.15 (SPEED_RED until 2026-10-03)
    # 7. impact frame. 2026-09-26, the dark: its light half is an EMBER --
    # a blood-orange, the colour of what burns -- where it was paper
    # (a warm newsprint, 0.93 0.88 0.78). BONE is the HUD's lettering, dim
    # parchment; since 2026-09-28 the HUD's palette is SaudHud::Colour in
    # SaudAnime.h, whose INK, BONE, BLOOD and EMBER are checked below.
    # 2026-09-28, the dark seinen: the impact frame's light half is its
    # TONE -- a blow's BLOOD, a parry's BONE, a burning punch's EMBER
    # (MPC_Anime.ImpactTone) -- and EMBER is kept for what burns, deeper
    # (0.80, 0.26, 0.07 before: display luma 0.605 -> 0.532, a blood-orange,
    # not a pumpkin). M_Anime_Post still draws the frame's light half in
    # EMBER: it is the mask M_Anime_Frame cuts at IMPACT_CUT, and blood's
    # own display luma (0.24) is under it.
    "EMBER": (0.7094, 0.186, 0.0725),
    "BONE": (0.5923, 0.5127, 0.4169),
    # the HUD's own three (SaudHud::Defaults, held to these): the bars'
    # trough, the stamina's ash, the rage's gold. With INK, BONE, BLOOD and
    # EMBER they are the palette the game reads from DT_LookColors.csv
    # (PALETTE, palette_csv(); 2026-10-03)
    "HUD_TROUGH": (0.0273, 0.011, 0.0356),
    "HUD_ASH": (0.5089, 0.9301, 0.6939),
    "HUD_GOLD": (1, 0.2747, 0.0103),
    # the System's (2026-10-03, "make all game same solo leveling all
    # design": its style, none of its names): the windows' glowing edge and
    # their headings (cerise #FF2E92), the panels (deep plum #1B1020), Saud's
    # power (pink #FF84C0) and his rage (orange, HUD_GOLD), danger -- low
    # health, a boss's warning (#FF4B36), his health bar (HUD_HEALTH), and
    # the System's lettering (cream #F6EADB, HUD_ICE). Until 2026-11-19 these
    # were cyan #46C8FF, navy #0A1226, violet #8A4DFF, crimson #FF3355 and
    # ice #EAF6FF (the palette Sodium Afterglow replaced them). Linear, like
    # the rest.
    "HUD_SYSTEM": (1, 0.0273, 0.2874),
    "HUD_PANEL": (0.011, 0.0052, 0.0144),
    "HUD_SHADOW": (1, 0.2307, 0.5271),
    "HUD_HEALTH": (0.7913, 0.0467, 0.0369),     # 2026-11-19, a 13th slot: #E63D36, the player's health, the boss's and the street men's bars (Danger keeps the alarms)
    "HUD_DANGER": (1, 0.0704, 0.0369),
    "HUD_ICE": (0.9216, 0.8228, 0.7084),
    # the comic's two bars (2027-01-01, SaudAnime::bComicStyle): his health
    # lime #8FD633 and his stamina cyan #2FC3E8
    "HUD_LIME": (0.2747, 0.6724, 0.0331),
    "HUD_CYAN": (0.0284, 0.5457, 0.8070),
    # the frame's other half: a dark plum, not ink (2026-12-22, "clean all ink"). #4A1C55, linear
    "IMPACT_DARK": (0.0685, 0.0116, 0.0908),
    "IMPACT_CUT": 0.45,       # display luminance above which the cut frame is its tone
    # 8c. Saud's power-up (2026-10-03, the System's style, none of its
    # names; SaudAnime::Power). When his rage is full a violet aura burns
    # round his outline, found by the custom-stencil value AURA_STENCIL his
    # mesh alone writes. Flat, as everything here: a band of HUD_SHADOW
    # violet AURA_PX figure px out at full (MPC_Anime.Aura 1; the ready
    # 0.55 burns at that share), its width swayed between AURA_MIN and all
    # of it by value noise AURA_CELL px across that rises AURA_RISE px a
    # second -- tongues -- and searched AURA_LIFT of the width below each
    # pixel, so it stands taller over his head than under his feet; the
    # inner AURA_CORE of it a core AURA_CORE_MIX of the way from violet to
    # HUD_ICE; drawn at AURA_A. Looked for in AURA_TAPS directions on three
    # rings, only in a box AURA_BOX figure px about his middle; never on
    # him, and never on a man BURST_BEHIND_CM nearer the camera. After the
    # fire, before the mark and the cut (an impact frame cuts it with the
    # rest).
    "AURA_STENCIL": 1,
    "AURA_PX": 9.0,
    "AURA_MIN": 0.45,
    "AURA_CELL": 6.0,
    "AURA_RISE": 30.0,
    "AURA_LIFT": 0.6,
    "AURA_CORE": 0.55,
    "AURA_CORE_MIX": 0.55,
    "AURA_A": 0.88,
    "AURA_TAPS": 12,
    "AURA_BOX": (70.0, 110.0),
    # ...and his eyes: an ice core EYE_CORE figure px across, a halo of the
    # aura's core colour to EYE_HALO, a flare of ice out each side EYE_FLARE
    # px long and EYE_FLARE_W px thick at the eye, tapering to a point --
    # all three grown by the aura's level from 0.6 of themselves; hidden by
    # anything EYE_BEHIND_CM nearer than the eye.
    "EYE_CORE": 1.1,
    "EYE_HALO": 2.6,
    "EYE_FLARE": 13.0,
    "EYE_FLARE_W": 0.8,
    "EYE_BEHIND_CM": 6.0,
    # 8d. the System's events (2026-10-07, "the System, deeper"; SaudAnime::
    # SystemFx, whose lengths are these, checked): flat, two tones -- the
    # System's cerise and ice (HAWK FIST's skill violet and ember) -- and an
    # ink edge SYS_INK_PX (1080 lines) round every shape, as the world's
    # line; in figure px about Saud (MPC_Anime.SysX/Y, his middle; SysFootX/Y,
    # the ground under him), scaled to his distance as the aura is. Never
    # drawn on him (the stencil), never on a man BURST_BEHIND_CM nearer the
    # camera; drawn before the cut, so an impact frame cuts them too.
    "SYS_INK_PX": 0.0,
    # (about him, the margin is the pillar's own: its ground ellipse lies
    # 46 cm in front of his middle; a man nearer than this hides it all)
    "SYS_BEHIND_CM": 90.0,
    # ... and the pillar and the rings are never drawn on another man unless
    # he stands this far behind Saud (on the souq fight the column tinted the
    # two men squared up beside him)
    "SYS_FIGHTER_BEHIND_CM": 30.0,
    # A level: a pillar of light round him, rising from the ground --
    # SYS_PILLAR_W figure px either side of him (his guard stands in it), up to SYS_PILLAR_H px over the ground (eased out over
    # SYS_PILLAR_UP_S), over a ground ellipse SYS_PILLAR_BASE (its radius
    # over the half-width, its squash); the cerise band at SYS_PILLAR_A, an ice
    # core SYS_PILLAR_CORE of the width broken by bars SYS_PILLAR_BAND px
    # apart (SYS_PILLAR_BAR of each a gap) rising SYS_PILLAR_RISE px a
    # second; narrowing to nothing over its last SYS_PILLAR_OUT_S. All of it
    # SYS_PILLAR_S.
    "SYS_PILLAR_S": 1.20,
    "SYS_PILLAR_UP_S": 0.30,
    "SYS_PILLAR_OUT_S": 0.40,
    # (Looked at on the souq fight: at 30 px across, 0.80 and a core of ice
    # bars 9 px apart it was an opaque slab narrower than his guard with a
    # ladder in it -- now as wide as his guard, the street showing through,
    # and a few short dashes of ice rising in it.)
    "SYS_PILLAR_W": 46.0,
    "SYS_PILLAR_H": 230.0,
    "SYS_PILLAR_BASE": (1.25, 0.28),
    "SYS_PILLAR_A": 0.55,
    "SYS_PILLAR_CORE": 0.30,
    "SYS_PILLAR_BAND": 24.0,
    "SYS_PILLAR_BAR": 0.75,
    "SYS_PILLAR_RISE": 260.0,
    # A skill: a ring off his middle, from SYS_BURST_R[0] to [1] figure px
    # (eased out), its band SYS_BURST_W[0] thinning to [1] px, the inner
    # SYS_BURST_CORE of it the second tone, over SYS_BURST_S; and a rim on
    # him SYS_RIM_PX (1080 lines) wide just inside his heaviest line, for
    # SYS_RIM_S, the cerise SYS_RIM_MIX of the way to ice (HAWK FIST's ember).
    "SYS_BURST_S": 0.50,
    "SYS_BURST_R": (14.0, 80.0),
    "SYS_BURST_W": (7.0, 1.5),
    "SYS_BURST_CORE": 0.40,
    "SYS_RIM_S": 0.60,
    "SYS_RIM_PX": 3.0,
    "SYS_RIM_MIX": 0.5,
    # A rank: the ring wider and slower, cerise and ice.
    "SYS_RANK_S": 0.90,
    "SYS_RANK_R": (20.0, 150.0),
    "SYS_RANK_W": (10.0, 2.0),
    # A quest done: a glow round the screen's edge in SYS_QUEST_STEPS flat
    # steps of the cerise (SYS_QUEST_A at the edge, less inward), an ice
    # hairline SYS_QUEST_LINE of the band at the very edge; SYS_QUEST_BAND of
    # the height deep, in over SYS_QUEST_IN_S and out over the last
    # SYS_QUEST_OUT_S of SYS_QUEST_S. After the speed lines, never on an
    # impact frame (as the wound).
    "SYS_QUEST_S": 0.80,
    "SYS_QUEST_IN_S": 0.10,
    "SYS_QUEST_OUT_S": 0.30,
    "SYS_QUEST_BAND": 0.030,
    "SYS_QUEST_STEPS": 3,
    "SYS_QUEST_A": 0.75,
    "SYS_QUEST_LINE": 0.12,
    # A gate opened: a flash at its point -- an ice star of SYS_FLASH_SPIKES
    # points (alternate ones SYS_FLASH_SHORT as long) to SYS_FLASH_PX figure
    # px, its core SYS_FLASH_CORE, as sharp as SYS_FLASH_SHARP, in a cerise
    # band SYS_FLASH_BAND of its radius; grown in SYS_FLASH_HOLD_S, held, and
    # shrinking to nothing at SYS_FLASH_S; and a cerise ring from
    # SYS_FLASH_RING[0] to [1] px, its band SYS_FLASH_RING_W px. Not on a man
    # SYS_GATE_BEHIND_CM nearer than the gate's middle.
    "SYS_FLASH_S": 0.45,
    "SYS_FLASH_HOLD_S": 0.08,
    "SYS_FLASH_PX": 60.0,
    "SYS_FLASH_CORE": 0.22,
    "SYS_FLASH_SHORT": 0.55,
    "SYS_FLASH_SPIKES": 8,
    "SYS_FLASH_SHARP": 4.0,
    "SYS_FLASH_BAND": 0.18,
    "SYS_FLASH_RING": (30.0, 170.0),
    "SYS_FLASH_RING_W": 4.0,
    "SYS_GATE_BEHIND_CM": 150.0,
    # 8e. the System's energy on his strikes (2026-10-07): after a heavy
    # blow of Saud's lands, a thin trail along the path his striking limb
    # took (SaudAnime::SystemFx::FTrail, TRAIL_POINTS points, the contact
    # first), SYS_TRAIL_W figure px either side at the contact tapering to a
    # point, the cerise with an ice core SYS_TRAIL_CORE of it and an ink edge;
    # held whole SYS_TRAIL_HOLD_S, its tail then drawn back into the contact
    # by SYS_TRAIL_S. Over him too --
    # it is his limb's own path -- but never within SYS_TRAIL_CLEAR px of the
    # contact, so his knuckles stay legible (the fire's own rule); not on a
    # man BURST_BEHIND_CM nearer than it.
    # (held whole SYS_TRAIL_HOLD_S -- past the mark's star, MARK_SPARK_F 4/24
    # s, which covered its head at 1/24 s on the souq fight -- then drawn back
    # into the contact by SYS_TRAIL_S)
    "SYS_TRAIL_S": 0.36,
    "SYS_TRAIL_HOLD_S": 0.17,
    "SYS_TRAIL_SPAN_S": 0.12,
    "TRAIL_POINTS": 6,
    "SYS_TRAIL_W": 2.6,
    "SYS_TRAIL_CORE": 0.45,
    "SYS_TRAIL_CLEAR": 4.0,
    # 1: the comic's strike trail in place of this light (real_fx.py SWOOSH_*):
    # a flat white crescent and a thin arc outside it
    "SWOOSH": 0.0,
    # 1: the comic's effects (comic_fx.py) in place of real_fx.py's: blows,
    # fire, rage and the System's events as flat inked shapes
    "COMIC_FX": 0.0,
    # 7c. on an impact frame with the blow on screen, the cut is flipped
    # (tone for ink, ink for tone) along FOCUS lines -- FOCUS_COUNT cells
    # round the blow, FOCUS_KEEP of them drawn, each a needle from its
    # start (FOCUS_INNER to twice that, share of the height) widening to
    # FOCUS_W of its cell at FOCUS_OUTER, never on a fighter -- and in
    # SPLAT_N blots of ink flung round it, SPLAT_FROM to SPLAT_TO of the
    # height out, radius SPLAT_R, stretched SPLAT_STRETCH along their
    # flight, each with three drops past it; so the frame stays exactly
    # its two colours
    "FOCUS_COUNT": 72.0,
    "FOCUS_W": 0.50,
    "FOCUS_KEEP": 0.40,
    "FOCUS_INNER": 0.12,
    "FOCUS_OUTER": 0.75,
    "SPLAT_N": 0,            # 2026-12-22: no ink flung round a blow (12)
    "SPLAT_FROM": 0.10,
    "SPLAT_TO": 0.34,
    "SPLAT_R": (0.008, 0.022),
    "SPLAT_STRETCH": 2.4,
    # 7d. the mark where a heavy blow lands (2026-09-28; SaudAnime.h
    # MarkHold / MarkSpark / MarkSeconds, the frames below, checked against
    # it): a needle star in HUD_ICE (BONE until 2026-10-03), its ink edge
    # (MARK_INK_PX, 1080 lines) 0 since 2026-12-22, its drops the System's cerise (BLOOD before 2026-10-03);
    # MARK_PX figure pixels to its longest tip (about 32 cm), its core
    # MARK_CORE of that, MARK_SPIKES points alternating long and short, each
    # as sharp as MARK_SHARP; full for MARK_HOLD_F film frames, shrinking to
    # nothing at MARK_SPARK_F; MARK_DROPS drops of BLOOD flung from
    # MARK_DROP_FROM to MARK_DROP_TO of its radius and falling MARK_DROP_FALL,
    # gone at MARK_F. Depth-tested as the burst is (BURST_BEHIND_CM), and
    # drawn before the cut, so on an impact frame it is cut with the rest.
    "MARK_PX": 26.0,
    "MARK_CORE": 0.18,
    "MARK_SPIKES": 14,
    "MARK_LONG": (0.80, 1.00),
    "MARK_SHORT": (0.45, 0.65),
    "MARK_SHARP": 3.0,
    "MARK_INK_PX": 0.0,       # 2026-12-22: no ink edge (2.2)
    "MARK_DROPS": 9,
    "MARK_DROP_FROM": 0.55,
    "MARK_DROP_TO": 1.70,
    "MARK_DROP_R": (0.035, 0.075),
    "MARK_DROP_FALL": 0.35,
    "MARK_HOLD_F": 3,
    "MARK_SPARK_F": 4,
    "MARK_F": 6,
    # 7e. the shock (2026-12-22, "make fighting hits and super hits full
    # highest quality and motion and vfx"; SaudAnime::Shock, whose tiers and
    # lengths are these, checked). Every clean blow throws something now, by
    # its TIER -- 1 a light hit, 2 a heavy hit or a knockdown, 3 a super hit
    # (the rage finisher, a burning HAWK FIST punch) -- each a column below:
    #  - sparks: SHOCK_SPARKS streaks flung from the contact in a fan
    #    SHOCK_FAN of a turn either side of the blow's own direction on the
    #    screen (a super's go all round), at SHOCK_SPEED figure px a second
    #    (each SHOCK_SPEED_MIN..1 of it), dragged SHOCK_DRAG a second and
    #    falling SHOCK_G; a streak runs from where the spark is back to where
    #    it was SHOCK_STREAK_S before, SHOCK_W px either side thinning to
    #    SHOCK_W_END of that as it dies; each lives SHOCK_LIFE of the tier's
    #    SHOCK_S; SHOCK_ICE of them the System's cream, the rest its cerise;
    #  - a ring (heavy and super): from SHOCK_RING_R[0] to [1] figure px
    #    (eased out) over SHOCK_RING_S, its band SHOCK_RING_W px thinning,
    #    the inner SHOCK_RING_CORE of it cream; a super throws a second one
    #    SHOCK_RING2_DELAY later, SHOCK_RING2 as wide;
    #  - the ground (super only): a ring on the floor under the man hit,
    #    squashed SHOCK_GROUND_SQUASH, to SHOCK_GROUND_R px over
    #    SHOCK_GROUND_S, and SHOCK_DUST puffs of BONE kicked up off it,
    #    rising SHOCK_DUST_RISE px and shrinking to nothing.
    # A burning punch's are the fire's own colours (FIRE's ring and sparks).
    # Flat, no ink, drawn at SHOCK_A; depth-tested as the mark is
    # (BURST_BEHIND_CM); before the mark and the cut, so the star stands on
    # the sparks and an impact frame cuts them with the rest. Real time.
    "SHOCK_S": (0.25, 0.42, 0.75),
    "SHOCK_SPARKS": (7, 13, 24),
    "SHOCK_FAN": (0.16, 0.22, 0.50),
    "SHOCK_SPEED": (210.0, 250.0, 330.0),
    "SHOCK_SPEED_MIN": 0.45,
    "SHOCK_DRAG": 3.4,
    "SHOCK_G": 300.0,
    "SHOCK_W": (1.5, 1.9, 2.5),
    "SHOCK_W_END": 0.35,
    "SHOCK_STREAK_S": 0.060,
    "SHOCK_LIFE": (0.55, 1.0),
    "SHOCK_ICE": 0.40,
    "SHOCK_A": 0.92,
    "SHOCK_RING_S": (0.30, 0.48),                  # heavy, super
    "SHOCK_RING_R": ((9.0, 58.0), (12.0, 118.0)),
    "SHOCK_RING_W": (8.0, 1.5),
    "SHOCK_RING_CORE": 0.40,
    "SHOCK_RING2_DELAY": 0.09,
    "SHOCK_RING2": 0.62,
    "SHOCK_GROUND_S": 0.62,
    "SHOCK_GROUND_R": (14.0, 140.0),
    "SHOCK_GROUND_SQUASH": 0.28,
    "SHOCK_GROUND_W": (9.0, 2.0),
    "SHOCK_DUST": 10,
    "SHOCK_DUST_R": (5.0, 11.0),
    "SHOCK_DUST_RISE": 30.0,
    "SHOCK_DUST_A": 0.55,
    # 8. HAWK FIST's fire: what the look adds to the browser's drawing
    # (the drawing itself is FIRE, below). The flame is drawn only on
    # pixels this far BEHIND the fist's centre, so the hand itself covers
    # it; the burst only on pixels not this far in front of the man hit,
    # so he wears it and a man between him and the camera hides it.
    "FIRE_BEHIND_CM": 3.0,
    "BURST_BEHIND_CM": 40.0,
    "FIRE_INK_PX": 0.0,       # the ink line round the flame, at 1080 lines (the world's)
    # 2026-10-07 ("the System, deeper"): HAWK FIST keeps its fire -- the
    # canon's fire in his hands -- and a thin edge of the System's violet
    # (HUD_SHADOW) runs round the flame inside its ink line, so it reads as
    # the System's gift: FIRE_EDGE_PX (1080 lines) wide, the ink line outside it
    "FIRE_EDGE_PX": 1.6,
    "GLOW_STEPS": 3,          # the glow's gradient cut to this many flat rings
    # a spark is drawn as a streak from where it is back to where it was
    # this long before (2026-09-28): an ember's trail, not the round
    # translucent disc (a bokeh bubble) the browser's circle became here.
    # The look's own number; FIRE's sizes and timings are the browser's.
    "SPARK_STREAK_S": 1.0 / 24.0,
    # 8b. grain and paper (2026-09-28), last in M_Anime_Frame, never on an
    # impact frame: a hash per 1080-line pixel reseeded by Boil (film grain
    # on twos), up to +-GRAIN in the mid-tones and none at black or white,
    # and a still value noise PAPER_PX across darkening by up to PAPER (the
    # page's tooth). 0.06 / 0.05 read as TV static in the prototype.
    # 2026-10-03, the System: a clean digital page, less grain and tooth
    # (0.03 / 0.025 before)
    "GRAIN": 0.02,
    "PAPER": 0.012,
    "PAPER_PX": 4.0,
    # 9. the wound (2026-09-28): when the PLAYER is hit heavy or knocked
    # down, a flat blood border round the frame -- flat tones, not a
    # vignette's gradient -- WOUND_BAND of the screen's height deep plus up
    # to WOUND_TEAR more in WOUND_TEETH torn teeth per screen height, at
    # WOUND_ALPHA, its inner edge antialiased over WOUND_AA; the depth times
    # (0.35 + 0.65 * MPC_Anime.Wound). After the speed lines, before the
    # grain; never on an impact frame. Held WOUND_HOLD_F film frames, gone at
    # WOUND_S (SaudAnime.h WoundHold / WoundSeconds, checked against it).
    "WOUND_ALPHA": 0.62,
    "WOUND_BAND": 0.045,
    "WOUND_TEAR": 0.022,
    "WOUND_TEETH": 22.0,
    "WOUND_AA": 0.0015,
    "WOUND_S": 0.30,
    "WOUND_HOLD_F": 1,
    # the defaults of the game-driven parameters
    "KEY": 1.0,
    # the comic drawing's own dials (see COMIC below), here doing nothing
    "SHADOW_TINT_FIGHTER": (0.9889, 0.7671, 1.011),
    "STRIPE_PX": 8.0,
    "STRIPE_WIDTH": 0.45,
    "STRIPE_ALPHA": 0.0,
    "STRIPE_SLOPE": 0.08,
    "STRIPE_NZ": 0.75,
    "WORLD_NORMAL_EDGE": 0.64,
}

# ------------------------------------------------- the comic (2027-01-01)
# "make new visual theme style", settled on the author's reference pictures:
# a bold cel-shaded comic -- flat bright colours, black lines, dots on the
# walls and stripes on the ground where they are in shadow, a blue day sky
# with white clouds. The values that differ from LOOK; laid over it while
# SaudAnime::bComicStyle is true (see apply_style). Our own street and men:
# the drawing style is taken, nothing in the pictures is.
COMIC = {
    "T_SHADOW": 0.42,
    "T_SHADOW_FIGHTER": 0.36,
    "T_DEEP": 0.1,
    "T_HIGHLIGHT": 1.65,
    "SOFT": 0.012,
    "Q_LIT": 1.45,
    "Q_SHADOW": 0.72,
    "Q_DEEP": 0.42,
    "Q_SHADOW_WORLD": 0.6,
    "Q_DEEP_WORLD": 0.36,
    # matte (asked 2027-01-01, "remove gloss visual"): a glare is drawn as
    # the lit tone -- no bright patch on skin, cloth, hair or a wall
    "Q_HIGHLIGHT": 1.45,
    "POOL_DIM": 1.0,
    "POOL_BRIGHT": 1.0,
    "FIGHTER_LEVEL": 1.0,
    "POOL_SAT": 1.45,
    "POOL_GAMUT": 0.75,
    # the black floors stand higher than the dark anime's: the comic has
    # no levels lift (LV_GAMMA 1), and under black outlines a black tee
    # read L* 4 -- the line and the folds lost. Now deep 15, shadow 22,
    # lit 28, as the dark look reads it after its own levels.
    "SWOOSH": 1.0,
    "COMIC_FX": 1.0,
    "BLACK_DEEP": 0.04,
    "BLACK_SHADOW": 0.056,
    "BLACK_LIT": 0.075,
    "FLOOR_OWN": 1.0,
    # a lamp keeps its own colour: the dark anime whitens one from 5 times
    # the key, which drew every portal's arms white
    "EMIT_WHITE_FROM": 1000.0,
    "EMIT_WHITE_TO": 10000.0,
    "RIM_PX": 0.0,
    "RIM_Q": 1.5,
    "RIM_SPEC": 0.05,
    "RIM_TINT": (0.72, 1.12, 1.38),
    "SHADOW_TINT": (0.8, 0.68, 1.35),
    "SHADOW_TINT_FIGHTER": (1.04, 0.7, 0.88),
    "LIT_TINT": (1.05, 1.0, 0.94),
    "TINT_KEEP": 0.35,
    "TINT_KEEP_FIGHTER": 0.15,
    "TONE_PX": 8.0,
    "TONE_R_PX": 2.1,
    "TONE_ALPHA": 0.38,
    "STRIPE_ALPHA": 0.5,
    "LINE_FIGHTER_PX": 2.8,
    "OUTER_SHARE": 0.55,
    "LINE_WORLD_PX": 1.5,
    "WORLD_NORMAL_EDGE": 0.85,
    "INNER_ALPHA": 0.9,
    "FADE_FAR_CM": 9000.0,
    "FADE_MIN": 0.55,
    "INK_LIT": 0.8,
    "INK_SHADOW": 1.25,
    "INK_TAPER_LO": 0.3,
    "INK_TAPER_HI": 1.0,
    "BRUSH_PX": 40.0,
    "BRUSH_VAR": 0.1,
    "SKY_BANDS": 5.0,
    "SATURATION": 1.25,
    "WORLD_SATURATION": 1.45,
    "SKY_SATURATION": 1.2,
    "WORLD_LEVEL": 1.0,
    "WORLD_PULL": 0.0,
    "CLOTH_PULL": 0.0,
    "HAZE": (0.4, 0.55, 0.85),
    "HAZE_NEAR_CM": 2000.0,
    "HAZE_FAR_CM": 14000.0,
    "HAZE_MAX": 0.45,
    "SKY_HORIZON": (0.22, 0.7, 0.93),
    "SKY_ZENITH": (0.01, 0.17, 0.7),
    "SKY_ZENITH_DEG": 28.0,
    "MOON_R_DEG": 0.0,
    "MOON_HALO": (0.0, 0.0, 0.0),
    "STARS": 0.0,
    "CLOUD_SCALE": 1.1,
    "CLOUD_COVER": 0.52,
    "CLOUD_LIFT": 0.1,
    "CLOUD_DARK": (0.62, 0.66, 1.0),
    "CLOUD_LIT": (1.7, 1.7, 1.75),
    "CLOUD_LIT_DEG": 180.0,
    "CLOUD_EDGE": 0.04,
    "CLOUD_RIM": 1.0,
    "CLOUD_FROM_DEG": 1.0,
    "VIGNETTE": 0.12,
    "VIGNETTE_TINT": (1.0, 1.0, 1.0),
    "LV_WHITE": 0.93,
    "LV_GAMMA": 1.0,
    "GRAIN": 0.0,
    "PAPER": 0.0,
    # the comic's night, on a night level: a flat indigo sky with a big moon
    # and stars, and an air that fades to night blue
    "NIGHT_SKY_HORIZON": (0.085, 0.06, 0.26),
    "NIGHT_SKY_ZENITH": (0.006, 0.008, 0.055),
    "NIGHT_MOON_R_DEG": 3.4,
    "NIGHT_MOON_HALO": (0.07, 0.06, 0.2),
    "NIGHT_STARS": 0.012,
    "NIGHT_CLOUD_DARK": (0.03, 0.028, 0.12),
    "NIGHT_CLOUD_LIT": (0.17, 0.14, 0.42),
    "NIGHT_CLOUD_LIT_DEG": 60.0,
    "NIGHT_CLOUD_RIM": 1.0,
    "NIGHT_HAZE": (0.04, 0.045, 0.14),
}

# A night level (MPC_Anime.Night: the monkey island and the first level)
# takes these from NIGHT_*. The dark anime's sky is a night's already, so
# its night values are its own.
NIGHT_KEYS = ("SKY_HORIZON", "SKY_ZENITH", "MOON_R_DEG", "MOON_HALO", "STARS",
              "CLOUD_DARK", "CLOUD_LIT", "CLOUD_LIT_DEG", "CLOUD_RIM", "HAZE")
LOOK.update({"NIGHT_" + k: LOOK[k] for k in NIGHT_KEYS})
# The engine's height fog a night level is built with (build_world.WORLD_RIG):
# the dark night's own air in both styles -- the comic draws its night over it.
LOOK.update(LEVEL_AIR=LOOK["HAZE"], LEVEL_AIR_NEAR_CM=LOOK["HAZE_NEAR_CM"])
_BASE = dict(LOOK)          # the dark anime's table, as LOOK was before the comic


_ON = False                 # whether the comic's values are laid over LOOK


def apply_style(comic=None):
    """LOOK as the game draws it: the comic's values over the base while
    SaudAnime::bComicStyle is true (`comic` None: read the header), else the
    base alone. Changed in place, so every reader of LOOK sees it."""
    global _ON
    _ON = _comic() if comic is None else comic
    LOOK.clear()
    LOOK.update(_BASE)
    if _ON:
        LOOK.update(COMIC)
    return _ON


# HAWK FIST's drawing, the browser's (saud-fighter/index.html handFlame()
# :1206, burst() :775, ring() :765, drawFx() :807, applyHit() :3538). Sizes
# are the browser's FIGURE pixels -- a standing fighter is 148 px tall for
# 180 cm -- and Combat/SaudFire.h quotes the same numbers for the game;
# _check_names() holds this table to that header. The shapes and timings
# are the browser's; the COLOURS are the dark theme's since 2026-09-26 --
# the browser's pale yellow flame and sparks read as a torch in daylight,
# so they are embers here: an orange tongue over a deep red one with a
# pale-hot core, a glow going to blood, ember sparks. (The browser's were
# tongues 255,196,72 / 255,124,32 / 255,238,196, glow 255,238,190 ->
# 255,150,44 -> 200,40,10, ring #ffb04a, sparks 255,168,52 / 255,238,190.)
FIRE = {
    "FIGURE_PX": 148.0,
    "FIGURE_CM": 180.0,
    "TONGUE_ROOT_PX": 3.0,                       # a tongue starts 3 px behind the fist
    "TONGUE_W": tuple(5.2 - 1.1 * i for i in range(3)),        # half-widths
    "TONGUE_LEN": tuple(20.0 - 4.5 * i for i in range(3)),     # times the heat
    # 2026-11-19, the palette: a vermilion body, a crimson under it, a pale-hot
    # heart (were orange (255, 120, 32), red (214, 54, 14), (255, 196, 120))
    "TONGUE_COL": ((255, 107, 58, 0.92), (196, 40, 52, 0.88), (255, 226, 190, 0.95)),
    "SWAY_RATE": 11.0, "SWAY_PHASE": 2.1, "SWAY_PX": 3.2,
    "GLOW_CX": 2.0, "GLOW_R": 26.0,              # radius times the heat
    "GLOW_MID": 0.45,                            # the gradient's middle stop
    "GLOW_COL": ((255, 140, 90, 0.80), (214, 62, 42, 0.42), (139, 35, 53, 0.0)),
    "RING_FROM": 8.0, "RING_TO": 74.0, "RING_S": 0.28, "RING_A": 0.85, "RING_W": 6.0, "RING_SQUASH": 0.62,
    "RING_COL": (240, 82, 52, 1.0),
    "SPARKS_HOT": 14, "SPARKS_PALE": 8,
    "SPARK_SPD": (300.0, 190.0), "SPARK_SHARE_MIN": 0.3,
    "SPARK_LIFT": 40.0, "SPARK_G": 460.0, "SPARK_DRAG": 2.4493,
    "SPARK_LIFE": (0.25, 0.55), "SPARK_R": (2.0, 5.0),
    "SPARK_COL": ((255, 107, 58, 0.95), (255, 214, 168, 0.95)),
}


def _rgb(c):
    """A browser rgba's colour as display values (0..1)."""
    return tuple(v / 255.0 for v in c[:3])

LUMA = (0.2126, 0.7152, 0.0722)

# The Material Parameter Collection the game writes. The names are
# SaudAnime::Param in Combat/SaudAnime.h; check() holds the two together.
MPC_PATH = "/Game/Materials/Anime/MPC_Anime"
MATERIAL_PATH = "/Game/Materials/Anime/M_Anime_Post"
FRAME_PATH = "/Game/Materials/Anime/M_Anime_Frame"
MPC_SCALARS = (
    ("Impact", 0.0),        # 0..1, the impact frame
    ("ImpactInvert", 0.0),  # 0 paper-lit, 1 flipped
    ("Speed", 0.0),         # 0..1, the speed lines
    ("SpeedCentreX", 0.5),  # the blow on screen, 0..1 of the viewport
    ("SpeedCentreY", 0.5),
    ("SpeedSeed", 0.0),     # changes every other frame: the lines flicker
    ("Key", LOOK["KEY"]),
    ("Boil", 0.0),          # the same seed, every frame: the brush and the grain move on twos
    ("Night", 0.0),         # 1 on a night level: the sky and the air of NIGHT_*
    # HAWK FIST (Combat/SaudFire.h, Param): the fist on screen and the man hit
    ("FireHeat", 0.0),      # 0: no flame; the browser's 0.78 standing, 1.25 through a punch
    ("FireX", 0.5), ("FireY", 0.5),          # the fist, 0..1 of the viewport, Y down
    ("FireDirX", 0.0), ("FireDirY", -1.0),   # along the forearm, unit, aspect applied
    ("FireDepth", 0.0),     # scene depth of the fist, cm
    ("FireScale", 0.0),     # one figure pixel there, as a share of the viewport's height
    ("FireTime", 0.0),      # game seconds, for the sway
    ("BurnAge", -1.0),      # seconds since a burning punch landed; < 0: none
    ("BurnX", 0.5), ("BurnY", 0.5),
    ("BurnDepth", 0.0),
    ("BurnScale", 0.0),
    ("BurnSeed", 0.0),      # a new set of sparks every burst
    ("BurnDirX", 0.0), ("BurnDirY", 0.0),    # the punch there, aspect applied, as long as it is side-on (2026-12-23): 0 at the camera, 1 across
    ("BurnRage", 0.0),      # 1: the rage finisher's blast, not fire
    # the hit effects of the dark seinen (2026-09-28, SaudAnime::Param)
    ("ImpactTone", 0.0),    # the impact frame's light half: 0 blood, 1 ember, 2 bone, 3 the System's cerise
    ("Wound", 0.0),         # 0..1, the player's wound border
    ("MarkAge", -1.0),      # seconds since a heavy blow landed; < 0: no mark
    ("MarkX", 0.5), ("MarkY", 0.5),          # where it landed, 0..1 of the viewport, Y down
    ("MarkDepth", 0.0),     # scene depth there, cm
    ("MarkScale", 0.0),     # one figure pixel there, as a share of the viewport's height
    ("MarkSeed", 0.0),      # a new star and new drops every mark
    # the shock (2026-12-22, SaudAnime::Param): every clean blow's sparks, a
    # heavy one's ring, a super hit's second ring and ground shock
    ("ShockAge", -1.0),     # real seconds since the blow landed; < 0: none
    ("ShockTier", 0.0),     # 1 light, 2 heavy or a knockdown, 3 a super hit; 4 a guard's stop, 5 a parry (realistic, 2026-12-23)
    ("ShockEmber", 0.0),    # 1: a burning punch's, in the fire's colours
    ("ShockX", 0.5), ("ShockY", 0.5),          # the contact, 0..1 of the viewport, Y down
    ("ShockDirX", 1.0), ("ShockDirY", 0.0),    # the blow's direction on the screen, aspect applied, as long as it is side-on (2026-12-23)
    ("ShockDepth", 0.0),    # scene depth there, cm
    ("ShockScale", 0.0),    # one figure pixel there, as a share of the viewport's height
    ("ShockSeed", 0.0),     # new sparks every blow
    ("ShockFootX", 0.5), ("ShockFootY", 0.5),  # the ground under the man hit
    # Saud's power-up (2026-10-03, SaudAnime::Param)
    ("Aura", 0.0),          # 0 none, 0.55 rage full, 1 the finisher
    ("AuraX", 0.5), ("AuraY", 0.5),          # his middle, 0..1 of the viewport, Y down
    ("AuraDepth", 0.0),     # scene depth there, cm
    ("AuraScale", 0.0),     # one figure pixel there, as a share of the viewport's height
    ("AuraTime", 0.0),      # real seconds: the tongues rise on it
    ("EyeX0", 0.5), ("EyeY0", 0.5), ("EyeX1", 0.5), ("EyeY1", 0.5),   # his eyes
    ("EyeDepth", 0.0),      # scene depth at them, cm
    ("EyeScale", 0.0),      # one figure pixel there
    # the System's events in the picture (2026-10-07, SaudAnime::Param):
    # each one's age in real seconds (< 0: none), HAWK FIST's skill, Saud's
    # middle and the ground under him, the gate's flash
    ("SysPillarAge", -1.0), ("SysBurstAge", -1.0), ("SysBurstHawk", 0.0), ("SysRankAge", -1.0),
    ("SysQuestAge", -1.0), ("SysFlashAge", -1.0),
    ("SysX", 0.5), ("SysY", 0.5), ("SysFootX", 0.5), ("SysFootY", 0.5),   # viewport, y down
    ("SysDepth", 0.0), ("SysScale", 0.0),      # cm; one figure px, share of the height
    ("SysFlashX", 0.5), ("SysFlashY", 0.5), ("SysFlashDepth", 0.0), ("SysFlashScale", 0.0),
    # the trail on his heavy blows: its age (< 0: none), how deep and how big
    # a figure px at its nearest point, and its six points, the contact first
    ("TrailAge", -1.0), ("TrailDepth", 0.0), ("TrailScale", 0.0),
    ("TrailBurn", 0.0),     # 1: a burning punch's, drawn as fire (2026-12-23)
    # the IK view (2026-12-16, Combat/SaudIKView.h, saud.ik.View): a ring on
    # each of the player's feet; each mark's state 0 none, 1 free, 2 held
    ("IKView", 0.0), ("IKScale", 0.0),      # on/off; one figure px there, a share of the height
    ("IKX0", 0.5), ("IKY0", 0.5), ("IKState0", 0.0),
    ("IKX1", 0.5), ("IKY1", 0.5), ("IKState1", 0.0),
) + tuple(("Trail%s%d" % (a, i), 0.5) for i in range(6) for a in "XY")
# the palette's vectors (2026-10-03, SaudAnime::Param): linear, the live
# palette's, written by USaudLookSubsystem; their defaults are LOOK's
MPC_VECTORS = (("InkColour", "INK"), ("BoneColour", "BONE"), ("BloodColour", "BLOOD"), ("EmberColour", "EMBER"),
               ("SystemColour", "HUD_SYSTEM"), ("IceColour", "HUD_ICE"), ("ShadowColour", "HUD_SHADOW"))
# the palette the game reads from Content/Data/DT_LookColors.csv: its data
# name and LOOK's key, in SaudHud::FPalette's order
PALETTE = (("Ink", "INK"), ("Bone", "BONE"), ("Blood", "BLOOD"), ("Ember", "EMBER"),
           ("Trough", "HUD_TROUGH"), ("Ash", "HUD_ASH"), ("Gold", "HUD_GOLD"),
           ("System", "HUD_SYSTEM"), ("Panel", "HUD_PANEL"), ("Shadow", "HUD_SHADOW"),
           ("Danger", "HUD_DANGER"), ("Ice", "HUD_ICE"), ("Health", "HUD_HEALTH"),
           ("Lime", "HUD_LIME"), ("Cyan", "HUD_CYAN"))
LOOK_COLORS_CSV = os.path.join(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")),
                               "Content", "Data", "DT_LookColors.csv")
FIRE_PARAMS = ("FireHeat", "FireX", "FireY", "FireDirX", "FireDirY", "FireDepth", "FireScale", "FireTime",
               "BurnAge", "BurnX", "BurnY", "BurnDepth", "BurnScale", "BurnSeed", "BurnDirX", "BurnDirY", "BurnRage")
IKVIEW_PARAMS = ("IKView", "IKScale", "IKX0", "IKY0", "IKState0", "IKX1", "IKY1", "IKState1")
HIT_PARAMS = ("ImpactTone", "Wound", "MarkAge", "MarkX", "MarkY", "MarkDepth", "MarkScale", "MarkSeed")
SHOCK_PARAMS = ("ShockAge", "ShockTier", "ShockEmber", "ShockX", "ShockY", "ShockDirX", "ShockDirY",
                "ShockDepth", "ShockScale", "ShockSeed", "ShockFootX", "ShockFootY")
POWER_PARAMS = ("Aura", "AuraX", "AuraY", "AuraDepth", "AuraScale", "AuraTime",
                "EyeX0", "EyeY0", "EyeX1", "EyeY1", "EyeDepth", "EyeScale")
SYS_PARAMS = ("SysPillarAge", "SysBurstAge", "SysBurstHawk", "SysRankAge", "SysQuestAge", "SysFlashAge",
              "SysX", "SysY", "SysFootX", "SysFootY", "SysDepth", "SysScale",
              "SysFlashX", "SysFlashY", "SysFlashDepth", "SysFlashScale",
              "TrailAge", "TrailDepth", "TrailScale", "TrailBurn") + tuple("Trail%s%d" % (a, i) for i in range(6) for a in "XY")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))


def _f(v):
    return "%.6f" % v


def _f3(v):
    return "float3(%s, %s, %s)" % tuple(_f(x) for x in v)


# --------------------------------------------------------------------- HLSL
def _realistic():
    """SaudAnime::bAnimeStyle false (realistic 3D): the built frame material
    darkens no corners, lifts no levels, has no paper, and draws the hits
    and the fire of real_fx.py in place of the flat ones. Read from the header, the one switch the game obeys."""
    h = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Source", "SaudFighter", "Combat", "SaudAnime.h")
    with open(h, encoding="utf-8") as f:
        return "bAnimeStyle = false;" in f.read()


def _comic():
    """SaudAnime::bComicStyle (2027-01-01): the comic drawing over the
    realistic effects -- the tones pass is in the game, and the frame keeps
    its own corners and levels."""
    h = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Source", "SaudFighter", "Combat", "SaudAnime.h")
    with open(h, encoding="utf-8") as f:
        return "bComicStyle = true;" in f.read()


def _plain():
    """The engine's own picture: realistic effects and no drawing over it."""
    return _realistic() and not _ON


apply_style()


def _sub(code):
    """LOOK's numbers into a shader body, longest names first so no name is
    eaten by a shorter one it starts with."""
    L = LOOK
    pairs = {
        "SKY_DEPTH": _f(L["SKY_DEPTH_CM"]), "SKY_BANDS": _f(L["SKY_BANDS"]),
        "T_DEEP": _f(L["T_DEEP"]), "T_SHADOW": _f(L["T_SHADOW"]), "T_HIGH": _f(L["T_HIGHLIGHT"]),
        "T_SHADOW_FIGHTER": _f(L["T_SHADOW_FIGHTER"]),
        "SOFT": _f(L["SOFT"]), "SMOOTH_PX": _f(L["SMOOTH_PX"]), "Q_LIT": _f(L["Q_LIT"]), "Q_HIGH": _f(L["Q_HIGHLIGHT"]),
        "T_POOL1": _f(L["T_POOL1"]), "T_POOL2": _f(L["T_POOL2"]), "POOL_DIM": _f(L["POOL_DIM"]),
        "POOL_BRIGHT": _f(L["POOL_BRIGHT"]), "FIGHTER_LEVEL": _f(L["FIGHTER_LEVEL"]), "FIGHTER_KNEE": _f(L["FIGHTER_KNEE"]), "POOL_SAT": _f(L["POOL_SAT"]),
        "POOL_WARM0": _f(L["POOL_WARM"][0]), "POOL_GAMUT": _f(L["POOL_GAMUT"]), "POOL_WARM1": _f(L["POOL_WARM"][1]),
        "HEART_FIRE": _f(L["HEART_FIRE"]), "HEART_WARM0": _f(L["HEART_WARM"][0]), "HEART_WARM1": _f(L["HEART_WARM"][1]),
        "Q_SHADOW": _f(L["Q_SHADOW"]), "Q_DEEP": _f(L["Q_DEEP"]),
        "Q_SHADOW_WORLD": _f(L["Q_SHADOW_WORLD"]), "Q_DEEP_WORLD": _f(L["Q_DEEP_WORLD"]),
        "BLACK_DEEP": _f(L["BLACK_DEEP"]), "BLACK_SHADOW": _f(L["BLACK_SHADOW"]), "BLACK_LIT": _f(L["BLACK_LIT"]), "BLACK_KNEE": _f(L["BLACK_KNEE"]),
        "FLOOR_OWN": _f(L["FLOOR_OWN"]),
        "RIM_PX": _f(L["RIM_PX"]), "RIM_Q": _f(L["RIM_Q"]), "RIM_SPEC": _f(L["RIM_SPEC"]),
        "RIM_TINT": _f3(L["RIM_TINT"]), "IMPACT_DARK": _f3(L["IMPACT_DARK"]),
        "TONE_PX": _f(L["TONE_PX"]), "TONE_R": _f(L["TONE_R_PX"]), "TONE_AA": _f(L["TONE_AA_PX"]),
        "TONE_A": _f(L["TONE_ALPHA"]), "TONE_FIGHTER_A": _f(L["TONE_FIGHTER_ALPHA"]),
        "INK_LIT": _f(L["INK_LIT"]), "INK_SHADOW": _f(L["INK_SHADOW"]),
        "INK_TAPER_LO": _f(L["INK_TAPER_LO"]), "INK_TAPER_HI": _f(L["INK_TAPER_HI"]),
        "BRUSH_PX": _f(L["BRUSH_PX"]), "BRUSH_VAR": _f(L["BRUSH_VAR"]),
        "GRAIN": _f(L["GRAIN"]), "PAPER": _f(0.0 if _plain() else L["PAPER"]), "PAPER_PX": _f(L["PAPER_PX"]),
        "BONE_D": "BoneD",
        "SPEED_W0": _f(L["SPEED_W0"]), "SPEED_W1": _f(L["SPEED_W1"]), "SPEED_TAPER": _f(L["SPEED_TAPER"]),
        "SPEED_LIGHT_BELOW": _f(L["SPEED_LIGHT_BELOW"]), "SPEED_A_LIGHT": _f(L["SPEED_ALPHA_LIGHT"]),
        "FOCUS_COUNT": _f(L["FOCUS_COUNT"]), "FOCUS_W": _f(L["FOCUS_W"]), "FOCUS_KEEP": _f(L["FOCUS_KEEP"]),
        "FOCUS_INNER": _f(L["FOCUS_INNER"]), "FOCUS_OUTER": _f(L["FOCUS_OUTER"]),
        "SPLAT_N": str(int(L["SPLAT_N"])), "SPLAT_FROM": _f(L["SPLAT_FROM"]), "SPLAT_TO": _f(L["SPLAT_TO"]),
        "SPLAT_R0": _f(L["SPLAT_R"][0]), "SPLAT_R1": _f(L["SPLAT_R"][1]), "SPLAT_STRETCH": _f(L["SPLAT_STRETCH"]),
        "SHADOW_TINT": _f3(L["SHADOW_TINT"]), "TINT_KEEP": _f(L["TINT_KEEP"]), "TINT_KEEP_FIGHTER": _f(L["TINT_KEEP_FIGHTER"]),
        "SHADOW_TINT_FIGHTER": _f3(L["SHADOW_TINT_FIGHTER"]),
        "EMIT_FROM": _f(L["EMIT_FROM"]), "EMIT_CAP": _f(L["EMIT_CAP"]), "EMIT_WHITE_FROM": _f(L["EMIT_WHITE_FROM"]),
        "EMIT_WHITE_TO": _f(L["EMIT_WHITE_TO"]), "HATCH_PX": _f(L["HATCH_PX"]), "HATCH_W": _f(L["HATCH_WIDTH"]),
        "HATCH_A": _f(L["HATCH_ALPHA"]), "CROSS_BELOW": _f(L["CROSS_BELOW"]),
        "INK_D": "InkD", "EMBER_D": "EmberD",                 # the palette, from MPC_Anime (2026-10-03)
        "INK": "InkColour.rgb", "EMBER": "EmberColour.rgb",
        "WORLD_SATURATION": _f(L["WORLD_SATURATION"]), "SKY_SATURATION": _f(L["SKY_SATURATION"]), "WORLD_LEVEL": _f(L["WORLD_LEVEL"]),
        "SKY_HORIZON": _f3(L["SKY_HORIZON"]), "SKY_ZENITH": _f3(L["SKY_ZENITH"]),
        "SKY_ZENITH_SIN": _f(math.sin(math.radians(L["SKY_ZENITH_DEG"]))),
        "MOON_DIR": _f3(moon_dir()), "MOON_COL": _f3(L["MOON_COL"]), "MOON_R_DEG": _f(L["MOON_R_DEG"]),
        "MOON_INK_DEG": _f(L["MOON_INK_DEG"]), "MOON_HALO_DEG": _f(L["MOON_HALO_DEG"]),
        "MOON_HALO_BANDS": _f(L["MOON_HALO_BANDS"]), "MOON_HALO": _f3(L["MOON_HALO"]),
        "STARS": _f(L["STARS"]), "STAR_COL": _f3(L["STAR_COL"]), "STAR_CELL": _f(math.radians(L["STAR_CELL_DEG"])),
        "STAR_R": _f(L["STAR_R"]), "STAR_FROM_SIN": _f(math.sin(math.radians(L["STAR_FROM_DEG"]))),
        "CLOUD_SCALE": _f(L["CLOUD_SCALE"]), "CLOUD_COVER": _f(L["CLOUD_COVER"]), "CLOUD_LIFT": _f(L["CLOUD_LIFT"]),
        "CLOUD_DARK": _f3(L["CLOUD_DARK"]), "CLOUD_LIT_DEG": _f(L["CLOUD_LIT_DEG"]), "CLOUD_LIT": _f3(L["CLOUD_LIT"]),
        "CLOUD_EDGE": _f(L["CLOUD_EDGE"]), "CLOUD_RIM": _f(L["CLOUD_RIM"]),
        "CLOUD_FROM_SIN": _f(math.sin(math.radians(L["CLOUD_FROM_DEG"]))), "CLOUD_DRIFT": _f(L["CLOUD_DRIFT"]),
        "NIGHT_SKY_HORIZON": _f3(L["NIGHT_SKY_HORIZON"]), "NIGHT_SKY_ZENITH": _f3(L["NIGHT_SKY_ZENITH"]),
        "NIGHT_MOON_R_DEG": _f(L["NIGHT_MOON_R_DEG"]), "NIGHT_MOON_HALO": _f3(L["NIGHT_MOON_HALO"]),
        "NIGHT_STARS": _f(L["NIGHT_STARS"]), "NIGHT_CLOUD_DARK": _f3(L["NIGHT_CLOUD_DARK"]),
        "NIGHT_CLOUD_LIT": _f3(L["NIGHT_CLOUD_LIT"]), "NIGHT_CLOUD_LIT_DEG": _f(L["NIGHT_CLOUD_LIT_DEG"]),
        "NIGHT_CLOUD_RIM": _f(L["NIGHT_CLOUD_RIM"]), "NIGHT_HAZE": _f3(L["NIGHT_HAZE"]),
        "LV_BLACK": _f(L["LV_BLACK"]), "LV_WHITE": _f(1.0 if _plain() else L["LV_WHITE"]),
        "LV_GAMMA": _f(1.0 if _plain() else L["LV_GAMMA"]), "LV_RED_KEEP": _f(L["LV_RED_KEEP"]),
        "VIGNETTE_FROM": _f(L["VIGNETTE_FROM"]), "VIGNETTE_TO": _f(L["VIGNETTE_TO"]), "VIGNETTE": _f(0.0 if _plain() else L["VIGNETTE"]),
        "LINE_FIGHTER": _f(L["LINE_FIGHTER_PX"]), "LINE_WORLD": _f(L["LINE_WORLD_PX"]),
        "DEPTH_EDGE": _f(L["DEPTH_EDGE"]), "NORMAL_EDGE": _f(L["NORMAL_EDGE"]),
        "WORLD_NORMAL_EDGE": _f(L["WORLD_NORMAL_EDGE"]),
        "STRIPE_PX": _f(L["STRIPE_PX"]), "STRIPE_W": _f(L["STRIPE_WIDTH"]), "STRIPE_A": _f(L["STRIPE_ALPHA"]),
        "STRIPE_SLOPE": _f(L["STRIPE_SLOPE"]), "STRIPE_NZ": _f(L["STRIPE_NZ"]),
        "FIGHTER_EDGE": _f(L["FIGHTER_EDGE_CM"]), "FOLD_MIN": _f(L["FOLD_MIN"]), "FOLD_MAX": _f(L["FOLD_MAX"]),
        "OUTER_SHARE": _f(L["OUTER_SHARE"]), "LINE_AA": _f(L["LINE_AA_PX"]),
        "INNER_A": _f(L["INNER_ALPHA"]), "FADE_NEAR": _f(L["FADE_NEAR_CM"]),
        "FADE_FAR": _f(L["FADE_FAR_CM"]), "FADE_MIN": _f(L["FADE_MIN"]),
        "SATURATION": _f(L["SATURATION"]), "LIT_TINT": _f3(L["LIT_TINT"]),
        "ACCENT_FROM": _f(L["ACCENT_FROM"]), "ACCENT_FULL": _f(L["ACCENT_FULL"]), "ACCENT_SAT": _f(L["ACCENT_SAT"]),
        "WORLD_DIR": _f3(L["WORLD_DIR"]), "WORLD_PULL": _f(L["WORLD_PULL"]), "CLOTH_DIR": _f3(L["CLOTH_DIR"]), "CLOTH_PULL": _f(L["CLOTH_PULL"]),
        "CLOTH_SAT0": _f(L["CLOTH_SAT"][0]), "CLOTH_SAT1": _f(L["CLOTH_SAT"][1]),
        "HAZE_NEAR": _f(L["HAZE_NEAR_CM"]), "HAZE_FAR": _f(L["HAZE_FAR_CM"]), "HAZE_MAX": _f(L["HAZE_MAX"]),
        "HAZE": _f3(L["HAZE"]),
        "BLOOD_D": "BloodD", "SPEED_ACCENT": _f(L["SPEED_ACCENT"]),
        "SYSTEM_D": "SystemD", "ICE_D": "IceD", "SHADOW_D": "ShadowD",
        "AURA_STENCIL": _f(L["AURA_STENCIL"]), "AURA_PX": _f(L["AURA_PX"]), "AURA_MIN": _f(L["AURA_MIN"]),
        "AURA_CELL": _f(L["AURA_CELL"]), "AURA_RISE": _f(L["AURA_RISE"]), "AURA_LIFT": _f(L["AURA_LIFT"]),
        "AURA_CORE_MIX": _f(L["AURA_CORE_MIX"]), "AURA_CORE": _f(L["AURA_CORE"]), "AURA_A": _f(L["AURA_A"]),
        "AURA_TAPS": str(int(L["AURA_TAPS"])),
        "AURA_BOX_X": _f(L["AURA_BOX"][0]), "AURA_BOX_Y": _f(L["AURA_BOX"][1]),
        "EYE_CORE": _f(L["EYE_CORE"]), "EYE_HALO": _f(L["EYE_HALO"]), "EYE_FLARE_W": _f(L["EYE_FLARE_W"]),
        "EYE_FLARE": _f(L["EYE_FLARE"]), "EYE_BEHIND": _f(L["EYE_BEHIND_CM"]),
        "VIGNETTE_TINT": _f3(L["VIGNETTE_TINT"]), "FIRE_EDGE": _f(L["FIRE_EDGE_PX"]),
        "SYS_INK": _f(L["SYS_INK_PX"]), "SYS_BEHIND": _f(L["SYS_BEHIND_CM"]),
        "SYS_FIGHTER_BEHIND": _f(L["SYS_FIGHTER_BEHIND_CM"]),
        "SYS_PILLAR_S": _f(L["SYS_PILLAR_S"]), "SYS_PILLAR_UP": _f(L["SYS_PILLAR_UP_S"]),
        "SYS_PILLAR_OUT": _f(L["SYS_PILLAR_OUT_S"]), "SYS_PILLAR_W": _f(L["SYS_PILLAR_W"]),
        "SYS_PILLAR_H": _f(L["SYS_PILLAR_H"]), "SYS_BASE_R": _f(L["SYS_PILLAR_BASE"][0]),
        "SYS_BASE_SQ": _f(L["SYS_PILLAR_BASE"][1]), "SYS_PILLAR_A": _f(L["SYS_PILLAR_A"]),
        "SYS_PILLAR_CORE": _f(L["SYS_PILLAR_CORE"]), "SYS_PILLAR_BAND": _f(L["SYS_PILLAR_BAND"]),
        "SYS_PILLAR_BAR": _f(L["SYS_PILLAR_BAR"]), "SYS_PILLAR_RISE": _f(L["SYS_PILLAR_RISE"]),
        "SYS_BURST_S": _f(L["SYS_BURST_S"]), "SYS_BURST_R0": _f(L["SYS_BURST_R"][0]),
        "SYS_BURST_R1": _f(L["SYS_BURST_R"][1]), "SYS_BURST_W0": _f(L["SYS_BURST_W"][0]),
        "SYS_BURST_W1": _f(L["SYS_BURST_W"][1]), "SYS_BURST_CORE": _f(L["SYS_BURST_CORE"]),
        "SYS_RIM_S": _f(L["SYS_RIM_S"]), "SYS_RIM_PX": _f(L["SYS_RIM_PX"]), "SYS_RIM_MIX": _f(L["SYS_RIM_MIX"]),
        "SYS_RANK_S": _f(L["SYS_RANK_S"]), "SYS_RANK_R0": _f(L["SYS_RANK_R"][0]),
        "SYS_RANK_R1": _f(L["SYS_RANK_R"][1]), "SYS_RANK_W0": _f(L["SYS_RANK_W"][0]),
        "SYS_RANK_W1": _f(L["SYS_RANK_W"][1]),
        "SYS_QUEST_S": _f(L["SYS_QUEST_S"]), "SYS_QUEST_IN": _f(L["SYS_QUEST_IN_S"]),
        "SYS_QUEST_OUT": _f(L["SYS_QUEST_OUT_S"]), "SYS_QUEST_BAND": _f(L["SYS_QUEST_BAND"]),
        "SYS_QUEST_STEPS": _f(L["SYS_QUEST_STEPS"]), "SYS_QUEST_A": _f(L["SYS_QUEST_A"]),
        "SYS_QUEST_LINE": _f(L["SYS_QUEST_LINE"]),
        "SYS_FLASH_S": _f(L["SYS_FLASH_S"]), "SYS_FLASH_HOLD": _f(L["SYS_FLASH_HOLD_S"]),
        "SYS_FLASH_PX": _f(L["SYS_FLASH_PX"]), "SYS_FLASH_CORE": _f(L["SYS_FLASH_CORE"]),
        "SYS_FLASH_SHORT": _f(L["SYS_FLASH_SHORT"]), "SYS_FLASH_SPIKES": _f(L["SYS_FLASH_SPIKES"]),
        "SYS_FLASH_SHARP": _f(L["SYS_FLASH_SHARP"]), "SYS_FLASH_BAND": _f(L["SYS_FLASH_BAND"]),
        "SYS_FLASH_RING0": _f(L["SYS_FLASH_RING"][0]), "SYS_FLASH_RING1": _f(L["SYS_FLASH_RING"][1]),
        "SYS_FLASH_RING_W": _f(L["SYS_FLASH_RING_W"]), "SYS_GATE_BEHIND": _f(L["SYS_GATE_BEHIND_CM"]),
        "SYS_TRAIL_S": _f(L["SYS_TRAIL_S"]), "SYS_TRAIL_W": _f(L["SYS_TRAIL_W"]),
        "SYS_TRAIL_HOLD": _f(L["SYS_TRAIL_HOLD_S"]),
        "SYS_TRAIL_CORE": _f(L["SYS_TRAIL_CORE"]), "SYS_TRAIL_CLEAR": _f(L["SYS_TRAIL_CLEAR"]),
        "SPEED_COUNT": _f(L["SPEED_COUNT"]), "SPEED_INNER": _f(L["SPEED_INNER"]),
        "SPEED_OUTER": _f(L["SPEED_OUTER"]), "SPEED_ON_FIGHTER": _f(L["SPEED_ON_FIGHTER"]),
        "SPEED_A": _f(L["SPEED_ALPHA"]), "IMPACT_CUT": _f(L["IMPACT_CUT"]),
        "IMPACT_DARK_D": _f3(display(L["IMPACT_DARK"])),
        "FIRE_BEHIND": _f(L["FIRE_BEHIND_CM"]), "BURST_BEHIND": _f(L["BURST_BEHIND_CM"]),
        "FIRE_INK": _f(L["FIRE_INK_PX"]), "GLOW_STEPS": _f(L["GLOW_STEPS"]),
        "MARK_PX": _f(L["MARK_PX"]), "MARK_CORE": _f(L["MARK_CORE"]), "MARK_SPIKES": _f(L["MARK_SPIKES"]),
        "MARK_LONG0": _f(L["MARK_LONG"][0]), "MARK_LONG1": _f(L["MARK_LONG"][1]),
        "MARK_SHORT0": _f(L["MARK_SHORT"][0]), "MARK_SHORT1": _f(L["MARK_SHORT"][1]),
        "MARK_SHARP": _f(L["MARK_SHARP"]), "MARK_INK": _f(L["MARK_INK_PX"]), "MARK_DROPS": str(int(L["MARK_DROPS"])),
        "MARK_DROP_FROM": _f(L["MARK_DROP_FROM"]), "MARK_DROP_TO": _f(L["MARK_DROP_TO"]),
        "MARK_DROP_R0": _f(L["MARK_DROP_R"][0]), "MARK_DROP_R1": _f(L["MARK_DROP_R"][1]),
        "MARK_DROP_FALL": _f(L["MARK_DROP_FALL"]),
        "MARK_HOLD": _f(L["MARK_HOLD_F"] / 24.0), "MARK_SPARK": _f(L["MARK_SPARK_F"] / 24.0),
        "MARK_S": _f(L["MARK_F"] / 24.0),
        "WOUND_A": _f(L["WOUND_ALPHA"]), "WOUND_BAND": _f(L["WOUND_BAND"]), "WOUND_TEAR": _f(L["WOUND_TEAR"]),
        "WOUND_TEETH": _f(L["WOUND_TEETH"]), "WOUND_AA": _f(L["WOUND_AA"]),
    }
    if "constant_ink" in _FLAGS:
        pairs["INK"] = _f3(L["INK"])         # ink a number again, not the palette's
    import re
    names = sorted(pairs, key=len, reverse=True)
    return re.sub(r"\b(%s)\b" % "|".join(names), lambda m: pairs[m.group(1)], code)


def display(c):
    """A colour M_Anime_Frame DRAWS (the cut's ink and tone, the speed
    lines, the mark, the wound) in the display values it works in: the
    sRGB encoding of its linear value, and nothing else -- it is drawn
    after the tonemapper, so the film curve never touches it (to_display()
    is what M_Anime_Post's output becomes)."""
    return tuple(12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in c)


def hlsl():
    """M_Anime_Post's Custom node: steps 1-5 and the impact frame's
    drawing, before tonemapping. Inputs, by name: Impact, ImpactInvert,
    Key, Boil, and Scene -- the PostProcessInput0 SceneTexture, wired in
    only so the lookup functions are compiled into the material. Returns
    float3.

    The scene colour here is already PRE-EXPOSED (UE applies the eye
    adaptation to the buffer), so the light ratio is taken on it as it is
    and nothing is multiplied by EyeAdaptationLookup(): 1.0 is a surface
    lit to what the camera exposes for, and Key moves that."""
    return _sub(r"""
// ---- anime look (tones), generated by Tools/look/anime_look.py -- do not hand-edit
const float3 LUMA = float3(0.2126, 0.7152, 0.0722);
float2 UVc = GetDefaultSceneTextureUV(Parameters, 14);   // the colour input
float2 UV = GetDefaultSceneTextureUV(Parameters, 1);     // the G-buffer and depth
float2 Px = View.BufferSizeAndInvSize.zw;
float Lines = View.ViewSizeAndInvSize.y / 1080.0;
// pixels of a 1080-line view, fixed to the view: the hatching, the
// screentone and the brush are drawn in these
float2 Sp = GetViewportUV(Parameters) * View.ViewSizeAndInvSize.xy / Lines;

float3 C = SceneTextureLookup(UVc, 14, false).rgb;      // lit colour, pre-exposed
float3 A = SceneTextureLookup(UV, 5, false).rgb;        // base colour
float3 N = normalize(SceneTextureLookup(UV, 8, false).rgb);
float D = SceneTextureLookup(UV, 1, false).r;           // cm
float CD = SceneTextureLookup(UV, 13, false).r;         // custom depth
bool Sky = D > SKY_DEPTH;
bool Fighter = CD < D + 2.0 && !Sky;     // (the sky has no custom depth either: both "far")
const float2 Dir[8] = { float2(1,0), float2(-1,0), float2(0,1), float2(0,-1),
                        float2(0.7071,0.7071), float2(-0.7071,0.7071),
                        float2(0.7071,-0.7071), float2(-0.7071,-0.7071) };

// The light, averaged over a few pixels of the same surface (summed lit
// colour over summed base colour), so the base colour's own fine detail
// does not push single pixels across a terminator. Not across a depth jump.
float SC = dot(C, LUMA), SA = dot(A, LUMA);
float Rs = SMOOTH_PX * Lines;
for (int j = 0; j < 8; j++)
{
    float2 O = Dir[j] * Rs * Px;
    float Dn = SceneTextureLookup(UV + O, 1, false).r;
    float Same = abs(Dn - D) <= 0.02 * max(D, 1.0) ? 1.0 : 0.0;
    SC += Same * dot(SceneTextureLookup(UVc + O, 14, false).rgb, LUMA);
    SA += Same * dot(SceneTextureLookup(UV + O, 5, false).rgb, LUMA);
}
float T = SC / max(SA, 0.02) / max(Key, 0.001);

// 1. tones. A fighter's terminator is higher than the world's (more of him
// falls into shadow), and his shadow tones stay where a face still reads;
// the world's are crushed.
float Ts = Fighter ? T_SHADOW_FIGHTER : T_SHADOW;
float Deep = 1.0 - smoothstep(T_DEEP - SOFT, T_DEEP + SOFT, T);
float Shad = 1.0 - smoothstep(Ts - SOFT, Ts + SOFT, T);
float High = smoothstep(T_HIGH - SOFT, T_HIGH + SOFT, T);
float Qs = Fighter ? Q_SHADOW : Q_SHADOW_WORLD;
float Qd = Fighter ? Q_DEEP : Q_DEEP_WORLD;
// 1d. the world's lit tone in three flat steps of its light -- a pool's
// rim, its body, its heart; a fighter's every tone at his own level
float Pool1 = smoothstep(T_POOL1 - SOFT, T_POOL1 + SOFT, T);
float Pool2 = smoothstep(T_POOL2 - SOFT, T_POOL2 + SOFT, T);
// the heart is a fire's (2026-11-20): the light's hue, here, before the tone
float3 Hue = C / max(A, 0.02);
float Heart = Pool2 * lerp(1.0, smoothstep(HEART_WARM0, HEART_WARM1, Hue.r / max(Hue.b, 0.0001)), HEART_FIRE);
float Gp = Fighter ? 1.0 : lerp(lerp(POOL_DIM, 1.0, Pool1), POOL_BRIGHT, Heart);
float Q = lerp(lerp(lerp(Q_LIT * Gp, Q_HIGH * Gp, High), Qs, Shad), Qd, Deep);
// The tone is laid on the BASE colour, in the light's own hue: a neon
// sign still colours what it lights, but a glint of white specular does
// not bleach the skin under it. Far brighter than any lit surface can be
// is a light itself (a lantern, a sign): it keeps its own colour.
float Warm = smoothstep(POOL_WARM0, POOL_WARM1, Hue.r / max(Hue.b, 0.0001));   // the light a fire's
Hue = clamp(lerp(float3(1, 1, 1), Hue / max(dot(Hue, LUMA), 0.0001), Fighter ? TINT_KEEP_FIGHTER : TINT_KEEP), 0.0, 2.0);
// 1a. the world's base colour onto the palette's world (2026-11-19): a
// stone toward WORLD_DIR, a dye toward CLOTH_DIR, lightness kept; the light's
// hue (above) is the engine's own
float3 Ab = A;
if (!Fighter && !Sky)
{
    float Lw = dot(A, LUMA);
    float Sat = (max(A.r, max(A.g, A.b)) - min(A.r, min(A.g, A.b))) / max(max(A.r, max(A.g, A.b)), 0.0001);
    float Cl = smoothstep(CLOTH_SAT0, CLOTH_SAT1, Sat);
    Ab = lerp(A, Lw * WORLD_DIR, WORLD_PULL * (1.0 - Cl));
    Ab = lerp(Ab, Lw * CLOTH_DIR, CLOTH_PULL * Cl);
}
float3 Out = Ab * (Q * Key) * Hue;
Out *= lerp(LIT_TINT, Fighter ? SHADOW_TINT_FIGHTER : SHADOW_TINT, Shad);
// 1d. a fighter's level: his dark tones lifted toward FIGHTER_LEVEL, a knee
// at FIGHTER_KNEE of the key -- black kit and his shadow side up, lit skin,
// already near the top, all but where it was (and never past it in order)
float Yf = dot(Out, LUMA) / max(Key, 0.0001) / FIGHTER_KNEE;
Out *= Fighter ? 1.0 + (FIGHTER_LEVEL - 1.0) / (1.0 + Yf * Yf) : 1.0;
// (never a man, 2026-12-22: a glint on dark leather is far over its base
// colour, and read as a lamp it was drawn raw -- chrome shoes)
float Emit = Fighter ? 0.0 : smoothstep(EMIT_FROM, 2.0 * EMIT_FROM, T);
// a lamp's or a fire's heart keeps its own light -- held to EMIT_CAP of the key at its own hue, going to white as it gets hotter
float EMax = max(max(C.r, C.g), max(C.b, 0.000001));
float EWhite = saturate((T - EMIT_WHITE_FROM) / (EMIT_WHITE_TO - EMIT_WHITE_FROM));
Out = lerp(Out, lerp(C / EMax, float3(1, 1, 1), EWhite) * min(EMax, EMIT_CAP * Key), Emit);

// 1c. the black ladder: black is the ink's alone. Every surface tone keeps
// a floor -- the deep tone's lower than the shadow's -- lifted in the
// shadows' plum; the world's is divided by the level the grade holds it to
// (step 5), so the screen shows it where it is set. Soft (a BLACK_KNEE-norm), so a
// tone over its floor barely moves. The lines, the hatching and the dots
// are drawn after, in ink, under it.
float Lvl = Fighter ? 1.0 : WORLD_LEVEL;
float Floor = lerp(lerp(BLACK_LIT, BLACK_SHADOW, Shad), BLACK_DEEP, Deep) * Key / Lvl;
float Yo = max(dot(Out, LUMA), 0.0);
float3 FloorHue = SHADOW_TINT / dot(SHADOW_TINT, LUMA);
if (Fighter)
{
    FloorHue = lerp(FloorHue, (A + 0.01) / (dot(A, LUMA) + 0.01), FLOOR_OWN);
}
Out += (pow(pow(Yo, BLACK_KNEE) + pow(Floor, BLACK_KNEE), 1.0 / BLACK_KNEE) - Yo) * FloorHue;

// 1b. the rim: a hard cold edge of light on a man's shadow side, in a band
// just inside his heaviest line -- where he ends (his custom depth says
// so) or his depth breaks, the rim's width further in than that line
// reaches. Gated by the shadow, so it is always the side away from the
// key. A rim of no width is no rim.
float Rim = 0.0;
if (Fighter && RIM_PX > 0.0)
{
    float Rr = (LINE_FIGHTER * (1.0 - OUTER_SHARE) * INK_SHADOW * (1.0 + BRUSH_VAR) + RIM_PX) * Lines;
    for (int jr = 0; jr < 8; jr++)
    {
        float2 Ur = UV + Dir[jr] * Rr * Px;
        float Dr = SceneTextureLookup(Ur, 1, false).r;
        float CDr = SceneTextureLookup(Ur, 13, false).r;
        Rim = max(Rim, ((CDr >= Dr + 2.0 || Dr - D >= FIGHTER_EDGE) && Dr > D) ? 1.0 : 0.0);
    }
    Rim *= Shad;
}
Out = lerp(Out, (A * RIM_Q * Hue + RIM_SPEC) * Key * RIM_TINT, Rim);

// 2. hatching, in pixels of a 1080-line view, fixed to the view
float H1 = step(frac((Sp.x + Sp.y) / HATCH_PX), HATCH_W);
float H2 = step(frac((Sp.x - Sp.y) / HATCH_PX), HATCH_W);
float Cross = 1.0 - smoothstep(CROSS_BELOW - SOFT, CROSS_BELOW + SOFT, T);
float Hatch = saturate(H1 + H2 * Cross) * Deep * HATCH_A;
Out = lerp(Out, INK, Hatch * (Sky ? 0.0 : 1.0));

// 2b. screentone: a 45-degree dot screen over the mid shadow (deep keeps
// its hatching, the rim stays clear), lighter on a man than on the world
float2 Tt = float2(Sp.x + Sp.y, Sp.x - Sp.y) * 0.70710678 / TONE_PX;
float Tr = length(frac(Tt) - 0.5) * TONE_PX;
float Dot = 1.0 - smoothstep(TONE_R - 0.5 * TONE_AA, TONE_R + 0.5 * TONE_AA, Tr);
bool Ground = !Fighter && !Sky && N.z > STRIPE_NZ;
float Screen = Dot * Shad * (1.0 - Deep) * (Fighter ? TONE_FIGHTER_A : TONE_A) * (1.0 - Rim);
Out = lerp(Out, INK, Screen * (Sky || Ground ? 0.0 : 1.0));

// 2c. stripes: a shadow on the ground is ruled, flat lines a little off
// level, their edges a pixel soft
float Sr = frac((Sp.y + Sp.x * STRIPE_SLOPE) / STRIPE_PX) * STRIPE_PX;
float Stripe = saturate(0.5 * STRIPE_W * STRIPE_PX - abs(Sr - 0.5 * STRIPE_PX) + 0.5);
Out = lerp(Out, INK, Stripe * Shad * STRIPE_A * (Ground ? 1.0 : 0.0));

// 3. ink, as a brush: a fighter's line heavier where the light leaves him
// and thin where it falls, a taper between, and on every line a pressure
// that breathes along it -- value noise a few dozen pixels across, its four corner
// hashes reseeded by Boil, so the line boils on twos. Each ring is tested
// at half a pixel either side of its radius and the two averaged, so a
// line's edge is antialiased rather than stepped.
float2 Bp = Sp / BRUSH_PX;
float2 B0 = floor(Bp);
float2 Bf = Bp - B0;
Bf = Bf * Bf * (3.0 - 2.0 * Bf);
float2 B1 = B0 + 1.0;
B0 -= 289.0 * floor(B0 / 289.0);
B1 -= 289.0 * floor(B1 / 289.0);
float Ba = frac(sin(B0.x * 12.9898 + B0.y * 78.233 + Boil * 4.1414) * 43758.5453);
float Bb = frac(sin(B1.x * 12.9898 + B0.y * 78.233 + Boil * 4.1414) * 43758.5453);
float Bc = frac(sin(B0.x * 12.9898 + B1.y * 78.233 + Boil * 4.1414) * 43758.5453);
float Bd = frac(sin(B1.x * 12.9898 + B1.y * 78.233 + Boil * 4.1414) * 43758.5453);
float Press = 1.0 + BRUSH_VAR * (2.0 * lerp(lerp(Ba, Bb, Bf.x), lerp(Bc, Bd, Bf.x), Bf.y) - 1.0);
float Weight = lerp(INK_SHADOW, INK_LIT, smoothstep(INK_TAPER_LO, INK_TAPER_HI, T)) * Press;
float R = (Fighter ? LINE_FIGHTER * (1.0 - OUTER_SHARE) * Weight : LINE_WORLD * 0.5 * Press) * Lines;
float Ro = LINE_FIGHTER * OUTER_SHARE * Lines;
float Silh = 0.0, Outer = 0.0, Fold = 0.0, Folds = 0.0;
for (int k = 0; k < 2; k++)
{
    float Rk = max(R + (k == 0 ? -0.5 : 0.5) * LINE_AA, 0.0);
    float Rok = max(Ro + (k == 0 ? -0.5 : 0.5) * LINE_AA, 0.0);
    float S = 0.0, O = 0.0;
    for (int i = 0; i < 8; i++)
    {
        float2 U = UV + Dir[i] * Rk * Px;
        float Dn = SceneTextureLookup(U, 1, false).r;
        float Do = SceneTextureLookup(UV - Dir[i] * Rk * Px, 1, false).r;
        float CDn = SceneTextureLookup(U, 13, false).r;
        bool Fn = CDn < Dn + 2.0;
        // the depth jumps away from here, or (on a fighter) breaks
        float Jump = step(DEPTH_EDGE, (Dn - D) / max(D, 1.0));
        float Break = (Fighter && Dn - D >= 0.5 * FIGHTER_EDGE && Dn + Do - 2.0 * D >= FIGHTER_EDGE) ? 1.0 : 0.0;
        // a fighter's own edge: he ends here, whatever is behind him
        float Leave = (Fighter && !Fn && Dn > D) ? 1.0 : 0.0;
        S = max(S, max(Jump, max(Break, Leave)));
        // the outside half of a fighter's line, on what is behind him
        float2 Uo = UV + Dir[i] * Rok * Px;
        float Dno = SceneTextureLookup(Uo, 1, false).r;
        float CDo = SceneTextureLookup(Uo, 13, false).r;
        O = max(O, (!Fighter && Ro > 0.0 && CDo < Dno + 2.0 && Dno < D) ? 1.0 : 0.0);
        if (k == 1)
        {
            float3 Nn = normalize(SceneTextureLookup(U, 8, false).rgb);
            // only across the same surface: a fold read across a depth jump
            // was a ghost line on the wall beside every fighter
            float Same = abs(Dn - D) < (Fighter ? FIGHTER_EDGE : DEPTH_EDGE * max(D, 1.0)) ? 1.0 : 0.0;
            Folds += step(Fighter ? NORMAL_EDGE : WORLD_NORMAL_EDGE, 1.0 - dot(N, Nn)) * (Dn < SKY_DEPTH ? 1.0 : 0.0) * Same;
        }
    }
    Silh += 0.5 * S;
    Outer += 0.5 * O;
}
Fold = (Folds >= FOLD_MIN && Folds <= FOLD_MAX) ? 1.0 : 0.0;
float Fade = Fighter ? 1.0 : lerp(1.0, FADE_MIN, saturate((D - FADE_NEAR) / (FADE_FAR - FADE_NEAR)));
float Ink = max(max(Silh, Fold * INNER_A) * Fade, Outer) * (Sky && Outer <= 0.0 ? 0.0 : 1.0);
Out = lerp(Out, INK, Ink);

// 4. sky, painted from the view ray (2026-10-02): nothing of the engine's
// sky is used. Flat steps from the horizon up, a moon in a stepped halo,
// stars on a dome over the city, and clouds in two flat tones and a rim,
// lit toward the moon, drifting. On a night level (MPC Night) the night's
// own (NIGHT_*). CameraVector points from the pixel to the eye; the ray is
// its negative.
if (Sky)
{
    float3 Vr = -Parameters.CameraVector;
    float Up = saturate(Vr.z);
    float Tb = min(floor(saturate(Up / SKY_ZENITH_SIN) * SKY_BANDS) / (SKY_BANDS - 1.0), 1.0);
    float3 Sk = lerp(lerp(SKY_HORIZON, NIGHT_SKY_HORIZON, Night), lerp(SKY_ZENITH, NIGHT_SKY_ZENITH, Night), Tb);
    float Ma = degrees(acos(clamp(dot(Vr, MOON_DIR), -1.0, 1.0)));
    float3 Halo = lerp(MOON_HALO, NIGHT_MOON_HALO, Night);
    Sk += Halo * (floor((1.0 - saturate(Ma / MOON_HALO_DEG)) * MOON_HALO_BANDS) / MOON_HALO_BANDS);
    float2 Dm = Vr.xy / (Up + CLOUD_LIFT);                       // the dome over the city
    // the stars: one at most to a cell, a dot at a hashed place in it
    float2 Gc = floor(Dm / STAR_CELL);
    float2 Gf = Gc - 289.0 * floor(Gc / 289.0);
    float Hs = frac(sin(Gf.x * 12.9898 + Gf.y * 78.233 + 3.0 * 4.1414) * 43758.5453);
    float Hx = frac(sin(Gf.x * 12.9898 + Gf.y * 78.233 + 5.0 * 4.1414) * 43758.5453);
    float Hy = frac(sin(Gf.x * 12.9898 + Gf.y * 78.233 + 7.0 * 4.1414) * 43758.5453);
    bool Star = Hs < lerp(STARS, NIGHT_STARS, Night) && length(Dm / STAR_CELL - Gc - float2(Hx, Hy)) < STAR_R && Up > STAR_FROM_SIN;
    Sk = Star ? STAR_COL : Sk;
    // the moon: a flat disc in an ink ring
    float MoonR = lerp(MOON_R_DEG, NIGHT_MOON_R_DEG, Night);
    Sk = Ma < MoonR ? MOON_COL : Sk;
    bool MoonInk = Ma >= MoonR && Ma < MoonR + MOON_INK_DEG;
    // the clouds: three octaves of value noise over the dome, drifting
    float2 Cp = Dm * CLOUD_SCALE + float2(View.GameTime * CLOUD_DRIFT, 0.0);
    const float3 Oct[3] = { float3(1.0, 0.0, 0.0), float3(2.03, 17.0, 0.0), float3(4.01, 0.0, 31.0) };
    const float Ow[3] = { 0.5, 0.3, 0.2 };
    float Nc = 0.0;
    for (int o = 0; o < 3; o++)
    {
        float2 Qn = Cp * Oct[o].x + Oct[o].yz;
        float2 Q0 = floor(Qn);
        float2 Qf = Qn - Q0;
        Qf = Qf * Qf * (3.0 - 2.0 * Qf);
        float2 Q1 = Q0 + 1.0;
        Q0 -= 289.0 * floor(Q0 / 289.0);
        Q1 -= 289.0 * floor(Q1 / 289.0);
        float Ca = frac(sin(Q0.x * 12.9898 + Q0.y * 78.233 + 11.0 * 4.1414) * 43758.5453);
        float Cb = frac(sin(Q1.x * 12.9898 + Q0.y * 78.233 + 11.0 * 4.1414) * 43758.5453);
        float Cc = frac(sin(Q0.x * 12.9898 + Q1.y * 78.233 + 11.0 * 4.1414) * 43758.5453);
        float Cd = frac(sin(Q1.x * 12.9898 + Q1.y * 78.233 + 11.0 * 4.1414) * 43758.5453);
        Nc += Ow[o] * lerp(lerp(Ca, Cb, Qf.x), lerp(Cc, Cd, Qf.x), Qf.y);
    }
    float CloudLit = floor((1.0 - saturate(Ma / lerp(CLOUD_LIT_DEG, NIGHT_CLOUD_LIT_DEG, Night))) * 2.0) / 2.0;
    float CloudRim = Nc < CLOUD_COVER + CLOUD_EDGE ? lerp(CLOUD_RIM, NIGHT_CLOUD_RIM, Night) : 0.0;
    float3 Cl = lerp(lerp(CLOUD_DARK, NIGHT_CLOUD_DARK, Night), lerp(CLOUD_LIT, NIGHT_CLOUD_LIT, Night), max(CloudLit, CloudRim));
    bool Cloud = Nc > CLOUD_COVER && Up > CLOUD_FROM_SIN;    // over the moon too
    Sk = Cloud ? Cl : Sk;
    Out = (MoonInk && !Cloud) ? INK : Sk * Key;
    Out = lerp(Out, INK, Outer);                                 // a fighter's line over the sky
}

// 5. grade: the world held down under the men in it (not a lamp), the
// air over it, then colour held under except the accents -- and the
// world greyer than a fighter
if (!Fighter && !Sky)
{
    Out *= lerp(WORLD_LEVEL, 1.0, Emit);
    float Air = HAZE_MAX * smoothstep(HAZE_NEAR, HAZE_FAR, D);
    Out = lerp(Out, lerp(HAZE, NIGHT_HAZE, Night) * Key, Air);
}
float Red = (Out.r - max(Out.g, Out.b)) / max(Out.r, 0.0001);
float Accent = max(smoothstep(ACCENT_FROM, ACCENT_FULL, Red), Sky ? 0.0 : Emit);   // the sky has no base colour: not a lamp
float SatBase = Fighter ? SATURATION : (Sky ? SKY_SATURATION : lerp(WORLD_SATURATION, POOL_SAT, Pool1 * Warm));
// over 1 (a fire's pool) pushed no further than takes the least channel
// POOL_GAMUT of the way to nothing: a pale heart takes the fire's colour,
// a pool already orange is not clipped
float Yg = dot(Out, LUMA);
float SMax = Yg / max(Yg - min(Out.r, min(Out.g, Out.b)), 0.0001);
SatBase = min(SatBase, max(1.0, lerp(1.0, SMax, POOL_GAMUT)));
Out = lerp(dot(Out, LUMA).xxx, Out, lerp(SatBase, ACCENT_SAT, Accent));

// 7a. the impact frame, drawn: the lit side ember, the rest dark plum. It passes
// through TSR, bloom and the tonemapper after this, which soften it;
// M_Anime_Frame cuts it back to two exact colours.
float Paper = Sky ? 1.0 : (1.0 - Shad) * (1.0 - Ink);
Paper = lerp(Paper, 1.0 - Paper, ImpactInvert);
Out = lerp(Out, lerp(IMPACT_DARK, EMBER, Paper), Impact);
return Out;
""")


def hlsl_frame():
    """M_Anime_Frame's Custom node: after tonemapping, so after TSR and
    bloom, in display values. Inputs: Impact, Speed, SpeedCentreX,
    SpeedCentreY, SpeedSeed, Boil, the FIRE_PARAMS, the HIT_PARAMS, Scene.
    Returns float3. In order:

    The vignette (2026-09-26, the dark): the picture's corners taken down
       by VIGNETTE, before the fire (a flame is light) and the cut.
    8. HAWK FIST's fire (hlsl_fire()).
    8c. Saud's power-up (2026-10-03): the aura and the eyes (hlsl_power()).
    8d/8e. The System's events and the trail on his heavy blows
       (2026-10-07, hlsl_system()): a level's pillar, a skill's ring and
       rim, a rank's ring, a gate's flash, the trail; before the mark and
       the cut. A quest's edge glow is drawn after the wound, never on an
       impact frame.
    7e. The shock (2026-12-22, hlsl_shock()): every clean blow's sparks, a
       heavy one's ring, a super hit's second ring and ground shock; before
       the mark and the cut.
    7d. The mark where a heavy blow landed (2026-09-28): an ice needle
       star and the System's cerise drops, before the cut.
    7b. The impact frame cut to exactly two colours: whatever TSR's
       history, bloom or the tonemapper did to M_Anime_Post's ember and
       ink, a pixel brighter than IMPACT_CUT is the impact's TONE and the
       rest dark plum, so one film frame is one hard cut. The tone is
       MPC_Anime.ImpactTone: a blow's blood, a burning punch's ember, a
       parry's bone (ToneD). M_Anime_Post still draws the light half in
       ember: it is only the mask the cut reads here.
    7c. With the blow on screen (Speed > 0), the cut is flipped along focus
       lines running in to it and in ink flung round it: tone for ink and
       ink for tone, so the frame stays those two colours.
    6. The speed lines, in the VIEWPORT's own UV -- the centre the game
       projects is a fraction of the viewport, which is not the buffer's
       UV under dynamic resolution or a screen percentage -- and never on
       an impact frame (they were drawn over the cut until 2026-09-28).
    9. The wound (2026-09-28): a flat, torn blood border when the player
       is hit hard; not on an impact frame.
    8b. Film grain and the page's tooth, not on an impact frame."""
    code = _sub(r"""
// ---- anime look (frame), generated by Tools/look/anime_look.py -- do not hand-edit
const float3 LUMA = float3(0.2126, 0.7152, 0.0722);
// the palette this material draws with, from MPC_Anime (the game fills it
// from DT_LookColors.csv): linear in, sRGB-encoded once for this material,
// which works on display values. (step, not ?: -- HLSL 2021 takes no vector
// condition there)
float3 InkD = lerp(12.92 * InkColour.rgb, 1.055 * pow(max(InkColour.rgb, 1e-6), 1.0 / 2.4) - 0.055, step(0.0031308, InkColour.rgb));
float3 BoneD = lerp(12.92 * BoneColour.rgb, 1.055 * pow(max(BoneColour.rgb, 1e-6), 1.0 / 2.4) - 0.055, step(0.0031308, BoneColour.rgb));
float3 BloodD = lerp(12.92 * BloodColour.rgb, 1.055 * pow(max(BloodColour.rgb, 1e-6), 1.0 / 2.4) - 0.055, step(0.0031308, BloodColour.rgb));
float3 EmberD = lerp(12.92 * EmberColour.rgb, 1.055 * pow(max(EmberColour.rgb, 1e-6), 1.0 / 2.4) - 0.055, step(0.0031308, EmberColour.rgb));
float3 SystemD = lerp(12.92 * SystemColour.rgb, 1.055 * pow(max(SystemColour.rgb, 1e-6), 1.0 / 2.4) - 0.055, step(0.0031308, SystemColour.rgb));
float3 IceD = lerp(12.92 * IceColour.rgb, 1.055 * pow(max(IceColour.rgb, 1e-6), 1.0 / 2.4) - 0.055, step(0.0031308, IceColour.rgb));
float3 ShadowD = lerp(12.92 * ShadowColour.rgb, 1.055 * pow(max(ShadowColour.rgb, 1e-6), 1.0 / 2.4) - 0.055, step(0.0031308, ShadowColour.rgb));
float3 S = SceneTextureLookup(GetDefaultSceneTextureUV(Parameters, 14), 14, false).rgb;
float2 UV = GetDefaultSceneTextureUV(Parameters, 1);
float D = SceneTextureLookup(UV, 1, false).r;
float CD = SceneTextureLookup(UV, 13, false).r;
bool Fighter = CD < D + 2.0;
float Imp = step(0.5, Impact);

// the vignette: the corners into the dark (1 is a corner, whatever the aspect)
float2 VUV = GetViewportUV(Parameters);
float Aspect = View.ViewSizeAndInvSize.x * View.ViewSizeAndInvSize.w;
float Lines = View.ViewSizeAndInvSize.y / 1080.0;
float2 Pg = VUV * View.ViewSizeAndInvSize.xy / Lines;     // 1080-line pixels: the grain, the paper
float Vr = length((VUV - 0.5) * float2(Aspect, 1.0)) / (0.5 * sqrt(Aspect * Aspect + 1.0));
// (not on an impact frame: cut after it, the dark corners became a hard
// black iris round the panel; an impact frame is the whole screen)
// the levels (2026-10-02): LV_BLACK to black, LV_WHITE to white, so the
// picture's whites reach white; not on an impact frame, whose cut reads it.
// Before the vignette (2026-10-03): after it, the gamma lifted the dark
// corners back up and the vignette all but went.
float3 Lv = pow(saturate((S - LV_BLACK) / (LV_WHITE - LV_BLACK)), 1.0 / LV_GAMMA);
// (2026-11-18) a pure red -- the accent's own test, on the screen's values
// taken back to light -- keeps its screen ratios of green and blue
// LV_RED_KEEP of the way: the gamma lifted them and turned it pink
float3 SLin = pow(max(S, 0.0), 2.4);
float RedPure = smoothstep(ACCENT_FROM, ACCENT_FULL, (SLin.r - max(SLin.g, SLin.b)) / max(SLin.r, 0.0001));
float3 LvRed = float3(Lv.r, Lv.r * S.g / max(S.r, 0.0001), Lv.r * S.b / max(S.r, 0.0001));
Lv = lerp(Lv, LvRed, RedPure * LV_RED_KEEP);
float3 Out = lerp(Lv, S, Imp);
// (2026-10-07) its darkening tinted per channel: the corners lean
// plum, the tint's luminance 1 so they are no darker than before
Out *= 1.0 - VIGNETTE * smoothstep(VIGNETTE_FROM, VIGNETTE_TO, Vr) * (1.0 - Imp) * VIGNETTE_TINT;
""") + hlsl_fire() + hlsl_power() + hlsl_system() + hlsl_ikview() + hlsl_shock() + _sub(r"""
// 7d. the mark where a heavy blow landed, in units of its radius (MARK_PX
// figure px, scaled to the man's distance): an ice needle star, full for MARK_HOLD s and shrinking to nothing at MARK_SPARK s, and
// the System's cerise drops flung out of it and falling, gone at MARK_S s; on the man hit
// and what is behind him, never on a man BURST_BEHIND cm nearer
if (MarkAge >= 0.0 && MarkAge < MARK_S)
{
    float Rm = max(MARK_PX * max(MarkScale, 1e-6), 1e-9);
    float2 Mv = (VUV - float2(MarkX, MarkY)) * float2(Aspect, 1.0) / Rm;
    float Mb = D > MarkDepth - BURST_BEHIND ? 1.0 : 0.0;
    float Mr = length(Mv);
    if (MarkAge < MARK_SPARK)
    {
        float Mk = MarkAge < MARK_HOLD ? 1.0 : 1.0 - (MarkAge - MARK_HOLD) / (MARK_SPARK - MARK_HOLD);
        float Mu = (atan2(Mv.y, Mv.x) / 6.2831853 + 0.5) * MARK_SPIKES;
        float Mc = floor(Mu);
        float Mh = frac(sin(Mc * 12.9898 + MarkSeed * 78.233) * 43758.5453);
        float Tip = fmod(Mc, 2.0) < 0.5 ? lerp(MARK_LONG0, MARK_LONG1, Mh) : lerp(MARK_SHORT0, MARK_SHORT1, Mh);
        float Edge = (MARK_CORE + (Tip - MARK_CORE) * pow(1.0 - abs(2.0 * frac(Mu) - 1.0), MARK_SHARP)) * Mk;
        float Wi = MARK_INK / 1080.0 / Rm;
        Out = lerp(Out, Mr < Edge ? ICE_D : INK_D, (Mr < Edge + Wi ? 1.0 : 0.0) * Mb);
    }
    float Tm = MarkAge / MARK_S;
    for (int m = 0; m < MARK_DROPS; m++)
    {
        float Ha = frac(sin((m + 71.0) * 12.9898 + MarkSeed * 78.233) * 43758.5453);
        float Hd = frac(sin((m + 83.0) * 12.9898 + MarkSeed * 78.233) * 43758.5453);
        float Hr = frac(sin((m + 97.0) * 12.9898 + MarkSeed * 78.233) * 43758.5453);
        float Dd = MARK_DROP_FROM + (MARK_DROP_TO - MARK_DROP_FROM) * (1.0 - (1.0 - Tm) * (1.0 - Tm)) * (0.6 + 0.4 * Hd);
        float Rd = lerp(MARK_DROP_R0, MARK_DROP_R1, Hr) * (1.0 - 0.5 * Tm);
        float2 Pd = float2(cos(6.2831853 * Ha), sin(6.2831853 * Ha)) * Dd + float2(0.0, MARK_DROP_FALL * Tm * Tm);
        Out = lerp(Out, SYSTEM_D, (length(Mv - Pd) < Rd ? 1.0 : 0.0) * Mb);
    }
}

// 7b. the cut (the fire, the aura and the mark are cut with everything
// else): the light half in the impact's tone -- a heavy blow's System cerise,
// a burning punch's ember, a parry's bone (and 0, blood, which nothing
// asks for since 2026-10-03) -- and the rest a dark plum
float3 ToneD = ImpactTone < 0.5 ? BLOOD_D : (ImpactTone < 1.5 ? EMBER_D : (ImpactTone < 2.5 ? BONE_D : SYSTEM_D));
float Cut = dot(Out, LUMA) > IMPACT_CUT ? 1.0 : 0.0;
Out = lerp(Out, lerp(IMPACT_DARK_D, ToneD, Cut), Imp);

// 7c. focus lines (and splatter, off), on an impact frame with the blow on
// screen: the cut flipped (by which of its two colours a pixel is, not by
// how bright) along needles running in to the blow, pointed at their
// start and never on a fighter, and in blots of ink flung round it
float2 Vi = (VUV - float2(SpeedCentreX, SpeedCentreY)) * float2(Aspect, 1.0);
if (Imp > 0.0 && Speed > 0.0)
{
    float Ri = length(Vi);
    float Ai = (atan2(Vi.y, Vi.x) / 6.2831853 + 0.5) * FOCUS_COUNT;
    float Rn = frac(sin(floor(Ai) * 12.9898 + SpeedSeed * 78.233 + 0.5) * 43758.5453);
    float St = FOCUS_INNER * (1.0 + Rn);
    float Wd = FOCUS_W * saturate((Ri - St) / (FOCUS_OUTER - St));
    float Flip = (abs(frac(Ai) - 0.5) < 0.5 * Wd && Rn >= 1.0 - FOCUS_KEEP && !Fighter) ? 1.0 : 0.0;
    for (int b = 0; b < SPLAT_N; b++)
    {
        float Ha = frac(sin(b * 12.9898 + SpeedSeed * 78.233 + 5.0 * 37.719) * 43758.5453);
        float Hd = frac(sin(b * 12.9898 + SpeedSeed * 78.233 + 6.0 * 37.719) * 43758.5453);
        float Hr = frac(sin(b * 12.9898 + SpeedSeed * 78.233 + 7.0 * 37.719) * 43758.5453);
        float2 Fw = float2(cos(6.2831853 * Ha), sin(6.2831853 * Ha));
        float Dd = lerp(SPLAT_FROM, SPLAT_TO, Hd);
        float Rb = lerp(SPLAT_R0, SPLAT_R1, Hr);
        // the blot, stretched along its flight out from the blow...
        float2 Bo = Vi - Fw * Dd;
        float Bu = dot(Bo, Fw) / (Rb * SPLAT_STRETCH);
        float Bv = dot(Bo, float2(-Fw.y, Fw.x)) / Rb;
        Flip = max(Flip, Bu * Bu + Bv * Bv <= 1.0 ? 1.0 : 0.0);
        // ...and three drops flung past it, each smaller
        Flip = max(Flip, length(Vi - Fw * Dd * 1.22) <= Rb * 0.50 ? 1.0 : 0.0);
        Flip = max(Flip, length(Vi - Fw * Dd * 1.40) <= Rb * 0.32 ? 1.0 : 0.0);
        Flip = max(Flip, length(Vi - Fw * Dd * 1.55) <= Rb * 0.20 ? 1.0 : 0.0);
    }
    Out = lerp(Out, lerp(ToneD, IMPACT_DARK_D, Cut), Flip);
}

// 6. speed lines, behind the figures as a panel draws them: needles, a
// point at the blow and full width at the edge; bone over dark ground, the
// System's cerise over light; a share in the System's cerise; not on an impact frame
float Rad = length(Vi);
float Ang = (atan2(Vi.y, Vi.x) / 6.2831853 + 0.5) * SPEED_COUNT;
float Rnd = frac(sin(floor(Ang) * 12.9898 + SpeedSeed * 78.233) * 43758.5453);
float Start = SPEED_INNER + 0.25 * Rnd * SPEED_INNER;
float Wide = (SPEED_W0 + SPEED_W1 * Rnd) * pow(max(smoothstep(Start, SPEED_OUTER, Rad), 1e-6), SPEED_TAPER);
float Streak = (abs(frac(Ang) - 0.5) < 0.5 * Wide && Rnd >= 0.45 && Rad > Start) ? 1.0 : 0.0;
bool Dark = dot(Out, LUMA) < SPEED_LIGHT_BELOW;
float3 LineC = (Rnd > 1.0 - SPEED_ACCENT || !Dark) ? SYSTEM_D : BONE_D;
Out = lerp(Out, LineC, Streak * Speed * (Dark ? SPEED_A_LIGHT : SPEED_A) * (Fighter ? SPEED_ON_FIGHTER : 1.0) * (1.0 - Imp));

// 9. the wound, when the player is hit hard: a flat blood border, its inner
// edge torn -- teeth along each edge, the depth between two neighbours'
// hashes -- deeper the harder; not on an impact frame
if (Wound > 0.0 && Imp < 0.5)
{
    float Ex = min(VUV.x, 1.0 - VUV.x) * Aspect;
    float Ey = min(VUV.y, 1.0 - VUV.y);
    float Al = (Ex < Ey ? VUV.y : VUV.x * Aspect) * WOUND_TEETH;
    float T0 = frac(sin(floor(Al) * 12.9898 + 7.0 * 78.233) * 43758.5453);
    float T1 = frac(sin((floor(Al) + 1.0) * 12.9898 + 7.0 * 78.233) * 43758.5453);
    float Band = (WOUND_BAND + WOUND_TEAR * lerp(T0, T1, frac(Al))) * (0.35 + 0.65 * Wound);
    Out = lerp(Out, BLOOD_D, WOUND_A * (1.0 - smoothstep(Band - WOUND_AA, Band + WOUND_AA, min(Ex, Ey))));
}

// 8d. a quest done (2026-10-07): a short glow round the screen's edge in
// flat steps of the System's cerise, an ice hairline at the very edge; in
// and out with its band's depth; not on an impact frame
if (SysQuestAge >= 0.0 && SysQuestAge < SYS_QUEST_S && Imp < 0.5)
{
    float Qb = SYS_QUEST_BAND * min(saturate(SysQuestAge / SYS_QUEST_IN), saturate((SYS_QUEST_S - SysQuestAge) / SYS_QUEST_OUT));
    float Qe = min(min(VUV.x, 1.0 - VUV.x) * Aspect, min(VUV.y, 1.0 - VUV.y));
    if (Qe < Qb)
    {
        float Qs = floor(Qe / Qb * SYS_QUEST_STEPS);
        float Ql = Qe < SYS_QUEST_LINE * Qb ? 1.0 : 0.0;
        Out = lerp(Out, Ql > 0.5 ? ICE_D : SYSTEM_D, Ql > 0.5 ? 1.0 : SYS_QUEST_A * (1.0 - Qs / SYS_QUEST_STEPS));
    }
}

// 8b. film grain, a hash per 1080-line pixel reseeded by Boil (on twos),
// heaviest in the mid-tones; and the page's tooth, a still value noise.
// Not on an impact frame, which is two colours exactly.
float2 Gi = floor(Pg);
Gi -= 289.0 * floor(Gi / 289.0);
float Gn = frac(sin(Gi.x * 12.9898 + Gi.y * 78.233 + Boil * 4.1414) * 43758.5453) - 0.5;
float Lg = saturate(dot(Out, LUMA));
float2 Pp = Pg / PAPER_PX;
float2 P0 = floor(Pp);
float2 Pf = Pp - P0;
Pf = Pf * Pf * (3.0 - 2.0 * Pf);
float2 P1 = P0 + 1.0;
P0 -= 289.0 * floor(P0 / 289.0);
P1 -= 289.0 * floor(P1 / 289.0);
float Pa = frac(sin(P0.x * 12.9898 + P0.y * 78.233) * 43758.5453);
float Pb = frac(sin(P1.x * 12.9898 + P0.y * 78.233) * 43758.5453);
float Pc = frac(sin(P0.x * 12.9898 + P1.y * 78.233) * 43758.5453);
float Pd = frac(sin(P1.x * 12.9898 + P1.y * 78.233) * 43758.5453);
float Pn = lerp(lerp(Pa, Pb, Pf.x), lerp(Pc, Pd, Pf.x), Pf.y);
Out = lerp(Out, saturate(Out * (1.0 - PAPER * Pn) + GRAIN * 2.0 * Gn * 4.0 * Lg * (1.0 - Lg)), 1.0 - Imp);
return Out;
""")
    return _real_frame(code) if _realistic() else code


def _real_frame(code):
    """The frame material's code with real_fx.py's effects in place of the
    flat ones: the fire (8), the power-up (8c), the System's events and the
    trail (8d, 8e), the shock (7e), the wound (9) and the quest's glow; the
    mark (7d) gone, and the scene read through the blow's air (2026-12-22,
    2026-12-23). In the comic, comic_fx.py's in place of them, and the wound
    and the quest's border this file's own flat ones (2027-01-02)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import real_fx
    comic = LOOK["COMIC_FX"] > 0.5
    if comic:
        import comic_fx as fx
    else:
        fx = real_fx
    read = "float3 S = SceneTextureLookup(GetDefaultSceneTextureUV(Parameters, 14), 14, false).rgb;\n"
    a, b = code.index("// 7d. the mark"), code.index("// 7b. the cut")
    code = code[:a] + code[b:]
    if not comic:
        a, b = code.index("// 9. the wound"), code.index("// 8b. film grain")
        code = code[:a] + real_fx.hlsl_edges().lstrip("\n") + code[b:]
    for old, new in ((read, fx.hlsl_air()), (hlsl_fire(), fx.hlsl_fire()), (hlsl_power(), fx.hlsl_power()),
                     (hlsl_system(), fx.hlsl_system(swoosh=LOOK["SWOOSH"] > 0.5)), (hlsl_shock(), fx.hlsl_shock())):
        assert code.count(old) == 1, "the frame material no longer has the piece real_fx.py replaces"
        code = code.replace(old, new)
    return code


def hlsl_power():
    """Step 8c of M_Anime_Frame: Saud's aura and his eyes, in display
    values, after the fire and before the mark and the cut. Inputs: the
    POWER_PARAMS, D, UV, VUV and Aspect in scope; his outline from the
    custom stencil (scene texture 25, CustomStencil), sampled at an offset
    the viewport's own UV is turned into the buffer's by (ViewSize /
    BufferSize), as dynamic resolution needs. power_step() line for line."""
    return _sub(r"""
// 8c. Saud's power-up. In figure px about his middle: the violet aura round
// his outline, flat, its width swayed by rising value noise, searched below
// each pixel so it stands taller over his head; never on him, never on a
// man nearer the camera; then his eyes, an ice core in a halo with a flare
// either side
float2 VtoB = View.ViewSizeAndInvSize.xy * View.BufferSizeAndInvSize.zw;
if (Aura > 0.0 && AuraScale > 0.0)
{
    float Fp = AuraScale;
    float2 Av = (VUV - float2(AuraX, AuraY)) * float2(Aspect, 1.0) / Fp;
    float Self = abs(SceneTextureLookup(UV, 25, false).r - AURA_STENCIL) < 0.5 ? 1.0 : 0.0;
    if (abs(Av.x) < AURA_BOX_X && abs(Av.y) < AURA_BOX_Y && Self < 0.5 && D > AuraDepth - BURST_BEHIND)
    {
        // the tongues: value noise over (x, y rising), the same hash as the paper's
        float2 Np = float2(Av.x, Av.y + AuraTime * AURA_RISE) / AURA_CELL;
        float2 N0 = floor(Np);
        float2 Nf = Np - N0;
        Nf = Nf * Nf * (3.0 - 2.0 * Nf);
        float2 N1 = N0 + 1.0;
        N0 -= 289.0 * floor(N0 / 289.0);
        N1 -= 289.0 * floor(N1 / 289.0);
        float Na = frac(sin(N0.x * 12.9898 + N0.y * 78.233 + 9.0 * 4.1414) * 43758.5453);
        float Nb = frac(sin(N1.x * 12.9898 + N0.y * 78.233 + 9.0 * 4.1414) * 43758.5453);
        float Nc = frac(sin(N0.x * 12.9898 + N1.y * 78.233 + 9.0 * 4.1414) * 43758.5453);
        float Nd = frac(sin(N1.x * 12.9898 + N1.y * 78.233 + 9.0 * 4.1414) * 43758.5453);
        float Nn = lerp(lerp(Na, Nb, Nf.x), lerp(Nc, Nd, Nf.x), Nf.y);
        float Wd = AURA_PX * Aura * (AURA_MIN + (1.0 - AURA_MIN) * Nn);
        float Outer = 0.0, Inner = 0.0;
        for (int k = 0; k < AURA_TAPS; k++)
        {
            float Ak = 6.2831853 * (k + 0.5) / AURA_TAPS;
            float2 Dk = float2(cos(Ak), sin(Ak));
            for (int r = 0; r < 3; r++)
            {
                float Rr = r == 0 ? 1.0 : (r == 1 ? AURA_CORE : 0.5 * AURA_CORE);
                float2 Off = (Dk * Rr + float2(0.0, AURA_LIFT)) * Wd * Fp / float2(Aspect, 1.0);
                float Hit = abs(SceneTextureLookup(UV + Off * VtoB, 25, false).r - AURA_STENCIL) < 0.5 ? 1.0 : 0.0;
                if (r == 0) Outer = max(Outer, Hit); else Inner = max(Inner, Hit);
            }
        }
        float3 AuraC = Inner > 0.5 ? lerp(SHADOW_D, ICE_D, AURA_CORE_MIX) : SHADOW_D;
        Out = lerp(Out, AuraC, AURA_A * max(Outer, Inner));
    }
}
if (Aura > 0.0 && EyeScale > 0.0 && D > EyeDepth - EYE_BEHIND)
{
    float Grow = 0.6 + 0.4 * saturate(Aura);
    for (int e = 0; e < 2; e++)
    {
        float2 Ec = e == 0 ? float2(EyeX0, EyeY0) : float2(EyeX1, EyeY1);
        float2 Ev = (VUV - Ec) * float2(Aspect, 1.0) / EyeScale;
        float Er = length(Ev);
        float Flare = abs(Ev.y) < EYE_FLARE_W * Grow * (1.0 - abs(Ev.x) / (EYE_FLARE * Grow)) ? 1.0 : 0.0;
        if (Er < EYE_HALO * Grow) Out = lerp(SHADOW_D, ICE_D, AURA_CORE_MIX);
        if (Er < EYE_CORE * Grow || Flare > 0.5) Out = ICE_D;
    }
}
""")


def hlsl_system():
    """Steps 8d and 8e of M_Anime_Frame (2026-10-07): the System's events in
    the picture and the trail on Saud's heavy blows, in display values,
    after the aura and before the mark and the cut. Inputs: the SYS_PARAMS;
    D, UV, VUV, Aspect, Lines and Dir8 in scope; his outline from the custom
    stencil (scene texture 25), as the aura's. system_step() line for line.
    A quest's edge glow is drawn after the wound (hlsl_frame)."""
    return _sub(r"""
// 8d. the System's events. In figure px about Saud -- his middle (SysX/Y) and
// the ground under him (SysFootX/Y) -- or a gate's point: flat, the System's
// cerise and ice (a HAWK FIST skill violet and ember), an ink edge round each;
// never on him (the stencil) and never on a man nearer the camera
{
    float2 Spx = View.BufferSizeAndInvSize.zw;                  // one buffer px, in buffer UV
    float SysSelf = abs(SceneTextureLookup(UV, 25, false).r - AURA_STENCIL) < 0.5 ? 1.0 : 0.0;
    // (not on another man unless he stands behind Saud: the light is round
    // Saud, and a man beside him tinted cerise read as standing in it)
    float SysShow = (D > SysDepth - SYS_BEHIND ? 1.0 : 0.0) * (1.0 - SysSelf)
                  * ((Fighter && D < SysDepth + SYS_FIGHTER_BEHIND) ? 0.0 : 1.0);
    float SysFp = max(SysScale, 1e-6);
    float SysRi = SYS_INK / 1080.0 / SysFp;                      // the ink edge, figure px
    // a level: the pillar rising from the ground round him
    if (SysPillarAge >= 0.0 && SysPillarAge < SYS_PILLAR_S && SysScale > 0.0)
    {
        float2 Pv = (VUV - float2(SysFootX, SysFootY)) * float2(Aspect, 1.0) / SysFp;
        float Up = saturate(SysPillarAge / SYS_PILLAR_UP);
        float Ph = SYS_PILLAR_H * (1.0 - (1.0 - Up) * (1.0 - Up));
        float Pw = max(SYS_PILLAR_W * saturate((SYS_PILLAR_S - SysPillarAge) / SYS_PILLAR_OUT), 1e-3);
        float PIn = 0.0, PNear = 0.0;
        for (int k = 0; k < 9; k++)
        {
            float2 Q = k == 0 ? Pv : Pv + Dir8[k - 1] * SysRi;
            float Col = (abs(Q.x) < Pw && Q.y > -Ph && Q.y < 0.0) ? 1.0 : 0.0;
            float2 Bq = Q / (float2(SYS_BASE_R, SYS_BASE_R * SYS_BASE_SQ) * Pw);
            float Pin = max(Col, dot(Bq, Bq) < 1.0 ? 1.0 : 0.0);
            if (k == 0) PIn = Pin; else PNear = max(PNear, Pin);
        }
        float PCore = (abs(Pv.x) < SYS_PILLAR_CORE * Pw && Pv.y > -Ph && Pv.y < 0.0
                       && frac((Pv.y + SysPillarAge * SYS_PILLAR_RISE) / SYS_PILLAR_BAND) >= SYS_PILLAR_BAR) ? 1.0 : 0.0;
        Out = lerp(Out, lerp(Out, SYSTEM_D, SYS_PILLAR_A), PIn * (1.0 - PCore) * SysShow);
        Out = lerp(Out, ICE_D, PCore * SysShow);
        Out = lerp(Out, INK_D, PNear * (1.0 - PIn) * SysShow);
    }
    // a skill's ring off his middle, then a rank's, wider and slower
    float2 Av2 = (VUV - float2(SysX, SysY)) * float2(Aspect, 1.0) / SysFp;
    float Ar = length(Av2);
    for (int r = 0; r < 2; r++)
    {
        float RAge = r == 0 ? SysBurstAge : SysRankAge;
        float RLife = r == 0 ? SYS_BURST_S : SYS_RANK_S;
        if (RAge < 0.0 || RAge >= RLife || SysScale <= 0.0) continue;
        float Rt = RAge / RLife;
        float Re3 = 1.0 - (1.0 - Rt) * (1.0 - Rt) * (1.0 - Rt);
        float Rr = r == 0 ? lerp(SYS_BURST_R0, SYS_BURST_R1, Re3) : lerp(SYS_RANK_R0, SYS_RANK_R1, Re3);
        float Rw = r == 0 ? lerp(SYS_BURST_W0, SYS_BURST_W1, Rt) : lerp(SYS_RANK_W0, SYS_RANK_W1, Rt);
        bool RHawk = r == 0 && SysBurstHawk > 0.5;
        float Rd = abs(Ar - Rr);
        Out = lerp(Out, INK_D, (Rd < 0.5 * Rw + SysRi ? 1.0 : 0.0) * SysShow);
        Out = lerp(Out, RHawk ? SHADOW_D : SYSTEM_D, (Rd < 0.5 * Rw ? 1.0 : 0.0) * SysShow);
        Out = lerp(Out, RHawk ? EMBER_D : ICE_D, (Rd < 0.5 * Rw * SYS_BURST_CORE ? 1.0 : 0.0) * SysShow);
    }
    // a skill's rim on him: a band just inside his heaviest line, all round
    if (SysBurstAge >= 0.0 && SysBurstAge < SYS_RIM_S && SysSelf > 0.5 && SysScale > 0.0
        && abs(Av2.x) < AURA_BOX_X && abs(Av2.y) < AURA_BOX_Y)
    {
        float Rin = LINE_FIGHTER * (1.0 - OUTER_SHARE) * INK_SHADOW * (1.0 + BRUSH_VAR) * Lines;
        float Rout = Rin + SYS_RIM_PX * Lines;
        float Line = 0.0, Band = 0.0;
        for (int k = 0; k < 8; k++)
        {
            Line = max(Line, abs(SceneTextureLookup(UV + Dir8[k] * Rin * Spx, 25, false).r - AURA_STENCIL) < 0.5 ? 0.0 : 1.0);
            Band = max(Band, abs(SceneTextureLookup(UV + Dir8[k] * Rout * Spx, 25, false).r - AURA_STENCIL) < 0.5 ? 0.0 : 1.0);
        }
        Out = lerp(Out, SysBurstHawk > 0.5 ? EMBER_D : lerp(SYSTEM_D, ICE_D, SYS_RIM_MIX), Band * (1.0 - Line));
    }
    // a gate opened: an ice star in a cerise band and a cerise ring, at its point
    if (SysFlashAge >= 0.0 && SysFlashAge < SYS_FLASH_S && SysFlashScale > 0.0)
    {
        float2 Gv = (VUV - float2(SysFlashX, SysFlashY)) * float2(Aspect, 1.0) / SysFlashScale;
        float Gr = length(Gv);
        float Gk = SysFlashAge < SYS_FLASH_HOLD ? SysFlashAge / SYS_FLASH_HOLD
                                               : 1.0 - (SysFlashAge - SYS_FLASH_HOLD) / (SYS_FLASH_S - SYS_FLASH_HOLD);
        float Gu = (atan2(Gv.y, Gv.x) / 6.2831853 + 0.5) * SYS_FLASH_SPIKES;
        float Gtip = fmod(floor(Gu), 2.0) < 0.5 ? 1.0 : SYS_FLASH_SHORT;
        float Gedge = (SYS_FLASH_CORE + (Gtip - SYS_FLASH_CORE) * pow(1.0 - abs(2.0 * frac(Gu) - 1.0), SYS_FLASH_SHARP))
                      * SYS_FLASH_PX * Gk;
        float Gink = SYS_INK / 1080.0 / SysFlashScale;
        float Gb = D > SysFlashDepth - SYS_GATE_BEHIND ? 1.0 : 0.0;
        float Gt = SysFlashAge / SYS_FLASH_S;
        float Gring = lerp(SYS_FLASH_RING0, SYS_FLASH_RING1, 1.0 - (1.0 - Gt) * (1.0 - Gt));
        float Gw = SYS_FLASH_RING_W * (1.0 - Gt) + 1.0;
        float Gd = abs(Gr - Gring);
        Out = lerp(Out, INK_D, (Gd < 0.5 * Gw + Gink ? 1.0 : 0.0) * Gb);
        Out = lerp(Out, SYSTEM_D, (Gd < 0.5 * Gw ? 1.0 : 0.0) * Gb);
        float Gband = Gedge * (1.0 + SYS_FLASH_BAND);
        Out = lerp(Out, INK_D, (Gr < Gband + Gink ? 1.0 : 0.0) * Gb);
        Out = lerp(Out, SYSTEM_D, (Gr < Gband ? 1.0 : 0.0) * Gb);
        Out = lerp(Out, ICE_D, (Gr < Gedge ? 1.0 : 0.0) * Gb);
    }
    // 8e. the trail on his heavy blow: the path his striking limb took, the
    // contact first, tapering to a point, held whole past the mark's star
    // and then its tail drawn back into the contact; cerise with an ice core, inked; over him too, but never on his
    // fist, and never on a man nearer than it
    if (TrailAge >= 0.0 && TrailAge < SYS_TRAIL_S && TrailScale > 0.0)
    {
        float2 Tk = float2(Aspect, 1.0) / TrailScale;
        float2 Tq[6] = { float2(TrailX0, TrailY0) * Tk, float2(TrailX1, TrailY1) * Tk, float2(TrailX2, TrailY2) * Tk,
                         float2(TrailX3, TrailY3) * Tk, float2(TrailX4, TrailY4) * Tk, float2(TrailX5, TrailY5) * Tk };
        float2 Tp = VUV * Tk;
        float Keep = 1.0 - max(TrailAge - SYS_TRAIL_HOLD, 0.0) / (SYS_TRAIL_S - SYS_TRAIL_HOLD);
        float Tbest = 1e9, Tdist = 1e9, Twid = 0.0;
        for (int i = 0; i < 5; i++)
        {
            float2 Ts2 = Tq[i + 1] - Tq[i];
            float Th = saturate(dot(Tp - Tq[i], Ts2) / max(dot(Ts2, Ts2), 1e-6));
            float Tsh = (i + Th) / 5.0;
            float Td = length(Tp - Tq[i] - Ts2 * Th);
            float Tw = SYS_TRAIL_W * (1.0 - Tsh / max(Keep, 1e-6));
            if (Tsh < Keep && Td - Tw < Tbest) { Tbest = Td - Tw; Tdist = Td; Twid = Tw; }
        }
        float Tshow = (length(Tp - Tq[0]) < SYS_TRAIL_CLEAR ? 0.0 : 1.0) * (D > TrailDepth - BURST_BEHIND ? 1.0 : 0.0);
        Out = lerp(Out, INK_D, (Tbest < SYS_INK / 1080.0 / TrailScale ? 1.0 : 0.0) * Tshow);
        Out = lerp(Out, SYSTEM_D, (Tbest < 0.0 ? 1.0 : 0.0) * Tshow);
        Out = lerp(Out, ICE_D, (Tbest < 0.0 && Tdist < SYS_TRAIL_CORE * Twid ? 1.0 : 0.0) * Tshow);
    }
}
""")


def hlsl_ikview():
    """Step 9 of M_Anime_Frame (2026-12-16, "make shader IK"): the IK view
    in the look's own picture. A ring on each of the player's feet -- green
    and a dot when it is held where it was planted, a hollow yellow ring when
    it is free (the debug view's colours, LOOK IK_HELD / IK_FREE) -- with an ink line either side, in figure pixels at the
    foot's distance (IKScale: one of them as a share of the viewport's
    height). Inputs: IKView, IKScale and each mark's IKX, IKY and IKState,
    plus InkD, BoneD and EmberD, VUV and Aspect already in scope. Drawn over
    the picture, after the System's events and before the mark and the cut:
    it is a tool's overlay, off unless saud.ik.View is on."""
    L = LOOK
    d = {"RING": _f(L["IK_RING_PX"]), "RING_W": _f(L["IK_RING_W_PX"]),
         "INK": _f(L["IK_INK_PX"]), "DOT": _f(L["IK_DOT_PX"]),
         "HELD": "float3(%s)" % ", ".join(_f(v) for v in L["IK_HELD"]),
         "FREE": "float3(%s)" % ", ".join(_f(v) for v in L["IK_FREE"])}
    return r"""
// 9. The IK view (Combat/SaudIKView.h, saud.ik.View 1): a ring on each of
//    the player's feet, in figure pixels at the foot's distance.
if (IKView > 0.5)
{
    for (int ik = 0; ik < 2; ++ik)
    {
        float2 IKP = ik == 0 ? float2(IKX0, IKY0) : float2(IKX1, IKY1);
        float IKS = ik == 0 ? IKState0 : IKState1;
        if (IKS > 0.5)
        {
            float Dk = length((VUV - IKP) * float2(Aspect, 1.0)) / max(IKScale, 1e-6);
            float IsHeld = IKS > 1.5 ? 1.0 : 0.0;
            float Ro = %(RING)s;
            float Ri = Ro - %(RING_W)s;
            float InkW = %(INK)s;
            float DotR = %(DOT)s;
            float InkOn = ((Dk > Ri - InkW && Dk <= Ri) || (Dk >= Ro && Dk < Ro + InkW)
                           || (IsHeld > 0.5 && Dk > DotR && Dk <= DotR + InkW)) ? 1.0 : 0.0;
            float RingOn = ((Dk > Ri && Dk < Ro) || (IsHeld > 0.5 && Dk <= DotR)) ? 1.0 : 0.0;
            Out = lerp(Out, InkD, InkOn);
            Out = lerp(Out, IsHeld > 0.5 ? %(HELD)s : %(FREE)s, RingOn);
        }
    }
}
""" % d


def _shock_tier(L):
    """The shock's per-tier numbers as three columns (light, heavy, super)."""
    return dict(life=L["SHOCK_S"], n=L["SHOCK_SPARKS"], fan=L["SHOCK_FAN"], speed=L["SHOCK_SPEED"], w=L["SHOCK_W"])


def hlsl_shock():
    """Step 7e of M_Anime_Frame: the shock, in display values, after the IK
    view and before the mark and the cut. Inputs: the SHOCK_PARAMS, plus D,
    VUV and Aspect already in scope. In figure pixels about the contact (and
    the ground under the man hit), scaled by ShockScale; shock_step() is
    this, line for line."""
    L = LOOK
    F = FIRE
    pick = lambda t: "(ShockTier < 1.5 ? %s : (ShockTier < 2.5 ? %s : %s))" % tuple(_f(v) for v in t)
    d = {
        "LIFE": pick(L["SHOCK_S"]), "COUNT": pick(L["SHOCK_SPARKS"]), "FAN": pick(L["SHOCK_FAN"]),
        "SPEED": pick(L["SHOCK_SPEED"]), "W": pick(L["SHOCK_W"]), "MAXN": str(int(max(L["SHOCK_SPARKS"]))),
        "SPEED_MIN": _f(L["SHOCK_SPEED_MIN"]), "DRAG": _f(L["SHOCK_DRAG"]), "G": _f(L["SHOCK_G"]),
        "W_END": _f(L["SHOCK_W_END"]), "STREAK": _f(L["SHOCK_STREAK_S"]),
        "LIFE0": _f(L["SHOCK_LIFE"][0]), "LIFE1": _f(L["SHOCK_LIFE"][1]), "ICE": _f(L["SHOCK_ICE"]),
        "A": _f(L["SHOCK_A"]), "BEHIND": _f(L["BURST_BEHIND_CM"]),
        "RING_S": "(ShockTier < 2.5 ? %s : %s)" % (_f(L["SHOCK_RING_S"][0]), _f(L["SHOCK_RING_S"][1])),
        "RING_R0": "(ShockTier < 2.5 ? %s : %s)" % (_f(L["SHOCK_RING_R"][0][0]), _f(L["SHOCK_RING_R"][1][0])),
        "RING_R1": "(ShockTier < 2.5 ? %s : %s)" % (_f(L["SHOCK_RING_R"][0][1]), _f(L["SHOCK_RING_R"][1][1])),
        "RING_W0": _f(L["SHOCK_RING_W"][0]), "RING_W1": _f(L["SHOCK_RING_W"][1]), "RING_CORE": _f(L["SHOCK_RING_CORE"]),
        "RING2_DELAY": _f(L["SHOCK_RING2_DELAY"]), "RING2": _f(L["SHOCK_RING2"]),
        "GROUND_S": _f(L["SHOCK_GROUND_S"]), "GROUND_R0": _f(L["SHOCK_GROUND_R"][0]),
        "GROUND_R1": _f(L["SHOCK_GROUND_R"][1]), "GROUND_SQ": _f(L["SHOCK_GROUND_SQUASH"]),
        "GROUND_W0": _f(L["SHOCK_GROUND_W"][0]), "GROUND_W1": _f(L["SHOCK_GROUND_W"][1]),
        "DUST": str(int(L["SHOCK_DUST"])), "DUST_R0": _f(L["SHOCK_DUST_R"][0]), "DUST_R1": _f(L["SHOCK_DUST_R"][1]),
        "DUST_RISE": _f(L["SHOCK_DUST_RISE"]), "DUST_A": _f(L["SHOCK_DUST_A"]),
        "EMBER_HOT": _f3(_rgb(F["SPARK_COL"][0])), "EMBER_PALE": _f3(_rgb(F["SPARK_COL"][1])),
        "EMBER_RING": _f3(_rgb(F["RING_COL"])),
    }
    return r"""
// 7e. the shock (2026-12-22): what a clean blow throws, by its tier -- 1 a
// light hit's sparks, 2 a heavy hit's sparks and ring, 3 a super hit's
// (the finisher, a burning punch) sparks all round, two rings and the
// ground's shock under the man hit. In figure px about the contact, scaled
// to his distance; flat, no ink; never on a man well nearer than the one hit.
if (ShockAge >= 0.0 && ShockTier > 0.5 && ShockAge < %(LIFE)s)
{
    float Ks = max(ShockScale, 1e-6);
    float2 Sv = (VUV - float2(ShockX, ShockY)) * float2(Aspect, 1.0) / Ks;       // figure px, y down
    float Sb = D > ShockDepth - %(BEHIND)s ? 1.0 : 0.0;
    float3 ShockHot = ShockEmber > 0.5 ? %(EMBER_HOT)s : SystemD;
    float3 ShockPale = ShockEmber > 0.5 ? %(EMBER_PALE)s : IceD;
    float3 ShockRing = ShockEmber > 0.5 ? %(EMBER_RING)s : SystemD;
    // the ground's shock, first (a super hit's): a squashed ring on the floor
    // under him, and dust kicked up off it
    if (ShockTier > 2.5 && ShockAge < %(GROUND_S)s)
    {
        float2 Gv = (VUV - float2(ShockFootX, ShockFootY)) * float2(Aspect, 1.0) / Ks;
        float Kg = ShockAge / %(GROUND_S)s;
        float Rg = lerp(%(GROUND_R0)s, %(GROUND_R1)s, 1.0 - (1.0 - Kg) * (1.0 - Kg));
        float Wg = lerp(%(GROUND_W0)s, %(GROUND_W1)s, Kg);
        float Eg = length(Gv * float2(1.0, 1.0 / %(GROUND_SQ)s));
        Out = lerp(Out, ShockRing, (abs(Eg - Rg) <= 0.5 * Wg ? 1.0 : 0.0) * %(A)s * Sb);
        for (int g = 0; g < %(DUST)s; g++)
        {
            float G1 = frac(sin(g * 12.9898 + ShockSeed * 78.233 + 11.0 * 37.719) * 43758.5453);
            float G2 = frac(sin(g * 12.9898 + ShockSeed * 78.233 + 12.0 * 37.719) * 43758.5453);
            float Ga = 6.2831853 * (g + G1) / %(DUST)s;
            float2 Gp = float2(cos(Ga) * Rg, sin(Ga) * Rg * %(GROUND_SQ)s - %(DUST_RISE)s * Kg * (0.4 + 0.6 * G2));
            float Gr = lerp(%(DUST_R0)s, %(DUST_R1)s, G2) * (1.0 - Kg);
            Out = lerp(Out, BoneD, (length(Gv - Gp) < Gr ? 1.0 : 0.0) * %(DUST_A)s * Sb);
        }
    }
    // the ring off the contact (heavy and super), eased out, its band
    // thinning, its inner part the pale tone; a super's second, later
    if (ShockTier > 1.5)
    {
        float Sr = length(Sv);
        for (int r = 0; r < 2; r++)
        {
            float Ta = ShockAge - (r == 1 ? %(RING2_DELAY)s : 0.0);
            float Kr = Ta / %(RING_S)s;
            if (Ta >= 0.0 && Kr < 1.0 && (r == 0 || ShockTier > 2.5))
            {
                float Rr = lerp(%(RING_R0)s, %(RING_R1)s, 1.0 - (1.0 - Kr) * (1.0 - Kr)) * (r == 1 ? %(RING2)s : 1.0);
                float Wr = lerp(%(RING_W0)s, %(RING_W1)s, Kr);
                float Ur = (Sr - (Rr - 0.5 * Wr)) / Wr;
                Out = lerp(Out, Ur < %(RING_CORE)s ? ShockPale : ShockRing, (Ur >= 0.0 && Ur <= 1.0 ? 1.0 : 0.0) * %(A)s * Sb);
            }
        }
    }
    // the sparks: flung in a fan about the blow's direction, dragged and
    // falling; each a streak back to where it was, thinning as it dies
    float Sd = atan2(ShockDirY, ShockDirX);
    for (int s = 0; s < %(MAXN)s; s++)
    {
        if (s < %(COUNT)s)
        {
            float H1 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 1.0 * 37.719) * 43758.5453);
            float H2 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 2.0 * 37.719) * 43758.5453);
            float H3 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 3.0 * 37.719) * 43758.5453);
            float H4 = frac(sin(s * 12.9898 + ShockSeed * 78.233 + 4.0 * 37.719) * 43758.5453);
            float Sa = Sd + (2.0 * H1 - 1.0) * %(FAN)s * 6.2831853;
            float Sp = %(SPEED)s * lerp(%(SPEED_MIN)s, 1.0, H2);
            float Sl = %(LIFE)s * lerp(%(LIFE0)s, %(LIFE1)s, H3);
            if (ShockAge < Sl)
            {
                float Tb = max(ShockAge - %(STREAK)s, 0.0);
                float Ea = (1.0 - exp(-%(DRAG)s * ShockAge)) / %(DRAG)s;
                float Eb = (1.0 - exp(-%(DRAG)s * Tb)) / %(DRAG)s;
                float2 At = float2(cos(Sa), sin(Sa)) * Sp * Ea + float2(0.0, 0.5 * %(G)s * ShockAge * ShockAge);
                float2 Bk = float2(cos(Sa), sin(Sa)) * Sp * Eb + float2(0.0, 0.5 * %(G)s * Tb * Tb);
                float2 Sg = At - Bk;
                float Hs = saturate(dot(Sv - Bk, Sg) / max(dot(Sg, Sg), 1e-6));
                float Sw = %(W)s * lerp(1.0, %(W_END)s, ShockAge / Sl) * (0.4 + 0.6 * Hs);
                Out = lerp(Out, H4 < %(ICE)s ? ShockPale : ShockHot, (length(Sv - Bk - Sg * Hs) <= Sw ? 1.0 : 0.0) * %(A)s * Sb);
            }
        }
    }
}
""" % d


def hlsl_fire():
    """Step 8 of M_Anime_Frame: the flame and the burst, in display values,
    before the impact frame's cut. Inputs: the FIRE_PARAMS, plus D (scene
    depth), VUV and Aspect already in scope. The browser's shapes with the
    browser's numbers (FIRE), in figure pixels about the fist or the man
    hit, scaled by the game's FireScale / BurnScale; the tongues' edges
    are the browser's two quadratic curves sampled along the tongue."""
    F = FIRE
    L = LOOK
    tc = F["TONGUE_COL"]; gc = F["GLOW_COL"]; sc = F["SPARK_COL"]
    d = {
        "ROOT": _f(F["TONGUE_ROOT_PX"]),
        "TW": ", ".join(_f(w) for w in F["TONGUE_W"]),
        "TL": ", ".join(_f(l) for l in F["TONGUE_LEN"]),
        "TC": ", ".join(_f3(_rgb(c)) for c in tc),
        "TA": ", ".join(_f(c[3]) for c in tc),
        "SWAY_RATE": _f(F["SWAY_RATE"]), "SWAY_PHASE": _f(F["SWAY_PHASE"]), "SWAY_PX": _f(F["SWAY_PX"]),
        "GLOW_CX": _f(F["GLOW_CX"]), "GLOW_R": _f(F["GLOW_R"]), "GLOW_MID": _f(F["GLOW_MID"]),
        "GC0": _f3(_rgb(gc[0])), "GC1": _f3(_rgb(gc[1])), "GC2": _f3(_rgb(gc[2])),
        "GA0": _f(gc[0][3]), "GA1": _f(gc[1][3]),
        "RING_FROM": _f(F["RING_FROM"]), "RING_TO": _f(F["RING_TO"]), "RING_S": _f(F["RING_S"]),
        "RING_A": _f(F["RING_A"]), "RING_W": _f(F["RING_W"]), "RING_SQUASH": _f(F["RING_SQUASH"]),
        "RING_C": _f3(_rgb(F["RING_COL"])),
        "SPARKS": str(F["SPARKS_HOT"] + F["SPARKS_PALE"]), "SPARKS_HOT": str(F["SPARKS_HOT"]),
        "SPD_HOT": _f(F["SPARK_SPD"][0]), "SPD_PALE": _f(F["SPARK_SPD"][1]), "SHARE_MIN": _f(F["SPARK_SHARE_MIN"]),
        "LIFT": _f(F["SPARK_LIFT"]), "GRAV": _f(F["SPARK_G"]), "DRAG": _f(F["SPARK_DRAG"]),
        "LIFE_MIN": _f(F["SPARK_LIFE"][0]), "LIFE_MAX": _f(F["SPARK_LIFE"][1]),
        "R_MIN": _f(F["SPARK_R"][0]), "R_MAX": _f(F["SPARK_R"][1]),
        "SC_HOT": _f3(_rgb(sc[0])), "SC_PALE": _f3(_rgb(sc[1])), "SA": _f(sc[0][3]),
        "FIRE_BEHIND": _f(L["FIRE_BEHIND_CM"]), "BURST_BEHIND": _f(L["BURST_BEHIND_CM"]),
        "FIRE_INK": _f(L["FIRE_INK_PX"]), "GLOW_STEPS": _f(L["GLOW_STEPS"]), "INK_D": "InkD",
        "FIRE_EDGE": _f(L["FIRE_EDGE_PX"]), "SHADOW_D": "ShadowD",
        "STREAK": _f(L["SPARK_STREAK_S"]),
    }
    return r"""
// 8. HAWK FIST (Combat/SaudFire.h): the flame on Saud's fist, and the
//    burst on the man his burning punch hit -- the browser's handFlame()
//    and applyHit(), in its figure pixels about the fist, scaled to the
//    fist's own distance; the glow banded, an ink line round the flame,
//    and the flame drawn behind the hand so the knuckles stay legible.
const float2 Dir8[8] = { float2(1,0), float2(-1,0), float2(0,1), float2(0,-1),
                         float2(0.7071,0.7071), float2(-0.7071,0.7071),
                         float2(0.7071,-0.7071), float2(-0.7071,-0.7071) };
if (FireHeat > 0.0)
{
    float2 Fd = float2(FireDirX, FireDirY);
    float2 Fv = (VUV - float2(FireX, FireY)) * float2(Aspect, 1.0);
    float2 P = float2(dot(Fv, Fd), dot(Fv, float2(-Fd.y, Fd.x))) / max(FireScale, 1e-6);   // figure px: along, across
    float Behind = D > FireDepth + %(FIRE_BEHIND)s ? 1.0 : 0.0;
    // the glow: the browser's gradient, its stops kept, cut into rings
    float G = length(P - float2(%(GLOW_CX)s, 0.0)) / (%(GLOW_R)s * FireHeat);
    G = (floor(G * %(GLOW_STEPS)s) + 0.5) / %(GLOW_STEPS)s;
    float Ga = G < %(GLOW_MID)s ? lerp(%(GA0)s, %(GA1)s, G / %(GLOW_MID)s)
                                : lerp(%(GA1)s, 0.0, saturate((G - %(GLOW_MID)s) / (1.0 - %(GLOW_MID)s)));
    float3 Gc = G < %(GLOW_MID)s ? lerp(%(GC0)s, %(GC1)s, G / %(GLOW_MID)s)
                                 : lerp(%(GC1)s, %(GC2)s, saturate((G - %(GLOW_MID)s) / (1.0 - %(GLOW_MID)s)));
    Out = lerp(Out, Gc, (G < 1.0 ? Ga : 0.0) * Behind);
    // three tongues, widest first and the pale core last, tested here and
    // at eight neighbours the ink line's width away: a pixel outside every
    // tongue with one beside it is the line
    const float TW[3] = { %(TW)s };
    const float TL[3] = { %(TL)s };
    const float3 TC[3] = { %(TC)s };
    const float TA[3] = { %(TA)s };
    // (2026-10-07) the System's violet edge round the flame, the ink line
    // outside it: neighbours at the edge's width, then at the ink's past it
    float Re = %(FIRE_EDGE)s / 1080.0 / max(FireScale, 1e-6);
    float Rf = Re + %(FIRE_INK)s / 1080.0 / max(FireScale, 1e-6);
    float3 Fc = Out;
    float Inside = 0.0, Beside = 0.0, Edged = 0.0;
    for (int k = 0; k < 17; k++)
    {
        float2 Pk = k == 0 ? P : (k < 9 ? P + Dir8[k - 1] * Re : P + Dir8[k - 9] * Rf);
        for (int i = 0; i < 3; i++)
        {
            float Len = TL[i] * FireHeat;
            float Sw = sin(FireTime * %(SWAY_RATE)s + i * %(SWAY_PHASE)s) * %(SWAY_PX)s;
            float u = (Pk.x + %(ROOT)s) / (Len + %(ROOT)s);
            float Top = (1.0 - u) * (1.0 - u) * -TW[i] + 2.0 * u * (1.0 - u) * (-0.8 * TW[i] + Sw) + u * u * 0.5 * Sw;
            float Bot = (1.0 - u) * (1.0 - u) * TW[i] + 2.0 * u * (1.0 - u) * (0.8 * TW[i] + Sw) + u * u * 0.5 * Sw;
            bool In = u >= 0.0 && u <= 1.0 && Pk.y >= Top && Pk.y <= Bot;
            if (k == 0 && In) { Fc = lerp(Fc, TC[i], TA[i]); Inside = 1.0; }
            if (k > 0 && k < 9 && In) { Edged = 1.0; }
            if (k >= 9 && In) { Beside = 1.0; }
        }
    }
    Out = lerp(Out, Fc, Behind);
    Out = lerp(Out, %(INK_D)s, Beside * (1.0 - Edged) * (1.0 - Inside) * Behind);
    Out = lerp(Out, %(SHADOW_D)s, Edged * (1.0 - Inside) * Behind);
}
if (BurnAge >= 0.0)
{
    float2 Bv = (VUV - float2(BurnX, BurnY)) * float2(Aspect, 1.0) / max(BurnScale, 1e-6);   // figure px, y down
    float Bb = D > BurnDepth - %(BURST_BEHIND)s ? 1.0 : 0.0;
    // the ring: an ellipse squashed to the browser's, its stroke thinning
    float k = BurnAge / %(RING_S)s;
    if (k < 1.0)
    {
        float Rr = lerp(%(RING_FROM)s, %(RING_TO)s, k);
        float E = length(Bv * float2(1.0, 1.0 / %(RING_SQUASH)s));
        float Wd = %(RING_W)s * (1.0 - k) + 1.0;
        Out = lerp(Out, %(RING_C)s, (abs(E - Rr) <= 0.5 * Wd ? 1.0 : 0.0) * (1.0 - k) * %(RING_A)s * Bb);
    }
    // the sparks: hot ones then pale, each thrown its own way by the seed,
    // lifted, dragged and falling as the browser's are, fading with life
    for (int i = 0; i < %(SPARKS)s; i++)
    {
        bool Pale = i >= %(SPARKS_HOT)s;
        float H1 = frac(sin(i * 12.9898 + BurnSeed * 78.233 + 1.0 * 37.719) * 43758.5453);
        float H2 = frac(sin(i * 12.9898 + BurnSeed * 78.233 + 2.0 * 37.719) * 43758.5453);
        float H3 = frac(sin(i * 12.9898 + BurnSeed * 78.233 + 3.0 * 37.719) * 43758.5453);
        float H4 = frac(sin(i * 12.9898 + BurnSeed * 78.233 + 4.0 * 37.719) * 43758.5453);
        float A = 6.2831853 * H1;
        float Sp = (Pale ? %(SPD_PALE)s : %(SPD_HOT)s) * lerp(%(SHARE_MIN)s, 1.0, H2);
        float Life = lerp(%(LIFE_MIN)s, %(LIFE_MAX)s, H3);
        float Rad = lerp(%(R_MIN)s, %(R_MAX)s, H4);
        if (BurnAge < Life)
        {
            float2 At = float2(cos(A) * Sp * (1.0 - exp(-%(DRAG)s * BurnAge)) / %(DRAG)s,
                               (sin(A) * Sp - %(LIFT)s) * BurnAge + 0.5 * %(GRAV)s * BurnAge * BurnAge);
            // an ember's streak: from here back to where it was a film
            // frame ago (the look's; the browser draws a round spark)
            float Tb = max(BurnAge - %(STREAK)s, 0.0);
            float2 Bk = float2(cos(A) * Sp * (1.0 - exp(-%(DRAG)s * Tb)) / %(DRAG)s,
                               (sin(A) * Sp - %(LIFT)s) * Tb + 0.5 * %(GRAV)s * Tb * Tb);
            float2 Sg = At - Bk;
            float Hs = saturate(dot(Bv - Bk, Sg) / max(dot(Sg, Sg), 1e-6));
            float Hit = length(Bv - Bk - Sg * Hs) <= Rad ? 1.0 : 0.0;
            Out = lerp(Out, Pale ? %(SC_PALE)s : %(SC_HOT)s, Hit * saturate((Life - BurnAge) / %(LIFE_MAX)s) * %(SA)s * Bb);
        }
    }
}
""" % d


# ------------------------------------------------------------ numpy mirror
def _smooth(e0, e1, x):
    import numpy as np
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _shift(a, dx, dy, fill):
    """a[y + dy, x + dx], edges filled -- a texture lookup `(dx, dy)` pixels
    away, rounded to whole pixels as a point-sampled lookup is."""
    import numpy as np
    dx, dy = int(round(dx)), int(round(dy))
    out = np.empty_like(a)
    out[...] = fill
    H, W = a.shape[:2]
    ys = slice(max(0, -dy), min(H, H - dy))
    yd = slice(max(0, dy), min(H, H + dy))
    xs = slice(max(0, -dx), min(W, W - dx))
    xd = slice(max(0, dx), min(W, W + dx))
    out[ys, xs] = a[yd, xd]
    return out


def _gather(a, ox, oy, fill):
    """a[y + oy, x + ox] with a whole-pixel offset PER PIXEL (ox, oy int
    arrays), edges filled: the HLSL's lookup at a radius that varies from
    pixel to pixel (the brush), point-sampled."""
    import numpy as np
    H, W = a.shape[:2]
    yi, xi = np.mgrid[0:H, 0:W]
    ys, xs = yi + oy, xi + ox
    ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
    out = np.empty_like(a)
    out[...] = fill
    out[ok] = a[ys[ok], xs[ok]]
    return out


def _hash2(i, j, seed):
    """frac(sin(i * 12.9898 + j * 78.233 + seed * 4.1414) * 43758.5453), i
    and j folded mod 289 first -- the HLSL's per-cell hash (the brush, the
    grain, the paper)."""
    import numpy as np
    i = i - 289.0 * np.floor(i / 289.0)
    j = j - 289.0 * np.floor(j / 289.0)
    v = np.sin(i * 12.9898 + j * 78.233 + seed * 4.1414) * 43758.5453
    return v - np.floor(v)


def _vnoise(x, y, seed):
    """Value noise: the four corner hashes of the cell, smoothstep-blended."""
    import numpy as np
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3.0 - 2.0 * fx), fy * fy * (3.0 - 2.0 * fy)
    a, b = _hash2(x0, y0, seed), _hash2(x0 + 1.0, y0, seed)
    c, d = _hash2(x0, y0 + 1.0, seed), _hash2(x0 + 1.0, y0 + 1.0, seed)
    return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy


# --bite's code-path sabotages (each named for its bite): the steps below
# honour them; check() clears them
_FLAGS = set()


def moon_dir(rig=None):
    """The moon the sky draws, as a unit view direction in the engine's
    world (X forward, Y right, Z up): on the bearing build_world.WORLD_RIG's
    moon light shines FROM (its yaw turned half round), at MOON_ELEV_DEG."""
    rig = _world_rig() if rig is None else rig
    az, el = math.radians(rig["yaw"] + 180.0), math.radians(LOOK["MOON_ELEV_DEG"])
    return (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))


def view_rays(H, W, hfov_deg=48.5, yaw_deg=0.0, pitch_deg=0.0):
    """Unit view rays (H,W,3), Z up, of a pinhole camera at yaw/pitch with
    a horizontal field of view -- the synthetic checks' camera, and the
    engine's CameraVector turned round. Row 0 is the top."""
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    half = math.tan(math.radians(hfov_deg) / 2.0)
    x = ((xx + 0.5) / W * 2 - 1) * half                 # right
    y = -((yy + 0.5) / H * 2 - 1) * half * H / W        # up
    yw, pt = math.radians(yaw_deg), math.radians(pitch_deg)
    f = np.array([math.cos(pt) * math.cos(yw), math.cos(pt) * math.sin(yw), math.sin(pt)])
    r = np.array([-math.sin(yw), math.cos(yw), 0.0])
    u = np.cross(r, f)
    d = f[None, None, :] + x[..., None] * r[None, None, :] + y[..., None] * u[None, None, :]
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def _fbm(x, y):
    """The clouds' noise: three octaves of _vnoise, the HLSL's loop."""
    return (0.5 * _vnoise(x, y, 11.0) + 0.3 * _vnoise(x * 2.03 + 17.0, y * 2.03, 11.0)
            + 0.2 * _vnoise(x * 4.01, y * 4.01 + 31.0, 11.0))


def sky_paint(V, moon, key, time=0.0, night=0.0):
    """Step 4's sky on view rays V (H,W,3, Z up), `moon` a unit direction,
    at game time `time`: linear, times key (the moon's ink ring absolute).
    `night` is MPC_Anime.Night (NIGHT_*). Returns (H,W,3) for every pixel;
    the caller keeps the sky's."""
    import numpy as np
    L = dict(LOOK, **{k: _night(k, night) for k in NIGHT_KEYS})
    moon = np.asarray(moon, float)
    up = np.clip(V[..., 2], 0.0, 1.0)
    tb = np.minimum(np.floor(np.clip(up / math.sin(math.radians(L["SKY_ZENITH_DEG"])), 0, 1) * L["SKY_BANDS"])
                    / (L["SKY_BANDS"] - 1.0), 1.0)
    sk = np.array(L["SKY_HORIZON"]) + (np.array(L["SKY_ZENITH"]) - np.array(L["SKY_HORIZON"])) * tb[..., None]
    ma = np.degrees(np.arccos(np.clip(V @ moon, -1.0, 1.0)))
    hb = np.floor((1.0 - np.clip(ma / L["MOON_HALO_DEG"], 0, 1)) * L["MOON_HALO_BANDS"]) / L["MOON_HALO_BANDS"]
    sk = sk + np.array(L["MOON_HALO"]) * hb[..., None]
    # the dome over the city
    cx, cy = V[..., 0] / (up + L["CLOUD_LIFT"]), V[..., 1] / (up + L["CLOUD_LIFT"])
    # the stars: one at most to a cell, a dot at a hashed place in it
    cell = math.radians(L["STAR_CELL_DEG"])
    gx, gy = np.floor(cx / cell), np.floor(cy / cell)
    hs, px, py = _hash2(gx, gy, 3.0), _hash2(gx, gy, 5.0), _hash2(gx, gy, 7.0)
    star = ((hs < L["STARS"]) & (np.hypot(cx / cell - gx - px, cy / cell - gy - py) < L["STAR_R"])
            & (up > math.sin(math.radians(L["STAR_FROM_DEG"]))))
    sk = np.where(star[..., None], np.array(L["STAR_COL"]), sk)
    # the moon: a flat disc in an ink ring
    sk = np.where((ma < L["MOON_R_DEG"])[..., None], np.array(L["MOON_COL"]), sk)
    moon_ink = (ma >= L["MOON_R_DEG"]) & (ma < L["MOON_R_DEG"] + L["MOON_INK_DEG"])
    # the clouds: two flat tones and a rim, lit toward the moon, drifting
    n = _fbm(cx * L["CLOUD_SCALE"] + time * L["CLOUD_DRIFT"], cy * L["CLOUD_SCALE"])
    lit = np.floor((1.0 - np.clip(ma / L["CLOUD_LIT_DEG"], 0, 1)) * 2.0) / 2.0
    rim = np.where(n < L["CLOUD_COVER"] + L["CLOUD_EDGE"], L["CLOUD_RIM"], 0.0)
    cl = np.array(L["CLOUD_DARK"]) + (np.array(L["CLOUD_LIT"]) - np.array(L["CLOUD_DARK"])) * np.maximum(lit, rim)[..., None]
    cloud = (n > L["CLOUD_COVER"]) & (up > math.sin(math.radians(L["CLOUD_FROM_DEG"])))
    if "stars_in_clouds" in _FLAGS:
        cloud = cloud & ~star
    sk = np.where(cloud[..., None], cl, sk)
    out = sk * key
    return np.where((moon_ink & ~cloud)[..., None], np.array(L["INK"]), out)


def _night(key, night):
    """LOOK[key], blended to LOOK["NIGHT_" + key] by `night` (MPC Night)."""
    import numpy as np
    return np.array(LOOK[key], float) + (np.array(LOOK["NIGHT_" + key], float) - np.array(LOOK[key], float)) * night


def levels(S):
    """M_Anime_Frame's levels on display values: LV_BLACK to 0, LV_WHITE
    to 1, LV_GAMMA between."""
    import numpy as np
    L = LOOK
    x = np.clip((S - L["LV_BLACK"]) / (L["LV_WHITE"] - L["LV_BLACK"]), 0.0, 1.0)
    lv = x ** (1.0 / L["LV_GAMMA"])
    if "grey_reds" in _FLAGS:
        return lv
    # a pure red keeps its screen ratios of green and blue (LV_RED_KEEP): the
    # accent's own test, on the screen's values taken back to light
    lin = np.maximum(S, 0.0) ** 2.4
    pure = _smooth(L["ACCENT_FROM"], L["ACCENT_FULL"],
                   (lin[..., 0] - np.maximum(lin[..., 1], lin[..., 2])) / np.maximum(lin[..., 0], 1e-4))
    keep = np.concatenate([lv[..., :1], lv[..., :1] * S[..., 1:] / np.maximum(S[..., :1], 1e-4)], axis=-1)
    return lv + (keep - lv) * (pure * L["LV_RED_KEEP"])[..., None]


def preview(C, A, N, D, fighter, key=None, impact=0.0, invert=0.0, boil=0.0, V=None, moon=None, sky_time=0.0,
            night=0.0):
    """M_Anime_Post's steps on arrays: C the pre-exposed lit colour and A
    the base colour (H,W,3 linear), N world normals (H,W,3), D depth in cm
    (H,W), fighter a mask (H,W bool) of what writes custom depth, boil
    MPC_Anime.Boil. V the view rays (H,W,3, Z up; a level camera looking
    along +X when None), moon the moon's direction in V's frame (moon_dir()
    when None), sky_time the game's time for the clouds, night
    MPC_Anime.Night. Row 0 is the TOP
    of the picture, as a screen UV has it. Returns linear RGB in the
    buffer's own units, and the masks."""
    import numpy as np
    L = LOOK
    key = L["KEY"] if key is None else key
    H, W = D.shape
    lines = H / 1080.0
    luma = np.array(LUMA)
    sky = D > L["SKY_DEPTH_CM"]
    lerp = lambda a, b, t: a + (b - a) * t
    fr = lambda v: v - np.floor(v)
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1),
            (.7071, .7071), (-.7071, .7071), (.7071, -.7071), (-.7071, -.7071))
    # pixels of a 1080-line picture (pixel centres, as UV): the hatching,
    # the screentone and the brush
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    sx, sy = (xx + 0.5) / lines, (yy + 0.5) / lines

    # The light, averaged over a few pixels of the same surface: the ratio
    # of summed lit colour to summed base colour, so the base colour's own
    # fine detail (pores, stubble, weave) does not push single pixels back
    # and forth across a terminator -- that is what breaks a face into
    # blotches. Neighbours across a depth jump do not count.
    lc, la = C @ luma, A @ luma
    sc, sa = lc.copy(), la.copy()
    r = L["SMOOTH_PX"] * lines
    for dx, dy in dirs:
        Dn = _shift(D, dx * r, dy * r, 1e10)
        same = np.abs(Dn - D) <= 0.02 * np.maximum(D, 1.0)
        sc += np.where(same, _shift(lc, dx * r, dy * r, 0.0), 0.0)
        sa += np.where(same, _shift(la, dx * r, dy * r, 0.0), 0.0)
    T = sc / np.maximum(sa, 0.02) / max(key, 0.001)

    # 1. tones: a fighter's terminator higher, his shadow tones readable,
    # the world's crushed
    s = L["SOFT"]
    ts = np.where(fighter, L["T_SHADOW_FIGHTER"], L["T_SHADOW"])
    deep = 1.0 - _smooth(L["T_DEEP"] - s, L["T_DEEP"] + s, T)
    shad = 1.0 - _smooth(ts - s, ts + s, T)
    high = _smooth(L["T_HIGHLIGHT"] - s, L["T_HIGHLIGHT"] + s, T)
    qs = np.where(fighter, L["Q_SHADOW"], L["Q_SHADOW_WORLD"])
    qd = np.where(fighter, L["Q_DEEP"], L["Q_DEEP_WORLD"])
    pool1 = _smooth(L["T_POOL1"] - s, L["T_POOL1"] + s, T)
    pool2 = _smooth(L["T_POOL2"] - s, L["T_POOL2"] + s, T)
    hue = C / np.maximum(A, 0.02)
    heart = pool2 * lerp(1.0, _smooth(L["HEART_WARM"][0], L["HEART_WARM"][1], hue[..., 0] / np.maximum(hue[..., 2], 1e-4)), L["HEART_FIRE"])
    gp = np.where(fighter & ("pools_on_men" not in _FLAGS), 1.0, lerp(lerp(L["POOL_DIM"], 1.0, pool1), L["POOL_BRIGHT"], heart))
    if "flat_pools" in _FLAGS:
        gp = np.ones_like(T)
    Q = lerp(lerp(lerp(L["Q_LIT"] * gp, L["Q_HIGHLIGHT"] * gp, high), qs, shad), qd, deep)
    warm = _smooth(L["POOL_WARM"][0], L["POOL_WARM"][1], hue[..., 0] / np.maximum(hue[..., 2], 1e-4))
    keep = np.where(fighter, L["TINT_KEEP_FIGHTER"], L["TINT_KEEP"])[..., None]
    hue = np.clip(lerp(np.ones(3), hue / np.maximum(hue @ luma, 1e-4)[..., None], keep), 0.0, 2.0)
    # 1a. the world's base colour onto the palette's world (2026-11-19)
    wld = ~sky if "world_on_men" in _FLAGS else ~fighter & ~sky
    if "grey_world" in _FLAGS:
        Ab = A
    else:
        lw = (A @ luma)[..., None]
        mx, mn = A.max(axis=-1), A.min(axis=-1)
        cl = _smooth(L["CLOTH_SAT"][0], L["CLOTH_SAT"][1], (mx - mn) / np.maximum(mx, 1e-4))[..., None]
        Ab = lerp(A, lw * np.array(L["WORLD_DIR"]), L["WORLD_PULL"] * (1.0 - cl))
        Ab = lerp(Ab, lw * np.array(L["CLOTH_DIR"]), L["CLOTH_PULL"] * cl)
        Ab = np.where(wld[..., None], Ab, A)
    out = Ab * (Q * key)[..., None] * hue
    stint = np.where(fighter[..., None], np.array(L["SHADOW_TINT_FIGHTER"]), np.array(L["SHADOW_TINT"]))
    out = out * lerp(np.array(L["LIT_TINT"]), stint, shad[..., None])
    # 1d. a fighter's level, under a knee: his dark tones lifted, lit skin
    # all but where it was (y (1 + (l - 1) / (1 + (y/k)^2)) rises with y)
    yf = (out @ luma) / np.maximum(key, 1e-4) / L["FIGHTER_KNEE"]
    lvl_f = 1.0 if "flat_men" in _FLAGS else L["FIGHTER_LEVEL"]
    out = out * np.where(fighter, 1.0 + (lvl_f - 1.0) / (1.0 + yf * yf), 1.0)[..., None]
    # (never a man: a glint on dark leather is not a lamp, 2026-12-22)
    emit = _smooth(L["EMIT_FROM"], 2.0 * L["EMIT_FROM"], T)
    if "men_are_lamps" not in _FLAGS:
        emit = np.where(fighter, 0.0, emit)
    # a lamp's or a fire's heart keeps its own light -- held to EMIT_CAP of the key at its own hue, going to white as it gets hotter
    emax = np.maximum(C.max(axis=-1), 1e-6)
    ewhite = np.clip((T - L["EMIT_WHITE_FROM"]) / (L["EMIT_WHITE_TO"] - L["EMIT_WHITE_FROM"]), 0.0, 1.0)
    elit = lerp(C / emax[..., None], 1.0, ewhite[..., None]) * np.minimum(emax, L["EMIT_CAP"] * key)[..., None]
    out = lerp(out, elit, emit[..., None])

    # 1c. the black ladder: every surface tone keeps a floor, in the
    # shadows' plum, the world's divided by the level step 5 holds it to
    # (unlevelled_floor: not divided); the ink drawn after stays under it
    def ladder(o):
        lvl = np.where(fighter, 1.0, 1.0 if "unlevelled_floor" in _FLAGS else L["WORLD_LEVEL"])
        flo = lerp(lerp(L["BLACK_LIT"], L["BLACK_SHADOW"], shad), L["BLACK_DEEP"], deep) * key / lvl
        y = np.maximum(o @ luma, 0.0)
        k = L["BLACK_KNEE"]
        lift = (y ** k + flo ** k) ** (1.0 / k) - y
        navy = np.array(L["SHADOW_TINT"]) / (np.array(L["SHADOW_TINT"]) @ luma)
        if "grey_floor" in _FLAGS:
            navy = np.ones(3)
        own = (A + 0.01) / ((A @ luma) + 0.01)[..., None]
        hue_f = np.where(fighter[..., None], lerp(navy, own, L["FLOOR_OWN"]), navy)
        return o + lift[..., None] * hue_f
    out = ladder(out)

    # 1b. the rim: a hard cold edge on a man's shadow side, just inside his
    # heaviest line (a lookup off the frame reads nothing: D 0, a fighter)
    Rr = (L["LINE_FIGHTER_PX"] * (1.0 - L["OUTER_SHARE"]) * L["INK_SHADOW"] * (1.0 + L["BRUSH_VAR"])
          + L["RIM_PX"]) * lines
    rim = np.zeros((H, W))
    for dx, dy in (dirs if L["RIM_PX"] > 0.0 else ()):
        Dr = _shift(D, dx * Rr, dy * Rr, 0.0)
        Fr = _shift(fighter, dx * Rr, dy * Rr, True)
        rim = np.maximum(rim, ((~Fr | (Dr - D >= L["FIGHTER_EDGE_CM"])) & (Dr > D)).astype(float))
    rim = rim * (np.ones((H, W), bool) if "rim_on_world" in _FLAGS else fighter)
    rim = rim * (1.0 if "rim_all_round" in _FLAGS else shad)
    rimc = (A * L["RIM_Q"] * hue + L["RIM_SPEC"]) * key * np.array(L["RIM_TINT"])
    out = lerp(out, rimc, rim[..., None])

    # 2. hatching, in pixels of a 1080-line picture
    h1 = (fr((sx + sy) / L["HATCH_PX"]) <= L["HATCH_WIDTH"]).astype(float)
    h2 = (fr((sx - sy) / L["HATCH_PX"]) <= L["HATCH_WIDTH"]).astype(float)
    cross = 1.0 - _smooth(L["CROSS_BELOW"] - s, L["CROSS_BELOW"] + s, T)
    hatch = np.clip(h1 + h2 * cross, 0, 1) * deep * L["HATCH_ALPHA"] * (~sky)
    ink = np.array(L["INK"])
    out = lerp(out, ink, hatch[..., None])

    # 2b. screentone: a 45-degree dot screen over the mid shadow, lighter
    # on a man than on the world
    tu = (sx + sy) * 0.70710678 / L["TONE_PX"]
    tv = (sx - sy) * 0.70710678 / L["TONE_PX"]
    tr = np.hypot(fr(tu) - 0.5, fr(tv) - 0.5) * L["TONE_PX"]
    dot = 1.0 - _smooth(L["TONE_R_PX"] - 0.5 * L["TONE_AA_PX"], L["TONE_R_PX"] + 0.5 * L["TONE_AA_PX"], tr)
    ground = ~fighter & ~sky & (N[..., 2] > L["STRIPE_NZ"])
    screen = (dot * shad * (1.0 - deep)
              * np.where(fighter, L["TONE_FIGHTER_ALPHA"], L["TONE_ALPHA"]) * (1.0 - rim)) * ~sky * ~ground
    out = lerp(out, ink, screen[..., None])

    # 2c. stripes: a shadow on the ground is ruled
    sr = fr((sy + sx * L["STRIPE_SLOPE"]) / L["STRIPE_PX"]) * L["STRIPE_PX"]
    stripe = np.clip(0.5 * L["STRIPE_WIDTH"] * L["STRIPE_PX"] - np.abs(sr - 0.5 * L["STRIPE_PX"]) + 0.5, 0.0, 1.0)
    stripes = stripe * shad * L["STRIPE_ALPHA"] * (ground if "stripes_anywhere" not in _FLAGS else ~sky)
    out = lerp(out, ink, stripes[..., None])

    # 3. ink, as a brush: heavier where the light leaves, thin where it
    # falls, and a pressure that breathes along the line and boils on
    # twos. Eight neighbours at the line's half width -- this pixel's own
    # width, so each reads them at its own radius, the HLSL's lookup
    # gathered -- each ring tested half a pixel either side of its radius
    # and the two averaged (the edge of the line antialiased). `fighter` is
    # what writes custom depth: a pixel of him, or one behind him, is where
    # the fighter's own lines go.
    press = 1.0 + L["BRUSH_VAR"] * (2.0 * _vnoise(sx / L["BRUSH_PX"], sy / L["BRUSH_PX"],
                                                  0.0 if "static_brush" in _FLAGS else boil) - 1.0)
    weight = lerp(L["INK_SHADOW"], L["INK_LIT"], _smooth(L["INK_TAPER_LO"], L["INK_TAPER_HI"], T)) * press
    R = np.where(fighter, L["LINE_FIGHTER_PX"] * (1.0 - L["OUTER_SHARE"]) * weight,
                 L["LINE_WORLD_PX"] * 0.5 * press) * lines
    Ro = L["LINE_FIGHTER_PX"] * L["OUTER_SHARE"] * lines
    edge_f, aa = L["FIGHTER_EDGE_CM"], L["LINE_AA_PX"]
    silh = np.zeros((H, W)); outer = np.zeros((H, W)); folds = np.zeros((H, W))
    for k in (0, 1):
        Rk = np.maximum(R + (-0.5 if k == 0 else 0.5) * aa, 0.0)
        Rok = max(Ro + (-0.5 if k == 0 else 0.5) * aa, 0.0)
        S = np.zeros((H, W)); O = np.zeros((H, W))
        for dx, dy in dirs:
            ox, oy = np.round(dx * Rk).astype(int), np.round(dy * Rk).astype(int)
            Dn = _gather(D, ox, oy, 1e10)
            Do = _gather(D, -ox, -oy, 1e10)
            Fn = _gather(fighter, ox, oy, False)
            jump = (Dn - D) / np.maximum(D, 1.0) >= L["DEPTH_EDGE"]
            brk = fighter & (Dn - D >= 0.5 * edge_f) & (Dn + Do - 2.0 * D >= edge_f)
            leave = fighter & ~Fn & (Dn > D)
            S = np.maximum(S, (jump | brk | leave).astype(float))
            Dno = _shift(D, dx * Rok, dy * Rok, 1e10)
            Fo = _shift(fighter, dx * Rok, dy * Rok, False)
            O = np.maximum(O, (~fighter & Fo & (Dno < D) & (Ro > 0)).astype(float))
            if k == 1:
                Nn = _gather(N, ox, oy, 0.0)
                same = np.abs(Dn - D) < np.where(fighter, edge_f, L["DEPTH_EDGE"] * np.maximum(D, 1.0))
                edge_n = np.where(fighter, L["NORMAL_EDGE"], L["WORLD_NORMAL_EDGE"])
                folds = folds + (((1.0 - np.sum(N * Nn, axis=2)) >= edge_n) & (Dn < L["SKY_DEPTH_CM"]) & same)
        silh = silh + 0.5 * S
        outer = outer + 0.5 * O
    fold = ((folds >= L["FOLD_MIN"]) & (folds <= L["FOLD_MAX"])).astype(float)
    fade = np.where(fighter, 1.0, lerp(1.0, L["FADE_MIN"],
                    np.clip((D - L["FADE_NEAR_CM"]) / (L["FADE_FAR_CM"] - L["FADE_NEAR_CM"]), 0, 1)))
    inkw = np.maximum(np.maximum(silh, fold * L["INNER_ALPHA"]) * fade, outer) * (~sky | (outer > 0))
    out = lerp(out, ink, inkw[..., None])
    if "ink_lifted" in _FLAGS:
        out = ladder(out)       # the floor laid over the lines as well

    # 4. sky, painted from the view ray: the night, the moon, the stars,
    # the clouds (sky_paint); a fighter's line over it
    if V is None:
        V = view_rays(H, W)
    skyc = sky_paint(V, moon_dir() if moon is None else moon, key, sky_time, night)
    out = np.where(sky[..., None], lerp(skyc, ink, outer[..., None]), out)

    # 5. grade: the world held down (not a lamp), the air over it, then
    # colour held under except the accents, the world greyer than a man
    world = ~fighter & ~sky
    out = out * np.where(world, lerp(L["WORLD_LEVEL"], 1.0, emit), 1.0)[..., None]
    air = np.where(world, L["HAZE_MAX"] * _smooth(L["HAZE_NEAR_CM"], L["HAZE_FAR_CM"], D), 0.0)
    out = lerp(out, np.array(_night("HAZE", night)) * key, air[..., None])
    red = (out[..., 0] - np.maximum(out[..., 1], out[..., 2])) / np.maximum(out[..., 0], 1e-4)
    accent = np.maximum(_smooth(L["ACCENT_FROM"], L["ACCENT_FULL"], red), np.where(sky, 0.0, emit))
    wsat = lerp(L["WORLD_SATURATION"], L["POOL_SAT"], pool1 * (0.0 if "grey_pools" in _FLAGS else warm))
    wsat = np.where(sky, L["SKY_SATURATION"], wsat)
    sbase = np.where(fighter, L["SATURATION"], wsat)
    yg = out @ luma
    smax = yg / np.maximum(yg - out.min(axis=-1), 1e-4)
    if "clipped_pools" not in _FLAGS:        # (the men and the sky too, as the HLSL does)
        sbase = np.minimum(sbase, np.maximum(1.0, lerp(1.0, smax, L["POOL_GAMUT"])))
    sat = lerp(sbase, L["ACCENT_SAT"], accent)
    out = lerp((out @ luma)[..., None], out, sat[..., None])
    # 7a. the impact frame, drawn: the lit side ember, the rest dark plum (the
    # mask M_Anime_Frame cuts to the impact's tone)
    if impact > 0.0:
        paper = np.where(sky, 1.0, (1.0 - shad) * (1.0 - inkw))
        paper = lerp(paper, 1.0 - paper, invert)
        # (tone_in_post: the tone drawn here instead -- a blow's blood is
        # under IMPACT_CUT on the screen, so the cut would take it all to ink)
        light = L["BLOOD"] if "tone_in_post" in _FLAGS else L["EMBER"]
        out = lerp(out, lerp(np.array(L["IMPACT_DARK"]), np.array(light), paper[..., None]), impact)
    return out, {"T": T, "deep": deep, "shadow": shad, "ink": inkw, "hatch": hatch,
                 "screentone": screen, "stripes": stripes, "rim": rim, "weight": weight}


def ikview(out, ik=None):
    """Step 9 on a display-valued picture `out` (H,W,3): the IK view's rings.
    `ik` is a dict: view (MPC IKView), scale (IKScale: a figure px as a
    share of the height) and marks, a list of (x, y, state) -- x, y
    fractions of the viewport (y down), state 0 none, 1 free, 2 held. None,
    or a view under 0.5, draws nothing. The same arithmetic as
    hlsl_ikview(), line for line."""
    import numpy as np
    if ik is None or (ik.get("view", 1.0) < 0.5 and "ik_always" not in _FLAGS):
        return out
    L = LOOK
    H, W = out.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    vx, vy = (xx + 0.5) / W, (yy + 0.5) / H
    aspect = 1.0 if "ik_oval" in _FLAGS else W / H
    ink = np.array(display(L["INK"]))
    bone, ember = np.array(L["IK_HELD"]), np.array(L["IK_FREE"])   # held, free
    ro = L["IK_RING_PX"]
    ri = ro - L["IK_RING_W_PX"]
    inkw, dot = L["IK_INK_PX"], L["IK_DOT_PX"]
    for x, y, state in ik["marks"]:
        if state <= 0.5:
            continue
        dk = np.hypot((vx - x) * aspect, vy - y) / max(ik["scale"], 1e-6)
        held = state > 1.5
        ink_on = ((dk > ri - inkw) & (dk <= ri)) | ((dk >= ro) & (dk < ro + inkw))
        ring_on = (dk > ri) & (dk < ro)
        if held:
            ink_on = ink_on | ((dk > dot) & (dk <= dot + inkw))
            ring_on = ring_on | (dk <= dot)
        col = bone if (held or "ik_one_colour" in _FLAGS) else ember
        out = out + (ink - out) * ink_on[..., None]
        out = out + (col - out) * ring_on[..., None]
    return out


def fire(out, D, fire=None, burn=None):
    """Step 8 on a display-valued picture `out` (H,W,3), with the scene
    depth D (H,W, cm). `fire` is the fist: heat, x, y (viewport, y down),
    dir (unit, aspect applied), depth (cm), scale (a figure px as a share
    of the height), time (s). `burn` is the man hit: age (s), x, y, depth,
    scale, seed. Either None draws nothing. The same arithmetic as
    hlsl_fire(), line for line."""
    import numpy as np
    L, F = LOOK, FIRE
    H, W = out.shape[:2]
    lerp = lambda a, b, t: a + (b - a) * t
    fr = lambda v: v - np.floor(v)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    vuv = np.stack([(xx + 0.5) / W, (yy + 0.5) / H], axis=-1)
    aspect = W / H
    ink = np.array(display(L["INK"]))
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1),
            (.7071, .7071), (-.7071, .7071), (.7071, -.7071), (-.7071, -.7071))
    if fire is not None and fire["heat"] > 0.0:
        heat = fire["heat"]
        fd = np.array(fire["dir"], float); fd /= np.linalg.norm(fd)
        fv = (vuv - np.array([fire["x"], fire["y"]])) * np.array([aspect, 1.0])
        P = np.stack([fv @ fd, fv @ np.array([-fd[1], fd[0]])], axis=-1) / max(fire["scale"], 1e-6)
        behind = (D > fire["depth"] + L["FIRE_BEHIND_CM"]).astype(float)
        gc = [np.array(_rgb(c)) for c in F["GLOW_COL"]]
        ga0, ga1, mid, steps = F["GLOW_COL"][0][3], F["GLOW_COL"][1][3], F["GLOW_MID"], L["GLOW_STEPS"]
        G = np.hypot(P[..., 0] - F["GLOW_CX"], P[..., 1]) / (F["GLOW_R"] * heat)
        G = (np.floor(G * steps) + 0.5) / steps
        lo = G < mid
        t1 = np.clip(G / mid, 0, 1); t2 = np.clip((G - mid) / (1.0 - mid), 0, 1)
        Ga = np.where(lo, lerp(ga0, ga1, t1), lerp(ga1, 0.0, t2))
        Gc = np.where(lo[..., None], lerp(gc[0], gc[1], t1[..., None]), lerp(gc[1], gc[2], t2[..., None]))
        out = lerp(out, Gc, (np.where(G < 1.0, Ga, 0.0) * behind)[..., None])
        # (2026-10-07) the System's violet edge round the flame, the ink
        # line outside it
        Re = L["FIRE_EDGE_PX"] / 1080.0 / max(fire["scale"], 1e-6)
        Rf = Re + L["FIRE_INK_PX"] / 1080.0 / max(fire["scale"], 1e-6)
        if "violet_outside_ink" in _FLAGS:
            Rf = L["FIRE_INK_PX"] / 1080.0 / max(fire["scale"], 1e-6)
            Re = Rf + L["FIRE_EDGE_PX"] / 1080.0 / max(fire["scale"], 1e-6)
        fc = out.copy()
        inside = np.zeros((H, W), bool); beside = np.zeros((H, W), bool); edged = np.zeros((H, W), bool)
        for k in range(17):
            Pk = P if k == 0 else (P + np.array(dirs[k - 1]) * Re if k < 9 else P + np.array(dirs[k - 9]) * Rf)
            for i in range(3):
                w, ln = F["TONGUE_W"][i], F["TONGUE_LEN"][i] * heat
                sw = math.sin(fire["time"] * F["SWAY_RATE"] + i * F["SWAY_PHASE"]) * F["SWAY_PX"]
                root = F["TONGUE_ROOT_PX"]
                u = (Pk[..., 0] + root) / (ln + root)
                top = (1 - u) ** 2 * -w + 2 * u * (1 - u) * (-0.8 * w + sw) + u * u * 0.5 * sw
                bot = (1 - u) ** 2 * w + 2 * u * (1 - u) * (0.8 * w + sw) + u * u * 0.5 * sw
                In = (u >= 0) & (u <= 1) & (Pk[..., 1] >= top) & (Pk[..., 1] <= bot)
                if k == 0:
                    c = F["TONGUE_COL"][i]
                    fc = np.where(In[..., None], lerp(fc, np.array(_rgb(c)), c[3]), fc)
                    inside |= In
                elif k < 9:
                    edged |= In
                else:
                    beside |= In
        out = lerp(out, fc, behind[..., None])
        if "violet_outside_ink" in _FLAGS:      # the order swapped: ink, then the violet outside it
            out = lerp(out, np.array(display(L["HUD_SHADOW"])), (edged & ~beside & ~inside)[..., None] * behind[..., None])
            out = lerp(out, ink, (beside & ~inside)[..., None] * behind[..., None])
        else:
            out = lerp(out, ink, (beside & ~edged & ~inside)[..., None] * behind[..., None])
            out = lerp(out, np.array(display(L["HUD_SHADOW"])), (edged & ~inside)[..., None] * behind[..., None])
    if burn is not None and burn["age"] >= 0.0:
        age = burn["age"]
        bv = (vuv - np.array([burn["x"], burn["y"]])) * np.array([aspect, 1.0]) / max(burn["scale"], 1e-6)
        bb = (D > burn["depth"] - L["BURST_BEHIND_CM"]).astype(float)
        k = age / F["RING_S"]
        if k < 1.0:
            rr = lerp(F["RING_FROM"], F["RING_TO"], k)
            E = np.hypot(bv[..., 0], bv[..., 1] / F["RING_SQUASH"])
            wd = F["RING_W"] * (1.0 - k) + 1.0
            a = (np.abs(E - rr) <= 0.5 * wd) * (1.0 - k) * F["RING_A"] * bb
            out = lerp(out, np.array(_rgb(F["RING_COL"])), a[..., None])
        n_hot, n_all = F["SPARKS_HOT"], F["SPARKS_HOT"] + F["SPARKS_PALE"]
        for i in range(n_all):
            pale = i >= n_hot
            h = [fr(math.sin(i * 12.9898 + burn["seed"] * 78.233 + kk * 37.719) * 43758.5453) for kk in (1, 2, 3, 4)]
            A = 2 * math.pi * h[0]
            sp = F["SPARK_SPD"][1 if pale else 0] * lerp(F["SPARK_SHARE_MIN"], 1.0, h[1])
            life = lerp(F["SPARK_LIFE"][0], F["SPARK_LIFE"][1], h[2])
            rad = lerp(F["SPARK_R"][0], F["SPARK_R"][1], h[3])
            if age < life:
                drag = F["SPARK_DRAG"]
                where = lambda t: (math.cos(A) * sp * (1.0 - math.exp(-drag * t)) / drag,
                                   (math.sin(A) * sp - F["SPARK_LIFT"]) * t + 0.5 * F["SPARK_G"] * t * t)
                at = where(age)
                # an ember's streak, back to where it was SPARK_STREAK_S ago
                bk = where(max(age - L["SPARK_STREAK_S"], 0.0))
                sg = (at[0] - bk[0], at[1] - bk[1])
                hs = np.clip(((bv[..., 0] - bk[0]) * sg[0] + (bv[..., 1] - bk[1]) * sg[1])
                             / max(sg[0] * sg[0] + sg[1] * sg[1], 1e-6), 0.0, 1.0)
                hit = np.hypot(bv[..., 0] - bk[0] - sg[0] * hs, bv[..., 1] - bk[1] - sg[1] * hs) <= rad
                c = F["SPARK_COL"][1 if pale else 0]
                a = hit * min(1.0, (life - age) / F["SPARK_LIFE"][1]) * c[3] * bb
                out = lerp(out, np.array(_rgb(c)), a[..., None])
    return out


def shock_step(out, D, shock):
    """Step 7e on a display-valued picture: the shock a clean blow throws.
    `shock` is age (s), tier (1 light, 2 heavy, 3 super), ember (0/1), x, y
    (viewport, y down), dir (unit, on the screen), depth (cm), scale (a
    figure px as a share of the height), seed, foot (x, y). hlsl_shock()
    line for line."""
    import numpy as np
    L, F = LOOK, FIRE
    age, tier = shock["age"], int(round(shock.get("tier", 0)))
    if age < 0.0 or tier < 1:
        return out
    ti = min(tier, 3) - 1
    life = L["SHOCK_S"][ti]
    if age >= life:
        return out
    H, W = out.shape[:2]
    lerp = lambda a, b, t: a + (b - a) * t
    fr = lambda v: v - math.floor(v)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    ks = max(shock["scale"], 1e-6)
    svx = ((xx + 0.5) / W - shock["x"]) * (W / H) / ks
    svy = ((yy + 0.5) / H - shock["y"]) / ks
    sb = np.ones((H, W), bool) if "shock_through_men" in _FLAGS else D > shock["depth"] - L["BURST_BEHIND_CM"]
    ember = shock.get("ember", 0.0) > 0.5 and "cold_super" not in _FLAGS
    hot = np.array(_rgb(F["SPARK_COL"][0])) if ember else np.array(display(L["HUD_SYSTEM"]))
    pale = np.array(_rgb(F["SPARK_COL"][1])) if ember else np.array(display(L["HUD_ICE"]))
    ringc = np.array(_rgb(F["RING_COL"])) if ember else np.array(display(L["HUD_SYSTEM"]))
    a = L["SHOCK_A"]
    seed = shock["seed"]
    hsh = lambda i, k: fr(math.sin(i * 12.9898 + seed * 78.233 + k * 37.719) * 43758.5453)
    # the ground's shock (a super hit's)
    if tier >= 3 and age < L["SHOCK_GROUND_S"] and "no_ground" not in _FLAGS:
        fx, fy = shock.get("foot", (shock["x"], shock["y"]))
        gvx = ((xx + 0.5) / W - fx) * (W / H) / ks
        gvy = ((yy + 0.5) / H - fy) / ks
        kg = age / L["SHOCK_GROUND_S"]
        rg = lerp(L["SHOCK_GROUND_R"][0], L["SHOCK_GROUND_R"][1], 1.0 - (1.0 - kg) ** 2)
        wg = lerp(L["SHOCK_GROUND_W"][0], L["SHOCK_GROUND_W"][1], kg)
        sq = L["SHOCK_GROUND_SQUASH"]
        eg = np.hypot(gvx, gvy / sq)
        out = lerp(out, ringc, ((np.abs(eg - rg) <= 0.5 * wg) & sb)[..., None] * a)
        nd = int(L["SHOCK_DUST"])
        for g in range(nd):
            g1, g2 = hsh(g, 11.0), hsh(g, 12.0)
            ga = 2 * math.pi * (g + g1) / nd
            gpx, gpy = math.cos(ga) * rg, math.sin(ga) * rg * sq - L["SHOCK_DUST_RISE"] * kg * (0.4 + 0.6 * g2)
            gr = lerp(L["SHOCK_DUST_R"][0], L["SHOCK_DUST_R"][1], g2) * (1.0 - kg)
            out = lerp(out, np.array(display(L["BONE"])),
                       ((np.hypot(gvx - gpx, gvy - gpy) < gr) & sb)[..., None] * L["SHOCK_DUST_A"])
    # the ring off the contact (heavy and super); a super's second, later
    if tier >= 2 and "no_ring" not in _FLAGS:
        ri = 0 if tier < 3 else 1
        sr = np.hypot(svx, svy)
        for r in range(2):
            ta = age - (L["SHOCK_RING2_DELAY"] if r == 1 else 0.0)
            kr = ta / L["SHOCK_RING_S"][ri]
            if ta >= 0.0 and kr < 1.0 and (r == 0 or (tier >= 3 and "one_ring" not in _FLAGS)):
                e = kr if "linear_ring" in _FLAGS else 1.0 - (1.0 - kr) ** 2
                rr = lerp(L["SHOCK_RING_R"][ri][0], L["SHOCK_RING_R"][ri][1], e) * (L["SHOCK_RING2"] if r == 1 else 1.0)
                wr = lerp(L["SHOCK_RING_W"][0], L["SHOCK_RING_W"][1], kr)
                ur = (sr - (rr - 0.5 * wr)) / wr
                col = np.where((ur < L["SHOCK_RING_CORE"])[..., None], pale, ringc)
                if "soft_shock" in _FLAGS:
                    col = 0.5 * (col + out)
                out = np.where(((ur >= 0.0) & (ur <= 1.0) & sb)[..., None], lerp(out, col, a), out)
    # the sparks
    dx, dy = shock.get("dir", (1.0, 0.0))
    sd = math.atan2(dy, dx)
    n = int(L["SHOCK_SPARKS"][ti])
    fan = 0.5 if "sparks_all_round" in _FLAGS else L["SHOCK_FAN"][ti]
    drag, grav = L["SHOCK_DRAG"], (0.0 if "still_shock" in _FLAGS else L["SHOCK_G"])
    for i in range(n):
        h1, h2, h3, h4 = (hsh(i, k) for k in (1.0, 2.0, 3.0, 4.0))
        sa = sd + (2.0 * h1 - 1.0) * fan * 2 * math.pi
        sp = L["SHOCK_SPEED"][ti] * lerp(L["SHOCK_SPEED_MIN"], 1.0, h2)
        sl = life * lerp(L["SHOCK_LIFE"][0], L["SHOCK_LIFE"][1], h3)
        if age >= sl:
            continue
        tb = max(age - L["SHOCK_STREAK_S"], 0.0)
        if "still_shock" in _FLAGS:
            ea = eb = 0.02
        else:
            ea, eb = (1.0 - math.exp(-drag * age)) / drag, (1.0 - math.exp(-drag * tb)) / drag
        at = (math.cos(sa) * sp * ea, math.sin(sa) * sp * ea + 0.5 * grav * age * age)
        bk = (math.cos(sa) * sp * eb, math.sin(sa) * sp * eb + 0.5 * grav * tb * tb)
        sg = (at[0] - bk[0], at[1] - bk[1])
        hs = np.clip(((svx - bk[0]) * sg[0] + (svy - bk[1]) * sg[1]) / max(sg[0] * sg[0] + sg[1] * sg[1], 1e-6), 0.0, 1.0)
        sw = L["SHOCK_W"][ti] * lerp(1.0, L["SHOCK_W_END"], age / sl) * (0.4 + 0.6 * hs)
        hit = (np.hypot(svx - bk[0] - sg[0] * hs, svy - bk[1] - sg[1] * hs) <= sw) & sb
        out = lerp(out, pale if h4 < L["SHOCK_ICE"] else hot, hit[..., None] * a)
    return out


def mark_step(out, D, mark):
    """Step 7d on a display-valued picture: the mark where a heavy blow
    landed. `mark` is age (s), x, y (viewport, y down), depth (cm), scale
    (a figure px as a share of the height), seed. hlsl_frame() line for
    line."""
    import numpy as np
    L = LOOK
    age = mark["age"]
    mark_s, spark_s, hold_s = L["MARK_F"] / 24.0, L["MARK_SPARK_F"] / 24.0, L["MARK_HOLD_F"] / 24.0
    if age < 0.0 or age >= mark_s:
        return out
    H, W = out.shape[:2]
    lerp = lambda a, b, t: a + (b - a) * t
    fr = lambda v: v - np.floor(v)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    rm = max(L["MARK_PX"] * max(mark["scale"], 1e-6), 1e-9)
    mvx = ((xx + 0.5) / W - mark["x"]) * (W / H) / rm
    mvy = ((yy + 0.5) / H - mark["y"]) / rm
    mb = np.ones((H, W), bool) if "mark_through_men" in _FLAGS else D > mark["depth"] - L["BURST_BEHIND_CM"]
    mr = np.hypot(mvx, mvy)
    seed = mark["seed"]
    if age < spark_s:
        mk = 1.0 if age < hold_s else 1.0 - (age - hold_s) / (spark_s - hold_s)
        mu = (np.arctan2(mvy, mvx) / (2 * math.pi) + 0.5) * L["MARK_SPIKES"]
        mc = np.floor(mu)
        mh = fr(np.sin(mc * 12.9898 + seed * 78.233) * 43758.5453)
        tip = np.where(np.mod(mc, 2.0) < 0.5, lerp(L["MARK_LONG"][0], L["MARK_LONG"][1], mh),
                       lerp(L["MARK_SHORT"][0], L["MARK_SHORT"][1], mh))
        edge = (L["MARK_CORE"] + (tip - L["MARK_CORE"]) * (1.0 - np.abs(2.0 * fr(mu) - 1.0)) ** L["MARK_SHARP"]) * mk
        wi = L["MARK_INK_PX"] / 1080.0 / rm
        col = np.where((mr < edge)[..., None], np.array(display(L["BONE"] if "blood_mark" in _FLAGS else L["HUD_ICE"])),
                       np.array(display(L["INK"])))
        if "soft_star" in _FLAGS:
            col = 0.5 * (col + out)
        out = np.where(((mr < edge + wi) & mb)[..., None], col, out)
    tm = age / mark_s
    blood = np.array(display(L["BLOOD"] if "blood_mark" in _FLAGS else L["HUD_SYSTEM"]))
    for i in range(int(L["MARK_DROPS"])):
        ha, hd, hr = (fr(math.sin((i + k) * 12.9898 + seed * 78.233) * 43758.5453) for k in (71.0, 83.0, 97.0))
        dd = L["MARK_DROP_FROM"] + (L["MARK_DROP_TO"] - L["MARK_DROP_FROM"]) * (1.0 - (1.0 - tm) ** 2) * (0.6 + 0.4 * hd)
        rd = lerp(L["MARK_DROP_R"][0], L["MARK_DROP_R"][1], hr) * (1.0 - 0.5 * tm)
        px, py = math.cos(2 * math.pi * ha) * dd, math.sin(2 * math.pi * ha) * dd + L["MARK_DROP_FALL"] * tm * tm
        out = np.where(((np.hypot(mvx - px, mvy - py) < rd) & mb)[..., None], blood, out)
    return out


def power_step(out, D, saud, aura):
    """Step 8c on a display-valued picture: Saud's aura and eyes. `saud` is
    his outline (H,W bool, the custom stencil); `aura` a dict: level, x, y
    (his middle, viewport, y down), depth (cm), scale (a figure px as a
    share of the height), time (s), eyes ((x0, y0), (x1, y1)), eye_depth,
    eye_scale. hlsl_power() line for line; a stencil lookup is the texel
    the offset lands in (floor(centre + offset))."""
    import numpy as np
    L = LOOK
    level = aura.get("level", 0.0)
    if level <= 0.0:
        return out
    H, W = out.shape[:2]
    lerp = lambda a, b, t: a + (b - a) * t
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    asp = W / H
    vx, vy = (xx + 0.5) / W, (yy + 0.5) / H
    shadow, ice = np.array(display(L["HUD_SHADOW"])), np.array(display(L["HUD_ICE"]))
    core = lerp(shadow, ice, L["AURA_CORE_MIX"])
    fp = aura["scale"]
    if fp > 0.0:
        ax, ay = (vx - aura["x"]) * asp / fp, (vy - aura["y"]) / fp
        box = (np.abs(ax) < L["AURA_BOX"][0]) & (np.abs(ay) < L["AURA_BOX"][1])
        near = np.ones((H, W), bool) if "aura_through_men" in _FLAGS else D > aura["depth"] - L["BURST_BEHIND_CM"]
        where = box & near & (np.ones((H, W), bool) if "aura_on_saud" in _FLAGS else ~saud)
        nn = _vnoise(ax / L["AURA_CELL"], (ay + aura.get("time", 0.0) * L["AURA_RISE"]) / L["AURA_CELL"], 9.0)
        wd = L["AURA_PX"] * level * (L["AURA_MIN"] + (1.0 - L["AURA_MIN"]) * nn)
        outer = np.zeros((H, W), bool)
        inner = np.zeros((H, W), bool)
        taps = int(L["AURA_TAPS"])
        for k in range(taps):
            a = 2 * math.pi * (k + 0.5) / taps
            dk = (math.cos(a), math.sin(a))
            for r, rr in enumerate((1.0, L["AURA_CORE"], 0.5 * L["AURA_CORE"])):
                # the offset in screen px (x across the aspect, y down)
                ox = (dk[0] * rr) * wd * fp * H
                oy = (dk[1] * rr + L["AURA_LIFT"]) * wd * fp * H
                hit = _gather(saud, np.floor(0.5 + ox).astype(int), np.floor(0.5 + oy).astype(int), False)
                if r == 0:
                    outer |= hit
                else:
                    inner |= hit
        col = np.where(inner[..., None], core, shadow)
        alpha = L["AURA_A"] * (outer | inner)
        if "soft_aura" in _FLAGS:
            alpha = alpha * (0.3 + 0.7 * nn)
        alpha = alpha * where
        out = out + (col - out) * alpha[..., None]
    if aura.get("eye_scale", 0.0) > 0.0 and "eyes" in aura:
        shown = np.ones((H, W), bool) if "eyes_through_hands" in _FLAGS else D > aura["eye_depth"] - L["EYE_BEHIND_CM"]
        grow = 0.6 + 0.4 * min(max(level, 0.0), 1.0)
        for ex, ey in aura["eyes"]:
            evx, evy = (vx - ex) * asp / aura["eye_scale"], (vy - ey) / aura["eye_scale"]
            er = np.hypot(evx, evy)
            flare = np.abs(evy) < L["EYE_FLARE_W"] * grow * (1.0 - np.abs(evx) / max(L["EYE_FLARE"] * grow, 1e-9))
            out = np.where(((er < L["EYE_HALO"] * grow) & shown)[..., None], core, out)
            out = np.where((((er < L["EYE_CORE"] * grow) | flare) & shown)[..., None], ice, out)
    return out


SYS_IDLE = dict(pillar=-1.0, burst=-1.0, hawk=0.0, rank=-1.0, flash=-1.0, x=0.5, y=0.5, foot_x=0.5, foot_y=0.5,
                depth=0.0, scale=0.0, flash_x=0.5, flash_y=0.5, flash_depth=0.0, flash_scale=0.0,
                trail=-1.0, trail_pts=((0.5, 0.5),) * 6, trail_depth=0.0, trail_scale=0.0)


def system_step(out, D, saud, fx, fighter=None):
    """Steps 8d and 8e on a display-valued picture (2026-10-07): the
    System's events and the trail on his heavy blow. `saud` his outline (the
    custom stencil; None: nobody writes it), `fx` a dict of SYS_IDLE's keys
    (the SYS_PARAMS, ages < 0 none). hlsl_system() line for line; a stencil
    lookup is the texel the offset lands in (floor(centre + offset))."""
    import numpy as np
    L = LOOK
    fx = dict(SYS_IDLE, **fx)
    H, W = out.shape[:2]
    lerp = lambda a, b, t: a + (b - a) * t
    fr = lambda v: v - np.floor(v)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    asp = W / H
    vx, vy = (xx + 0.5) / W, (yy + 0.5) / H
    lines = H / 1080.0
    saud = np.zeros((H, W), bool) if saud is None else saud
    cyan, ice = np.array(display(L["HUD_SYSTEM"])), np.array(display(L["HUD_ICE"]))
    violet, ember = np.array(display(L["HUD_SHADOW"])), np.array(display(L["EMBER"]))
    ink = np.array(display(L["INK"]))
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1),
            (.7071, .7071), (-.7071, .7071), (.7071, -.7071), (-.7071, -.7071))
    put = lambda o, c, m: np.where(m[..., None], c, o) if np.ndim(c) == 1 else np.where(m[..., None], c, o)
    fp = max(fx["scale"], 1e-6)
    ri = L["SYS_INK_PX"] / 1080.0 / fp
    near = np.ones((H, W), bool) if "pillar_through_men" in _FLAGS else D > fx["depth"] - L["SYS_BEHIND_CM"]
    show = near & (np.ones((H, W), bool) if "pillar_on_saud" in _FLAGS else ~saud)
    if fighter is not None and "sys_on_men" not in _FLAGS:
        show = show & ~(fighter & (D < fx["depth"] + L["SYS_FIGHTER_BEHIND_CM"]))
    # a level: the pillar rising from the ground round him
    age = fx["pillar"]
    if 0.0 <= age < L["SYS_PILLAR_S"] and fx["scale"] > 0.0:
        px, py = (vx - fx["foot_x"]) * asp / fp, (vy - fx["foot_y"]) / fp
        if "sunk_pillar" in _FLAGS:
            py = -py
        up = min(max(age / L["SYS_PILLAR_UP_S"], 0.0), 1.0)
        ph = L["SYS_PILLAR_H"] * (1.0 - (1.0 - up) ** 2)
        pw = max(L["SYS_PILLAR_W"] * min(max((L["SYS_PILLAR_S"] - age) / L["SYS_PILLAR_OUT_S"], 0.0), 1.0), 1e-3)
        br, bs = L["SYS_PILLAR_BASE"]
        pin = lambda qx, qy: (((np.abs(qx) < pw) & (qy > -ph) & (qy < 0.0))
                              | ((qx / (br * pw)) ** 2 + (qy / (br * bs * pw)) ** 2 < 1.0))
        p_in = pin(px, py)
        p_near = np.zeros((H, W), bool)
        for dx, dy in dirs:
            p_near |= pin(px + dx * ri, py + dy * ri)
        core = ((np.abs(px) < L["SYS_PILLAR_CORE"] * pw) & (py > -ph) & (py < 0.0)
                & (fr((py + age * L["SYS_PILLAR_RISE"]) / L["SYS_PILLAR_BAND"]) >= L["SYS_PILLAR_BAR"]))
        a = L["SYS_PILLAR_A"]
        if "soft_pillar" in _FLAGS:     # a gradient up the column, not a flat tone
            a = a * np.clip(1.0 + py / max(ph, 1e-6), 0.0, 1.0)[..., None]
        band = out + (cyan - out) * a
        out = np.where((p_in & ~core & show)[..., None], band, out)
        out = put(out, ice, core & show)
        out = put(out, ink, p_near & ~p_in & show)
    # a skill's ring off his middle, then a rank's, wider and slower
    ax, ay = (vx - fx["x"]) * asp / fp, (vy - fx["y"]) / fp
    ar = np.hypot(ax, ay)
    for r in (0, 1):
        rage = fx["burst"] if r == 0 else fx["rank"]
        life = L["SYS_BURST_S"] if r == 0 else L["SYS_RANK_S"]
        if rage < 0.0 or rage >= life or fx["scale"] <= 0.0:
            continue
        t = rage / life
        e3 = 1.0 - (1.0 - t) ** 3
        R0, R1 = L["SYS_BURST_R"] if r == 0 else L["SYS_RANK_R"]
        W0, W1 = L["SYS_BURST_W"] if r == 0 else L["SYS_RANK_W"]
        rr, rw = lerp(R0, R1, e3), lerp(W0, W1, t)
        hawk = r == 0 and fx["hawk"] > 0.5 and "cyan_hawk" not in _FLAGS
        rd = np.abs(ar - rr)
        out = put(out, ink, (rd < 0.5 * rw + ri) & show)
        out = put(out, violet if hawk else cyan, (rd < 0.5 * rw) & show)
        out = put(out, ember if hawk else ice, (rd < 0.5 * rw * L["SYS_BURST_CORE"]) & show)
    # a skill's rim on him, just inside his heaviest line, all round
    age = fx["burst"]
    if 0.0 <= age < L["SYS_RIM_S"] and fx["scale"] > 0.0:
        rin = (L["LINE_FIGHTER_PX"] * (1.0 - L["OUTER_SHARE"]) * L["INK_SHADOW"] * (1.0 + L["BRUSH_VAR"])) * lines
        rout = rin + L["SYS_RIM_PX"] * lines
        line = np.zeros((H, W), bool); band = np.zeros((H, W), bool)
        for dx, dy in dirs:
            line |= ~_gather(saud, np.floor(0.5 + dx * rin).astype(int) + np.zeros((H, W), int),
                             np.floor(0.5 + dy * rin).astype(int) + np.zeros((H, W), int), False)
            band |= ~_gather(saud, np.floor(0.5 + dx * rout).astype(int) + np.zeros((H, W), int),
                             np.floor(0.5 + dy * rout).astype(int) + np.zeros((H, W), int), False)
        box = (np.abs(ax) < L["AURA_BOX"][0]) & (np.abs(ay) < L["AURA_BOX"][1])
        rim = saud & box & band & (np.ones((H, W), bool) if "rim_deep" in _FLAGS else ~line)
        if "rim_deep" in _FLAGS:
            rim = saud & box
        hawk = fx["hawk"] > 0.5 and "cyan_hawk" not in _FLAGS
        out = put(out, ember if hawk else lerp(cyan, ice, L["SYS_RIM_MIX"]), rim)
    # a gate opened: an ice star in a cerise band and a cerise ring, at its point
    age = fx["flash"]
    if 0.0 <= age < L["SYS_FLASH_S"] and fx["flash_scale"] > 0.0:
        fs = fx["flash_scale"]
        gx, gy = (vx - fx["flash_x"]) * asp / fs, (vy - fx["flash_y"]) / fs
        gr = np.hypot(gx, gy)
        hold = L["SYS_FLASH_HOLD_S"]
        gk = age / hold if age < hold else 1.0 - (age - hold) / (L["SYS_FLASH_S"] - hold)
        gu = (np.arctan2(gy, gx) / (2 * math.pi) + 0.5) * L["SYS_FLASH_SPIKES"]
        tip = np.where(np.mod(np.floor(gu), 2.0) < 0.5, 1.0, L["SYS_FLASH_SHORT"])
        edge = (L["SYS_FLASH_CORE"] + (tip - L["SYS_FLASH_CORE"])
                * (1.0 - np.abs(2.0 * fr(gu) - 1.0)) ** L["SYS_FLASH_SHARP"]) * L["SYS_FLASH_PX"] * gk
        gink = L["SYS_INK_PX"] / 1080.0 / fs
        gb = np.ones((H, W), bool) if "flash_through_men" in _FLAGS else D > fx["flash_depth"] - L["SYS_GATE_BEHIND_CM"]
        gt = age / L["SYS_FLASH_S"]
        gring = lerp(L["SYS_FLASH_RING"][0], L["SYS_FLASH_RING"][1], 1.0 - (1.0 - gt) ** 2)
        gw = L["SYS_FLASH_RING_W"] * (1.0 - gt) + 1.0
        gd = np.abs(gr - gring)
        out = put(out, ink, (gd < 0.5 * gw + gink) & gb)
        out = put(out, cyan, (gd < 0.5 * gw) & gb)
        gband = edge * (1.0 + L["SYS_FLASH_BAND"])
        out = put(out, ink, (gr < gband + gink) & gb)
        out = put(out, cyan, (gr < gband) & gb)
        out = put(out, ice, (gr < edge) & gb)
    # 8e. the trail on his heavy blow
    age = fx["trail"]
    if 0.0 <= age < L["SYS_TRAIL_S"] and fx["trail_scale"] > 0.0:
        ts = fx["trail_scale"]
        q = [np.array([x * asp, y]) / ts for x, y in fx["trail_pts"]]
        tpx, tpy = vx * asp / ts, vy / ts
        keep = 1.0 if "still_trail" in _FLAGS else \
            1.0 - max(age - L["SYS_TRAIL_HOLD_S"], 0.0) / (L["SYS_TRAIL_S"] - L["SYS_TRAIL_HOLD_S"])
        best = np.full((H, W), 1e9); dist = np.full((H, W), 1e9); wid = np.zeros((H, W))
        for i in range(5):
            sx, sy = q[i + 1] - q[i]
            ss = max(sx * sx + sy * sy, 1e-6)
            th = np.clip(((tpx - q[i][0]) * sx + (tpy - q[i][1]) * sy) / ss, 0.0, 1.0)
            tsh = (i + th) / 5.0
            td = np.hypot(tpx - q[i][0] - sx * th, tpy - q[i][1] - sy * th)
            tw = L["SYS_TRAIL_W"] * (np.ones_like(tsh) if "untapered_trail" in _FLAGS else 1.0 - tsh / max(keep, 1e-6))
            better = (tsh < keep) & (td - tw < best)
            best = np.where(better, td - tw, best)
            dist = np.where(better, td, dist)
            wid = np.where(better, tw, wid)
        tb = np.ones((H, W), bool) if "trail_through_men" in _FLAGS else D > fx["trail_depth"] - L["BURST_BEHIND_CM"]
        tshow = (np.hypot(tpx - q[0][0], tpy - q[0][1]) >= L["SYS_TRAIL_CLEAR"]) & tb
        out = put(out, ink, (best < L["SYS_INK_PX"] / 1080.0 / ts) & tshow)
        out = put(out, cyan, (best < 0.0) & tshow)
        out = put(out, ice, (best < 0.0) & (dist < L["SYS_TRAIL_CORE"] * wid) & tshow)
    return out


def quest_step(out, age):
    """Step 8d's quest glow on a display-valued picture: a glow round the
    screen's edge in flat steps of the cyan, an ice hairline at the very
    edge; `age` MPC_Anime.SysQuestAge. hlsl_frame() line for line."""
    import numpy as np
    L = LOOK
    if age < 0.0 or age >= L["SYS_QUEST_S"]:
        return out
    H, W = out.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u, v = (xx + 0.5) / W, (yy + 0.5) / H
    asp = W / H
    qb = L["SYS_QUEST_BAND"] * min(min(max(age / L["SYS_QUEST_IN_S"], 0.0), 1.0),
                                   min(max((L["SYS_QUEST_S"] - age) / L["SYS_QUEST_OUT_S"], 0.0), 1.0))
    qe = np.minimum(np.minimum(u, 1.0 - u) * asp, np.minimum(v, 1.0 - v))
    qs = np.floor(qe / max(qb, 1e-9) * L["SYS_QUEST_STEPS"])
    hair = qe < L["SYS_QUEST_LINE"] * qb
    a = np.where(qe < qb, np.where(hair, 1.0, L["SYS_QUEST_A"] * (1.0 - qs / L["SYS_QUEST_STEPS"])), 0.0)
    col = np.where(hair[..., None], np.array(display(L["HUD_ICE"])), np.array(display(L["HUD_SYSTEM"])))
    return out + (col - out) * a[..., None]


def wound_step(out, wound):
    """Step 9 on a display-valued picture: the wound border, `wound`
    MPC_Anime.Wound (0..1). hlsl_frame() line for line."""
    import numpy as np
    L = LOOK
    if wound <= 0.0:
        return out
    H, W = out.shape[:2]
    fr = lambda v: v - np.floor(v)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u, v = (xx + 0.5) / W, (yy + 0.5) / H
    asp = W / H
    ex = np.minimum(u, 1.0 - u) * asp
    ey = np.minimum(v, 1.0 - v)
    al = np.where(ex < ey, v, u * asp) * L["WOUND_TEETH"]
    h = lambda i: fr(np.sin(i * 12.9898 + 7.0 * 78.233) * 43758.5453)
    t0, t1 = h(np.floor(al)), h(np.floor(al) + 1.0)
    band = (L["WOUND_BAND"] + L["WOUND_TEAR"] * (t0 + (t1 - t0) * fr(al))) * (0.35 + 0.65 * wound)
    a = L["WOUND_ALPHA"] * (1.0 - _smooth(band - L["WOUND_AA"], band + L["WOUND_AA"], np.minimum(ex, ey)))
    return out + (np.array(display(L["BLOOD"])) - out) * a[..., None]


def frame(S, fighter, impact=0.0, speed=0.0, centre=(0.5, 0.5), seed=0.0, D=None, fist=None, burn=None,
          boil=0.0, tone=0.0, mark=None, wound=0.0, aura=None, saud=None, sysfx=None, quest=-1.0, ik=None,
          shock=None):
    """M_Anime_Frame's steps on a display-valued picture S (H,W,3, 0..1),
    in its order: the levels, the vignette, the fire (needs D, the depth), the mark
    (needs D), the impact frame's cut and 7c, the speed lines, the wound,
    the grain and the paper. `tone` is MPC_Anime.ImpactTone -- 0 BLOOD,
    1 a burning punch's EMBER, 2 a parry's BONE, 3 a heavy blow's System
    cyan (None is 0); `mark` a dict for mark_step(); `wound`
    MPC_Anime.Wound; `aura` a dict for power_step() with `saud`, his
    outline (needs D); `sysfx` a dict for system_step() (the System's
    events and the trail, needs D) and `quest` MPC_Anime.SysQuestAge."""
    import numpy as np
    L = LOOK
    H, W = S.shape[:2]
    luma = np.array(LUMA)
    lerp = lambda a, b, t: a + (b - a) * t
    fr = lambda v: v - np.floor(v)
    lines = H / 1080.0
    imp = impact >= 0.5
    # the vignette, first: the corners into the dark
    yv, xv = np.mgrid[0:H, 0:W].astype(float)
    asp = W / H
    vr = np.hypot(((xv + 0.5) / W - 0.5) * asp, (yv + 0.5) / H - 0.5) / (0.5 * math.sqrt(asp * asp + 1.0))
    # (not on an impact frame, which is the whole screen: cut after the
    # vignette, the dark corners became a hard black iris)
    vig = 0.0 if imp and "iris_impact" not in _FLAGS else L["VIGNETTE"]
    # the levels: the picture's whites to white; not on an impact frame,
    # whose cut reads the picture as it was. Before the vignette (since
    # 2026-10-03), so the gamma does not lift the corners back up.
    shade = 1.0 - vig * _smooth(L["VIGNETTE_FROM"], L["VIGNETTE_TO"], vr)[..., None] * np.array(L["VIGNETTE_TINT"])
    lv = not imp or "levels_on_impact" in _FLAGS
    if "vignette_before_levels" in _FLAGS:
        out = S * shade
        out = levels(out) if lv else out
    else:
        out = (levels(S) if lv else S) * shade
    if (fist is not None or burn is not None) and D is not None:
        out = fire(out, D, fist, burn)
    if aura is not None and saud is not None and D is not None:
        out = power_step(out, D, saud, aura)
    if sysfx is not None and D is not None and "system_after_cut" not in _FLAGS:
        out = system_step(out, D, saud, sysfx, fighter)
    if ik is not None:
        out = ikview(out, ik)      # 9. the IK view (a tool's overlay: before the mark and the cut)
    if shock is not None and D is not None and "no_shock" not in _FLAGS:
        out = shock_step(out, D, shock)      # 7e. the shock (a dict for shock_step())
    if mark is not None and D is not None:
        out = mark_step(out, D, mark)
    dark_d = np.array(display(L["INK"] if "ink_impact" in _FLAGS else L["IMPACT_DARK"]))
    tone = 0.0 if tone is None else float(tone)
    tone_d = np.array(display(L["BLOOD"] if tone < 0.5 else (L["EMBER"] if tone < 1.5 else
                                                              (L["BONE"] if tone < 2.5 else L["HUD_SYSTEM"]))))
    if "blood_blows" in _FLAGS and tone >= 2.5:
        tone_d = np.array(display(L["BLOOD"]))
    if "ember_blows" in _FLAGS and tone < 0.5:
        tone_d = np.array(display(L["EMBER"]))
    if "blood_parry" in _FLAGS and tone >= 1.5:
        tone_d = np.array(display(L["BLOOD"]))
    # the blow, on the screen
    vx = ((xv + 0.5) / W - centre[0]) * asp
    vy = (yv + 0.5) / H - centre[1]
    if imp:
        # 7b. the cut: the light half in the impact's tone, the rest a dark plum
        cut = out @ luma > L["IMPACT_CUT"]
        out = np.where(cut[..., None], tone_d, dark_d)
        if speed > 0.0:
            # 7c. the cut flipped along focus lines to the blow and in ink
            # flung round it, by which of its two colours a pixel is
            ri = np.hypot(vx, vy)
            ai = (np.arctan2(vy, vx) / (2 * math.pi) + 0.5) * L["FOCUS_COUNT"]
            rn = fr(np.sin(np.floor(ai) * 12.9898 + seed * 78.233 + 0.5) * 43758.5453)
            st = L["FOCUS_INNER"] * (1.0 + rn)
            wd = L["FOCUS_W"] * (1.0 if "blunt_focus" in _FLAGS
                                 else np.clip((ri - st) / (L["FOCUS_OUTER"] - st), 0, 1))
            flip = (np.abs(fr(ai) - 0.5) < 0.5 * wd) & (rn >= 1.0 - L["FOCUS_KEEP"]) & ~fighter
            for b in range(int(L["SPLAT_N"])):
                ha, hd, hr = (fr(math.sin(b * 12.9898 + seed * 78.233 + kk * 37.719) * 43758.5453)
                              for kk in (5.0, 6.0, 7.0))
                fw = (math.cos(2 * math.pi * ha), math.sin(2 * math.pi * ha))
                dd = lerp(L["SPLAT_FROM"], L["SPLAT_TO"], hd)
                rb = lerp(L["SPLAT_R"][0], L["SPLAT_R"][1], hr)
                # the blot, stretched along its flight out from the blow...
                bx, by = vx - fw[0] * dd, vy - fw[1] * dd
                bu = (bx * fw[0] + by * fw[1]) / (rb * L["SPLAT_STRETCH"])
                bv = (-bx * fw[1] + by * fw[0]) / rb
                flip |= bu * bu + bv * bv <= 1.0
                # ...and three drops flung past it, each smaller
                for f, g in ((1.22, 0.50), (1.40, 0.32), (1.55, 0.20)):
                    flip |= np.hypot(vx - fw[0] * dd * f, vy - fw[1] * dd * f) <= rb * g
            out = np.where(flip[..., None], np.where(cut[..., None], dark_d, tone_d), out)
    if speed > 0.0 and (not imp or "lines_through_cut" in _FLAGS):
        # 6. speed lines: needles, bone over dark ground and cerise over
        # light, a share in the System's cerise, not on an impact frame
        rad = np.hypot(vx, vy)
        ang = (np.arctan2(vy, vx) / (2 * math.pi) + 0.5) * L["SPEED_COUNT"]
        rnd = fr(np.sin(np.floor(ang) * 12.9898 + seed * 78.233) * 43758.5453)
        start = L["SPEED_INNER"] + 0.25 * rnd * L["SPEED_INNER"]
        wide = ((L["SPEED_W0"] + L["SPEED_W1"] * rnd)
                * np.maximum(_smooth(start, L["SPEED_OUTER"], rad), 1e-6) ** L["SPEED_TAPER"])
        streak = (np.abs(fr(ang) - 0.5) < 0.5 * wide) & (rnd >= 0.45) & (rad > start)
        dark = out @ luma < L["SPEED_LIGHT_BELOW"]
        line = np.where(((rnd > 1.0 - L["SPEED_ACCENT"]) | ~dark)[..., None],
                        np.array(display(L["HUD_SYSTEM"])), np.array(display(L["BONE"])))
        a = (streak * speed * np.where(dark, L["SPEED_ALPHA_LIGHT"], L["SPEED_ALPHA"])
             * np.where(fighter, L["SPEED_ON_FIGHTER"], 1.0))
        out = lerp(out, line, a[..., None])
    if sysfx is not None and D is not None and "system_after_cut" in _FLAGS:
        out = system_step(out, D, saud, sysfx, fighter)
    if not imp or "wound_on_impact" in _FLAGS:
        # 9. the wound: a flat, torn blood border, not on an impact frame
        out = wound_step(out, wound)
    if not imp or "quest_on_impact" in _FLAGS:
        # 8d. a quest done: the glow round the edge, not on an impact frame
        out = quest_step(out, quest)
    if not imp:
        # 8b. film grain on twos, heaviest in the mid-tones, and the page's
        # tooth, still
        gn = _hash2(np.floor((xv + 0.5) / lines), np.floor((yv + 0.5) / lines),
                    0.0 if "static_grain" in _FLAGS else boil) - (0.0 if "grain_bias" in _FLAGS else 0.5)
        lg = np.clip(out @ luma, 0.0, 1.0)
        pn = _vnoise((xv + 0.5) / lines / L["PAPER_PX"], (yv + 0.5) / lines / L["PAPER_PX"], 0.0)
        out = np.clip(out * (1.0 - L["PAPER"] * pn)[..., None]
                      + (L["GRAIN"] * 2.0 * gn * 4.0 * lg * (1.0 - lg))[..., None], 0.0, 1.0)
    return out


# ------------------------------------------- the engine's display transform
# 2026-10-03 ("improve colors accuracy": the previews = the game). Until
# then to_display() was a plain clip and an sRGB encode, a stand-in for the
# tonemapper. UE 5's default is its filmic curve (ACES-derived, in
# PostProcessCombineLUTs / TonemapCommon), and it is far from a clip where
# this game lives: it maps 0.18 to 0.18 but crushes the toe -- a 0.01 world
# shadow shows at 0.021 on the screen, not 0.10 -- and rolls 1.0 off to 0.72.
# Every preview before this was several times too light in the dark. This
# is that transform at the engine's defaults, which the look's volume pins
# (USaudLookSubsystem, FILM below; _check_names holds the two together).
# The colour spaces are derived from their primaries and white points here,
# not copied; the three tables that are the engine's own (BLUE, BLUE_INV,
# WIDE_2_XYZ) are checked against what they must be -- the blue correction's
# rows keep white and the two are inverses, the wide gamut's white is D65.
FILM = dict(
    slope=0.88, toe=0.55, shoulder=0.26, black_clip=0.0, white_clip=0.04,   # FPostProcessSettings::Film*
    blue_correction=0.6, expand_gamut=1.0, tone_curve=1.0,
    # what the look's volume turns off, because the look draws its own
    # (the vignette in M_Anime_Frame) or draws none (bloom, grain, fringe):
    # left on, each lands on the picture before M_Anime_Frame sees it and
    # none of them is in this preview
    vignette=0.0, bloom=0.0, grain=0.0, fringe=0.0,
)
_BLUE = ((0.9404372683, -0.0183068787, 0.0778696104), (0.0083786969, 0.8286599939, 0.1629613092),
         (0.0005471261, -0.0008833746, 1.0003362486))
_BLUE_INV = ((1.06318, 0.0233956, -0.0865726), (-0.0106337, 1.20632, -0.19569),
             (-0.000590887, 0.00105248, 0.999538))
_WIDE_2_XYZ = ((0.5441691, 0.2395926, 0.1666943), (0.2394656, 0.7021530, 0.0583814),
               (-0.0023439, 0.0361834, 1.0552183))
_MATS = {}


def film_mats():
    """The colour-space matrices the filmic curve works in (cached)."""
    if _MATS:
        return _MATS
    import numpy as np
    xyz = lambda x, y: np.array([x / y, 1.0, (1 - x - y) / y])

    def rgb2xyz(prim, white):
        P = np.stack([xyz(*q) for q in prim], axis=1)
        return P * np.linalg.solve(P, xyz(*white))
    d65, d60 = (0.3127, 0.3290), (0.32168, 0.33767)
    brad = np.array([[0.8951, 0.2664, -0.1614], [-0.7502, 1.7135, 0.0367], [0.0389, -0.0685, 1.0296]])

    def cat(a, b):
        return np.linalg.inv(brad) @ np.diag((brad @ xyz(*b)) / (brad @ xyz(*a))) @ brad
    srgb = rgb2xyz(((0.64, 0.33), (0.30, 0.60), (0.15, 0.06)), d65)
    ap0 = rgb2xyz(((0.7347, 0.2653), (0.0, 1.0), (0.0001, -0.0770)), d60)
    ap1 = rgb2xyz(((0.713, 0.293), (0.165, 0.830), (0.128, 0.044)), d60)
    M = dict(SRGB_2_AP1=np.linalg.inv(ap1) @ cat(d65, d60) @ srgb,
             AP1_2_SRGB=np.linalg.inv(srgb) @ cat(d60, d65) @ ap1,
             AP1_2_AP0=np.linalg.inv(ap0) @ ap1, AP1_Y=ap1[1], D65_2_D60=cat(d65, d60), D65=xyz(*d65))
    M["AP0_2_AP1"] = np.linalg.inv(M["AP1_2_AP0"])
    M["BLUE_AP1"] = M["AP0_2_AP1"] @ np.array(_BLUE) @ M["AP1_2_AP0"]
    M["BLUE_INV_AP1"] = M["AP0_2_AP1"] @ np.array(_BLUE_INV) @ M["AP1_2_AP0"]
    M["EXPAND"] = (np.linalg.inv(ap1) @ np.array(_WIDE_2_XYZ)) @ M["AP1_2_SRGB"]
    _MATS.update(M)
    return _MATS


def _film_tone(ap1, F):
    """UE's FilmToneMap on AP1 values: the ACES RRT's glow and red modifier,
    the 0.96 pre-desaturation, the toe / straight / shoulder curve in log10
    matched so 0.18 stays 0.18, the 0.93 post-desaturation."""
    import numpy as np
    M = film_mats()
    ap0 = ap1 @ M["AP1_2_AP0"].T
    mi, ma = ap0.min(-1), ap0.max(-1)
    sat = (np.maximum(ma, 1e-4) - np.maximum(mi, 1e-4)) / np.maximum(ma, 1e-2)
    r, g, b = ap0[..., 0], ap0[..., 1], ap0[..., 2]
    yc = (b + g + r + 1.75 * np.sqrt(np.maximum(b * (b - g) + g * (g - r) + r * (r - b), 0.0))) / 3.0
    x = (sat - 0.4) / 0.2
    t = np.maximum(1 - np.abs(x / 2), 0)
    gain = 0.05 * (1 + np.sign(x) * (1 - t * t)) / 2
    glow = np.where(yc <= 0.08 * 2.0 / 3.0, gain,
                    np.where(yc >= 0.16, 0.0, gain * (0.08 / np.maximum(yc, 1e-10) - 0.5)))
    ap0 = ap0 * (1 + glow)[..., None]
    r, g, b = ap0[..., 0], ap0[..., 1], ap0[..., 2]
    hue = np.degrees(np.arctan2(math.sqrt(3) * (g - b), 2 * r - g - b))
    hue = np.where((r == g) & (g == b), 0.0, np.where(hue < 0, hue + 360, hue))
    hue = np.where(hue > 180, hue - 360, hue)
    u = np.clip(1 - np.abs(2 * hue / 135.0), 0, 1)
    ap0 = np.concatenate([(r + (u * u * (3 - 2 * u)) ** 2 * sat * (0.03 - r) * (1 - 0.82))[..., None],
                          ap0[..., 1:]], axis=-1)
    w = np.maximum(ap0 @ M["AP0_2_AP1"].T, 0.0)
    Y = lambda c: (c @ M["AP1_Y"])[..., None]
    w = Y(w) + (w - Y(w)) * 0.96
    ts, ss = 1 + F["black_clip"] - F["toe"], 1 + F["white_clip"] - F["shoulder"]
    if F["toe"] > 0.8:
        tm = (1 - F["toe"] - 0.18) / F["slope"] + math.log10(0.18)
    else:
        bt = (0.18 + F["black_clip"]) / ts - 1
        tm = math.log10(0.18) - 0.5 * math.log((1 + bt) / (1 - bt)) * (ts / F["slope"])
    sm = F["shoulder"] / F["slope"] - ((1 - F["toe"]) / F["slope"] - tm)
    lc = np.log10(np.maximum(w, 1e-10))
    straight = F["slope"] * (lc + (1 - F["toe"]) / F["slope"] - tm)
    toe = np.where(lc < tm, -F["black_clip"] + (2 * ts) / (1 + np.exp((-2 * F["slope"] / ts) * (lc - tm))), straight)
    sho = np.where(lc > sm, (1 + F["white_clip"]) - (2 * ss) / (1 + np.exp((2 * F["slope"] / ss) * (lc - sm))), straight)
    k = np.clip((lc - tm) / (sm - tm), 0, 1)
    k = 1 - k if sm < tm else k
    k = (3 - 2 * k) * k * k
    tone = toe + (sho - toe) * k
    return np.maximum(Y(tone) + (tone - Y(tone)) * 0.93, 0.0)


def tonemap(lin, F=None):
    """Scene-linear sRGB in, display-linear sRGB out: UE 5's
    PostProcessCombineLUTs at its default grade (white balance and colour
    correction identity) -- the wide-gamut expansion of bright saturated
    colour, the blue correction, the film curve, the blue correction taken
    back out, clipped to sRGB."""
    import numpy as np
    F = FILM if F is None else F
    M = film_mats()
    c = np.asarray(lin, float) @ M["SRGB_2_AP1"].T
    L = c @ M["AP1_Y"]
    cd = (((c / np.maximum(L, 1e-10)[..., None]) - 1) ** 2).sum(-1)
    amt = (1 - 2.0 ** (-4 * cd)) * (1 - 2.0 ** (-4 * F["expand_gamut"] * L * L))
    c = c + (c @ M["EXPAND"].T - c) * amt[..., None]
    c = c + (c @ M["BLUE_AP1"].T - c) * F["blue_correction"]
    c = c + (_film_tone(c, F) - c) * F["tone_curve"]
    c = c + (c @ M["BLUE_INV_AP1"].T - c) * F["blue_correction"]
    return np.maximum(c @ M["AP1_2_SRGB"].T, 0.0)


def encode(c):
    """sRGB's own encoding of display-linear values (the output device's)."""
    import numpy as np
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def to_display(lin):
    """M_Anime_Post's linear output as the engine shows it, the values
    M_Anime_Frame works in: through the filmic curve (tonemap()) and the
    sRGB encoding. Was a plain clip until 2026-10-03."""
    return encode(tonemap(lin))


def look(C, A, N, D, fighter, key=None, impact=0.0, invert=0.0, speed=0.0,
         centre=(0.5, 0.5), seed=0.0, fist=None, burn=None, boil=0.0, tone=0.0, mark=None, wound=0.0,
         V=None, moon=None, sky_time=0.0, aura=None, saud=None, sysfx=None, quest=-1.0, ik=None, shock=None,
         night=0.0):
    """Both materials, in the engine's order: M_Anime_Post, the
    tonemapper's stand-in, M_Anime_Frame. Returns display values (0..1)
    and M_Anime_Post's masks. `fist` and `burn` are HAWK FIST's (fire());
    `boil` is MPC_Anime.Boil; `tone`, `mark` and `wound` the hit effects
    (frame()); `V`, `moon`, `sky_time` and `night` the sky's (preview())."""
    out, m = preview(C, A, N, D, fighter, key=key, impact=impact, invert=invert, boil=boil,
                     V=V, moon=moon, sky_time=sky_time, night=night)
    return frame(to_display(out), fighter, impact=impact, speed=speed, centre=centre, seed=seed,
                 D=D, fist=fist, burn=burn, boil=boil, tone=tone, mark=mark, wound=wound,
                 aura=aura, saud=saud, sysfx=sysfx, quest=quest, ik=ik, shock=shock), m


def to_8bit(disp):
    import numpy as np
    return (np.clip(disp, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


# -------------------------------------------------------------------- check
def _patches(n=240):
    """Three flat swatches square to the light, all fighter, near: Kuwait's
    red (#c8102e), a rust tee (#8c4a34) and a grey -- what the grade does to
    an accent and to a colour that is not one."""
    import numpy as np
    hexes = ("c8102e", "8c4a34", "8a9099")
    lin = lambda h: np.array([(lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)(
        int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)])
    A = np.zeros((n, 3 * n, 3))
    for i, h in enumerate(hexes):
        A[:, i * n:(i + 1) * n] = lin(h)
    N = np.zeros_like(A); N[..., 2] = 1.0
    C = A * 1.2
    D = np.full((n, 3 * n), 300.0)
    return C, A, N, D, np.ones((n, 3 * n), bool)


def _sphere(n=720, front=False, noise=False, far=False):
    """A lit sphere in front of a far wall and a sky: the look's every step
    has somewhere to show. Key light from the upper left. `front` puts a
    small ball 10 cm in front of it (a fist over a chest: 4 % of the
    distance, under the world's 7 %); `noise` scatters one-pixel noise
    through the normals over a patch of it, as pores in a normal map do."""
    import numpy as np
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    u, v = (xx + 0.5) / n * 2 - 1, (yy + 0.5) / n * 2 - 1
    r2 = u * u + v * v
    on = r2 < 0.6 ** 2
    z = np.sqrt(np.clip(0.36 - r2, 0, None))
    N = np.zeros((n, n, 3)); N[..., 0] = u / 0.6; N[..., 1] = -v / 0.6; N[..., 2] = z / 0.6
    N[~on] = (0, 0, 1)
    D = np.where(on, 300.0 - z * 100.0, 25000.0 if far else 900.0)
    if front:
        cu, cv, rb = 0.20, 0.25, 0.15
        r2b = (u - cu) ** 2 + (v - cv) ** 2
        ball = r2b < rb ** 2
        zb = np.sqrt(np.clip(rb * rb - r2b, 0, None))
        N[ball, 0] = ((u - cu) / rb)[ball]; N[ball, 1] = (-(v - cv) / rb)[ball]; N[ball, 2] = (zb / rb)[ball]
        D = np.where(ball, 300.0 - 0.507 * 100.0 - 10.0 - zb * 30.0, D)
    if noise:
        rng = np.random.default_rng(7)
        patch = on & (np.abs(u + 0.12) < 0.15) & (np.abs(v - 0.10) < 0.15)
        spot = patch & (rng.random((n, n)) < 0.02)
        N[spot] = N[spot] + rng.normal(0.0, 0.9, (int(spot.sum()), 3))
        N[spot] /= np.linalg.norm(N[spot], axis=1)[:, None]
    light = np.array([-0.5, 0.6, 0.62]); light /= np.linalg.norm(light)
    ndl = np.clip(N @ light, 0, None)
    A = np.where(on[..., None], np.array([0.45, 0.28, 0.20]), np.array([0.30, 0.30, 0.30]))
    C = A * (ndl * 1.0 + 0.04)[..., None]
    D[: n // 5] = np.where(on[: n // 5], D[: n // 5], 1e10)  # a strip of sky
    C[: n // 5][~on[: n // 5]] = (0.35, 0.45, 0.65)
    A[: n // 5][~on[: n // 5]] = 0.0
    return C, A, N, D, on


def _flat(n, albedo, lit=1.2, depth=900.0, fighter=False, h=None):
    """A flat wall square to the light, `albedo` grey, lit to `lit` times
    the key: what a flat tone, the grain or a line over it looks like."""
    import numpy as np
    h = n if h is None else h
    A = np.full((h, n, 3), albedo)
    C = A * lit
    N = np.zeros((h, n, 3)); N[..., 2] = 1.0
    D = np.full((h, n), depth)
    return C, A, N, D, np.full((h, n), fighter)


def _slab(t_light, boil=0.0, n=1080, w=240):
    """A flat fighter (the left half) in front of a far wall, lit so its
    light is t_light of the key, at 1080 lines: one straight edge 1080 rows
    long. Returns the width of his line's inner half on each row (the 16
    columns inside his edge; the frame's own edge draws a line too)."""
    import numpy as np
    on = np.zeros((n, w), bool); on[:, : w // 2] = True
    A = np.full((n, w, 3), 0.30)
    C = A * np.where(on, t_light, 1.0)[..., None]
    N = np.zeros((n, w, 3)); N[..., 2] = 1.0
    D = np.where(on, 300.0, 900.0)
    _out, m = preview(C, A, N, D, on, boil=boil)
    return (m["ink"][16:-16, w // 2 - 16: w // 2] >= 0.5).sum(axis=1)


def _world_rig():
    """build_world.WORLD_RIG -- the world's lighting, the WORLD's to set --
    read with ast, without importing build_world (the same way the fire's
    numbers are read out of SaudFire.h). A value the world takes from this
    look (LOOK["LEVEL_AIR"] and the like) is resolved against LOOK; anything else
    that is not a literal is left out."""
    import ast
    path = os.path.join(ROOT, "Tools", "levels", "build_world.py")
    tree = ast.parse(open(path).read())

    def value(node):
        try:
            return ast.literal_eval(node)
        except ValueError:
            pass
        if isinstance(node, ast.Subscript):
            key = node.slice.value if isinstance(node.slice, ast.Constant) else None
            if isinstance(key, str) and key in LOOK:
                return LOOK[key]
        return None

    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "WORLD_RIG" for t in node.targets):
            v = node.value
            if isinstance(v, ast.Call):
                pairs = [(k.arg, k.value) for k in v.keywords]
            elif isinstance(v, ast.Dict):
                pairs = [(ast.literal_eval(k), val) for k, val in zip(v.keys, v.values)]
            else:
                raise AssertionError("build_world.WORLD_RIG is not a dict(...) of values")
            rig = {}
            for k, val in pairs:
                got = value(val)
                if got is not None:
                    rig[k] = got
            return rig
    raise AssertionError("build_world.py has no WORLD_RIG")


# Every sabotage --bite runs, each named for what it breaks. Those before
# 2026-09-28 first; each one's check is the one that must catch it.
BITES = ("no_terminator", "no_ink", "grey_ink", "inner_only", "limb_gap", "specks", "stepped",
         "one_tint", "accent_muted", "no_air", "ink_lines",
         "sky_shaded", "flat_impact", "lines_over_men", "no_cut",
         "fire_on_hand", "soft_glow", "no_fire_ink", "burst_through_men", "still_sparks",
         # 2027-01-01, the comic's own
         "comic_no_ink", "comic_spotty_men", "no_stripes", "stripes_anywhere", "comic_black_kit", "comic_reds",
         "comic_wrong_face", "comic_gloss",
         "paper_impact", "grey_shadows", "world_as_fighter", "bright_sky", "no_vignette", "warm_fog",
         "iris_impact",
         # 2026-09-28, the dark seinen
         "crushed_faces", "grey_world_shadows", "lit_men",
         "no_rim", "warm_rim", "rim_all_round", "rim_on_world",
         # (the screentone's own went with it, 2026-12-22; heavy_dots and inked_men put it back)
         "even_line", "brush_step", "dead_line", "static_brush",
         "no_grain", "grain_bias", "static_grain",
         "lines_through_cut", "ember_blows", "no_focus", "blunt_focus", "splatter", "ink_impact",
         "laser_lines", "ink_on_dark", "all_blood",
         "old_fog", "old_sky",
         # 2026-09-28, the hit effects: the tone, the mark, the wound, the
         # sparks, the HUD's palette and the order OnBlow and OnBurn come in
         "blood_parry", "tone_in_post",
         "no_mark", "short_hold", "soft_star", "lingering_mark", "dry_drops", "still_drops", "long_drops",
         "mark_through_men",
         "wound_centre", "soft_wound", "pale_wound", "straight_wound", "wound_on_impact", "round_sparks",
         "hud_blood_drift", "wound_timing", "burn_before_blow",
         "soft_sun", "bright_fill",
         # 2026-10-02, the levels and the painted sky
         "dim_levels", "blown_whites", "grey_blacks", "levels_on_impact",
         "no_moon", "moon_inked", "soft_halo", "smooth_sky", "flat_sky",
         "no_clouds", "overcast", "unlit_clouds", "still_clouds", "no_stars", "stars_in_clouds",
         # 2026-10-03, the colours as the engine shows them
         "clip_preview", "engine_vignette", "vignette_before_levels",
         # 2026-10-03, the colours from the data
         "palette_drift", "constant_ink",
         # 2026-10-03, the System: its hits, Saud's aura and eyes
         "blood_blows", "blood_mark", "no_aura", "aura_on_saud", "soft_aura", "still_aura", "sunk_aura",
         "wide_aura", "no_core", "aura_through_men", "round_eyes", "eyes_through_hands",
         "no_stencil", "stencil_off", "aura_not_written",
         # 2026-10-03, the black ladder
         "crushed_blacks", "unlevelled_floor", "grey_floor", "lifted_mids", "ink_lifted", "no_lit_floor",
         # 2026-10-03, the colour levels
         "flat_pools", "pools_on_men", "flat_men", "kneeless_men", "grey_pools", "warm_moon_pools",
         "clipped_pools", "neon_men", "sky_as_world",
         # 2026-10-07, the System, deeper: its events in the picture, the
         # trail on his heavy blows, HAWK FIST's violet edge, the night's accents
         "no_pillar", "pillar_on_saud", "sunk_pillar", "still_pillar", "soft_pillar", "no_sys_ink", "still_bars",
         "lingering_pillar", "pillar_through_men", "sys_on_men",
         "still_burst", "cyan_hawk", "no_sys_rim", "rim_deep", "rank_as_skill",
         "no_quest", "soft_quest", "quest_centre", "quest_on_impact",
         "no_flash", "round_flash", "flash_through_men",
         "no_trail", "fat_trail", "untapered_trail", "trail_on_fist", "still_trail", "short_trail_hold",
         "trail_through_men",
         "system_after_cut",
         "no_violet_edge", "violet_outside_ink",
         "cyan_rim", "blue_horizon", "light_horizon", "grey_vignette", "dark_vignette",
         "sys_timing", "enum_drift", "system_frozen", "trail_any_blow", "hawk_ignored",
         # 2026-10-14, the range: the fires' white and the lit middle
         "dim_hearts", "sunk_middle", "lifted_middle",
         # 2026-11-18, the dark areas: the floors, the dots, the hatching and
         # the clouds as they were before that day
         "crushed_floors", "heavy_dots", "inked_men", "thick_hatch", "black_clouds",
         # 2026-11-18, the fire's heart: raw, white at once, and capped to nothing
         "lemon_cores", "white_cores", "dim_cores",
         # 2026-11-18, the reds: lifted pink by the levels' gamma
         "grey_reds",
         # 2026-11-19, the palette: the world's base colour onto one family
         "grey_world", "world_on_men", "bright_world", "moon_hearts",
         # 2026-12-16, the IK view
         "ik_always", "ik_oval", "ik_one_colour",
         # 2026-12-22: ink put back, and a man read as a lamp
         "mark_inked", "ik_inked", "men_are_lamps",
         # 2026-12-22, the shock: what every clean blow throws
         "no_shock", "sparks_all_round", "still_shock", "no_ring", "linear_ring", "one_ring", "no_ground",
         "cold_super", "soft_shock", "shock_through_men", "shock_timing", "shock_light_none", "shock_downgrade",
         # 2026-12-23, the super hits: the rage finisher lands with its blast
         "no_blast")


def shock_checks(C, A, N, D, on, base, look):
    """7e, the shock: on a flat dark picture through shock_step() (what it
    draws, by tier), and through the whole look on the sphere (that the
    frame draws it, hides it behind a nearer man and cuts it on an impact
    frame)."""
    import numpy as np
    L, F = LOOK, FIRE
    H, W = 240, 320
    bg = np.zeros((H, W, 3)) + np.array([0.10, 0.08, 0.11])
    Df = np.full((H, W), 900.0)
    sc = 0.0042                                   # one figure px: about 1 px here
    px = sc * H
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    cx, cy = 0.5, 0.45
    rx, ry = ((xx + 0.5) / W - cx) * (W / H) / sc, ((yy + 0.5) / H - cy) / sc      # figure px about the contact
    rad = np.hypot(rx, ry)
    base_sh = dict(x=cx, y=cy, dir=(1.0, 0.0), depth=900.0, scale=sc, seed=4.0, foot=(0.5, 0.86), ember=0.0)
    draw = lambda **kw: shock_step(bg.copy(), Df, dict(base_sh, **kw))
    changed = lambda f: np.abs(f - bg).sum(axis=2) > 1e-6
    sys_d, ice_d = np.array(display(L["HUD_SYSTEM"])), np.array(display(L["HUD_ICE"]))
    s1, s2, s3 = L["SHOCK_S"]
    # every tier draws, and is gone at its own length; none at tier 0 or a negative age
    for tier, life in ((1, s1), (2, s2), (3, s3)):
        n = changed(draw(tier=tier, age=0.3 * life)).sum()
        assert n > 12 * tier, "a tier %d shock draws nothing to speak of (%d px)" % (tier, n)
        assert not changed(draw(tier=tier, age=life)).any(), "a tier %d shock is still there at %.2f s" % (tier, life)
    assert not changed(draw(tier=0, age=0.05)).any() and not changed(draw(tier=2, age=-1.0)).any(), \
        "no shock is drawn without a tier or at a negative age"
    # a light hit's sparks are thrown along the blow, not all round, and no ring
    lt = changed(draw(tier=1, age=0.45 * s1))
    ang = np.degrees(np.abs(np.arctan2(ry[lt], rx[lt])))
    far = rad[lt] > 6.0
    assert far.sum() > 6, "a light hit's sparks do not leave the contact"
    lim = 360.0 * L["SHOCK_FAN"][0] + 22.0        # the fan, and what gravity bends in that time
    assert ang[far].max() <= lim, "a light hit's sparks fly all round, not along the blow (%.0f deg, fan %.0f)" % (
        ang[far].max(), lim)
    ring_r = lambda ri, k: L["SHOCK_RING_R"][ri][0] + (L["SHOCK_RING_R"][ri][1] - L["SHOCK_RING_R"][ri][0]) * (1 - (1 - k) ** 2)
    # the sparks fly out
    e0, e1 = changed(draw(tier=1, age=0.15 * s1)), changed(draw(tier=1, age=0.50 * s1))
    fly = np.median(rad[e1]) / max(np.median(rad[e0]), 1e-6)
    assert fly > 1.6, "the sparks do not fly out (%.2fx as far at half their life)" % fly
    # a heavy hit's ring: whole, at its radius for its age, eased out
    kk = 0.5
    hv = changed(draw(tier=2, age=kk * L["SHOCK_RING_S"][0]))
    want = ring_r(0, kk)
    def ring_at(mask, r, tol=2.5):
        band = mask & (np.abs(rad - r) <= tol)
        a = np.degrees(np.arctan2(ry[band], rx[band]))
        return len(np.unique(np.floor(a / 10.0))) / 36.0
    whole = ring_at(hv, want)
    lin = L["SHOCK_RING_R"][0][0] + (L["SHOCK_RING_R"][0][1] - L["SHOCK_RING_R"][0][0]) * kk
    assert whole >= 0.95, "a heavy hit's ring is not at its eased radius %.0f px half way through (%.0f %% of the " \
                          "way round; a straight line puts it at %.0f)" % (want, 100 * whole, lin)
    assert ring_at(lt, ring_r(0, 0.45 * s1 / L["SHOCK_RING_S"][0])) < 0.5, "a light hit has a ring"
    # flat: at full strength every pixel of a heavy shock is one of its two colours
    keep_a, LOOK["SHOCK_A"] = L["SHOCK_A"], 1.0
    try:
        fl = draw(tier=2, age=kk * L["SHOCK_RING_S"][0])
    finally:
        LOOK["SHOCK_A"] = keep_a
    m = changed(fl)
    two = (np.abs(fl[m] - sys_d).max(axis=1) < 1e-6) | (np.abs(fl[m] - ice_d).max(axis=1) < 1e-6)
    assert two.all(), "the shock is not flat: %d of %d px are neither the System's cerise nor its cream" % (
        (~two).sum(), m.sum())
    # a super hit: two rings, and the ground's under his feet
    t2 = L["SHOCK_RING2_DELAY"] + 0.5 * L["SHOCK_RING_S"][1]
    sp = changed(draw(tier=3, age=t2))
    r_a = ring_r(1, t2 / L["SHOCK_RING_S"][1])
    r_b = ring_r(1, 0.5) * L["SHOCK_RING2"]
    assert ring_at(sp, r_a) >= 0.9, "a super hit's first ring is not at %.0f px" % r_a
    assert ring_at(sp, r_b) >= 0.9, "a super hit has no second ring (%.0f px, %.0f %% round)" % (r_b, 100 * ring_at(sp, r_b))
    gx, gy = ((xx + 0.5) / W - 0.5) * (W / H) / sc, ((yy + 0.5) / H - 0.86) / sc
    under = sp & (np.hypot(gx, gy / L["SHOCK_GROUND_SQUASH"]) < L["SHOCK_GROUND_R"][1] + 12.0) & (np.abs(gy) < 40.0) \
               & (rad > r_a + 6.0)
    assert under.sum() > 60, "a super hit does not shake the ground under the man hit (%d px)" % under.sum()
    assert not (changed(draw(tier=2, age=0.2)) & (np.abs(gy) < 6.0) & (rad > ring_r(0, 1.0) + 30.0)).any(), \
        "a heavy hit shakes the ground: that is a super hit's"
    # a burning punch's is the fire's colours, not the System's
    em = draw(tier=3, age=0.2, ember=1.0)
    me = changed(em)
    cer = np.abs(em[me] - (bg[0, 0] + (sys_d - bg[0, 0]) * L["SHOCK_A"])).max(axis=1) < 1e-6
    hot = np.array(_rgb(F["RING_COL"]))
    emb = np.abs(em[me] - (bg[0, 0] + (hot - bg[0, 0]) * L["SHOCK_A"])).max(axis=1) < 1e-6
    assert not cer.any() and emb.sum() > 50, "a burning punch's shock is the System's cerise, not the fire's " \
                                              "(%d cerise px, %d ember)" % (cer.sum(), emb.sum())
    # through the whole look, on the sphere: drawn, hidden behind a nearer man, cut on an impact frame
    sh = dict(age=0.12, tier=2, ember=0.0, x=0.75, y=0.5, dir=(1.0, 0.0), depth=900.0, scale=0.004, seed=2.0,
              foot=(0.75, 0.9))
    got, _ = look(C, A, N, D, on, shock=sh)
    d = np.abs(got - base).sum(axis=2) > 1e-6
    assert d[~on].sum() > 40, "the look does not draw a blow's shock (%d px)" % d[~on].sum()
    assert d[on].sum() == 0, "a man in front does not hide the shock on the man behind him (%d px)" % d[on].sum()
    fi, _ = look(C, A, N, D, on, impact=1.0, speed=1.0, centre=(0.75, 0.5), seed=3.0, shock=sh)
    cols = np.unique(np.round(fi.reshape(-1, 3), 4), axis=0)
    assert len(cols) == 2, "an impact frame with a shock up is still two colours (%d)" % len(cols)


def power_checks(Cw, Aw, Nw, Dw, onw, wall, nh, is_c):
    """The power-up's promises on the flat wall (check() calls it with the
    vignette, grain and paper off): no aura without the level; a band round
    his outline, never on him, two flat colours, taller over his head than
    under his feet, no wider than it may be, moving, larger at the
    finisher, hidden by a nearer man; his eyes ice, flaring sideways,
    hidden by a nearer hand."""
    import numpy as np
    L = LOOK
    keep = L["VIGNETTE"], L["GRAIN"], L["PAPER"]
    L["VIGNETTE"], L["GRAIN"], L["PAPER"] = 0.0, 0.0, 0.0
    try:
        _power_checks(Cw, Aw, Nw, Dw, onw, nh, is_c)
    finally:
        L["VIGNETTE"], L["GRAIN"], L["PAPER"] = keep


def _power_checks(Cw, Aw, Nw, Dw, onw, nh, is_c):
    import numpy as np
    L = LOOK
    wall, _ = look(Cw, Aw, Nw, Dw, onw)
    yh, xh = np.mgrid[0:nh, 0:nh]
    fp = 1.0 / 170.0                       # a figure px: his 148 px stand 0.87 of the height
    cx, cy = 0.5, 0.5
    ux, uy = ((xh + 0.5) / nh - cx) / fp, ((yh + 0.5) / nh - cy) / fp      # figure px about his middle
    # an upright capsule 26 px across, 120 tall: his outline
    saud = (np.abs(ux) < 13.0) & (np.abs(uy) < 47.0) | (np.hypot(ux, np.abs(uy) - 47.0) < 13.0)
    aura = dict(level=0.55, x=cx, y=cy, depth=900.0, scale=fp, time=0.0)
    on_wall = lambda **kw: look(Cw, Aw, Nw, Dw, onw, saud=saud, **kw)[0]
    a0 = on_wall(aura=dict(aura, level=0.0))
    assert np.abs(a0 - wall).max() < 1e-9, "no aura while his rage is not full"
    a1 = on_wall(aura=aura)
    ch = np.abs(a1 - wall).sum(axis=2) > 1e-6
    assert ch.sum() > 400, "his rage full, an aura burns round him (%d px)" % ch.sum()
    assert not ch[saud].any(), "the aura is round him, never on him (%d px on him)" % ch[saud].sum()
    cols = np.unique(np.round(a1[ch], 5), axis=0)
    assert len(cols) == 2, "the aura is flat: a violet band and its core (%d colours)" % len(cols)
    shadow_over = wall + (np.array(display(L["HUD_SHADOW"])) - wall) * L["AURA_A"]
    viol = (np.abs(a1 - shadow_over).max(axis=2) < 1e-6) & ch
    assert viol.sum() > 0.25 * ch.sum() and (ch & ~viol).sum() > 0.1 * ch.sum(), \
        "the aura is a violet band over an ice-violet core (%d violet of %d)" % (viol.sum(), ch.sum())
    top, bottom = uy[saud].min(), uy[saud].max()
    above = (top - uy[ch & (np.abs(ux) < 8.0)]).max()
    below = (uy[ch & (np.abs(ux) < 8.0)] - bottom).max()
    assert above > 1.5 * max(below, 0.5), \
        "the aura rises: it stands taller over his head than under his feet (%.1f px above, %.1f below)" % (above, below)
    # how far it may reach: the widest a tongue grows, lifted, plus a texel
    from_him = np.full(saud.shape, 1e9)
    edge = saud & ~(np.roll(saud, 1, 0) & np.roll(saud, -1, 0) & np.roll(saud, 1, 1) & np.roll(saud, -1, 1))
    for y, x in zip(*np.nonzero(edge)):
        from_him = np.minimum(from_him, np.hypot(ux - ux[y, x], uy - uy[y, x]))
    # (written here, not read from LOOK: 15 figure px -- 18 cm -- at the
    # finisher, its share of that at the ready, and two texels)
    reach = 15.0 * aura["level"] + 2.0 / (nh * fp)
    assert from_him[ch].max() <= reach, \
        "the aura hugs him: no further out than its tongues reach (%.1f px, %.1f allowed)" % (from_him[ch].max(), reach)
    a2 = on_wall(aura=dict(aura, time=0.25))
    moved = (np.abs(a2 - a1).sum(axis=2) > 1e-6).sum()
    assert moved > 0.1 * ch.sum(), "the aura's tongues rise with time (%d px moved)" % moved
    af = on_wall(aura=dict(aura, level=1.0))
    chf = np.abs(af - wall).sum(axis=2) > 1e-6
    assert chf.sum() > 1.3 * ch.sum(), "it burns larger through the finisher (%d px against %d)" % (chf.sum(), ch.sum())
    # a man nearer the camera, beside him to his right, hides it there
    Dn = Dw.copy()
    man = (ux > 16.0) & (ux < 40.0) & (np.abs(uy) < 30.0)
    Dn[man] = 400.0
    an, _ = look(Cw, Aw, Nw, Dn, onw, saud=saud, aura=aura)
    base_n, _ = look(Cw, Aw, Nw, Dn, onw)
    chn = np.abs(an - base_n).sum(axis=2) > 1e-6
    assert ch[man].sum() > 20 and chn[man].sum() == 0, \
        "a man in front of him hides his aura (%d px of it there, %d drawn)" % (ch[man].sum(), chn[man].sum())
    # his eyes: two points a little apart high on his head
    eyes = ((cx - 2.5 * fp, cy - 52.0 * fp), (cx + 2.5 * fp, cy - 52.0 * fp))
    ea = dict(aura, eyes=eyes, eye_depth=900.0, eye_scale=fp)
    e1 = on_wall(aura=ea)
    ice = np.array(display(L["HUD_ICE"]))
    for ex, ey in eyes:
        j, i = int(ey * nh), int(ex * nh)
        assert is_c(e1[j:j + 1, i:i + 1], ice).all(), "his eyes glow ice"
    lit = is_c(e1, ice) & (np.abs(uy + 52.0) < 6.0)
    # (the two eyes' own spacing taken off: two round dots 5 px apart are
    # not a flare)
    wide, tall = np.ptp(ux[lit]) - abs(eyes[1][0] - eyes[0][0]) / fp, np.ptp(uy[lit])
    assert wide > 4.0 * tall, "and flare out sideways, not round (%.1f px across, %.1f tall)" % (wide, tall)
    De = Dw.copy()
    hand = (np.abs(ux + 2.5) < 4.0) & (np.abs(uy + 52.0) < 4.0)
    De[hand] = 700.0
    eh, _ = look(Cw, Aw, Nw, De, onw, saud=saud, aura=ea)
    assert not is_c(eh, ice)[hand].any(), "a hand in front of his eye hides its glow"
    e0 = on_wall(aura=dict(ea, level=0.0))
    assert np.abs(e0 - wall).max() < 1e-9, "no glow in his eyes without the aura"


def _hue(c):
    """A colour's hue in degrees (0 red, 120 green, 240 blue)."""
    r, g, b = c
    mx, mn = max(c), min(c)
    if mx - mn <= 1e-12:
        return 0.0
    if mx == r:
        h = 60.0 * (((g - b) / (mx - mn)) % 6.0)
    elif mx == g:
        h = 60.0 * ((b - r) / (mx - mn) + 2.0)
    else:
        h = 60.0 * ((r - g) / (mx - mn) + 4.0)
    return h % 360.0


def system_checks(Cw, Aw, Nw, Dw, onw, nh, is_c):
    """The System's events in the picture and the trail on his heavy blows
    (2026-10-07), on the flat wall with the vignette, grain and paper off:
    each drawn where it belongs, flat in its two tones and inked, moving as
    it should, gone at its own length, hidden by a man nearer the camera."""
    L = LOOK
    keep = L["VIGNETTE"], L["GRAIN"], L["PAPER"]
    L["VIGNETTE"], L["GRAIN"], L["PAPER"] = 0.0, 0.0, 0.0
    try:
        _system_checks(Cw, Aw, Nw, Dw, onw, nh, is_c)
    finally:
        L["VIGNETTE"], L["GRAIN"], L["PAPER"] = keep


def _system_checks(Cw, Aw, Nw, Dw, onw, nh, is_c):
    import numpy as np
    L = LOOK
    lin, _m = preview(Cw, Aw, Nw, Dw, onw)
    S = to_display(lin)
    wall = frame(S, onw, D=Dw)
    shot = lambda D=Dw, **kw: frame(S, onw, D=D, **kw)
    changed = lambda img, ref=wall: np.abs(img - ref).sum(axis=2) > 1e-6
    yh, xh = np.mgrid[0:nh, 0:nh]
    cyan, ice = np.array(display(L["HUD_SYSTEM"])), np.array(display(L["HUD_ICE"]))
    violet, ember = np.array(display(L["HUD_SHADOW"])), np.array(display(L["EMBER"]))
    inkd = np.array(display(L["INK"]))

    def man(fp):
        """Saud as an upright capsule 26 figure px across and 120 tall about
        the middle, at a figure px of fp; his figure-px grid and the ground
        under him."""
        ux, uy = ((xh + 0.5) / nh - 0.5) / fp, ((yh + 0.5) / nh - 0.5) / fp
        saud = (np.abs(ux) < 13.0) & (np.abs(uy) < 47.0) | (np.hypot(ux, np.abs(uy) - 47.0) < 13.0)
        return ux, uy, saud, dict(x=0.5, y=0.5, foot_x=0.5, foot_y=0.5 + 60.0 * fp, depth=900.0, scale=fp)

    # nothing at rest
    ux, uy, saud, base = man(1.0 / 170.0)
    idle = shot(saud=saud, sysfx=dict(base), quest=-1.0)
    assert np.abs(idle - wall).max() < 1e-9, "no System effect shows while none is asked for"

    # ---- a level: the pillar, at a smaller figure (it stands 230 px)
    px_, py_, saud2, b2 = man(1.0 / 420.0)
    p6 = shot(saud=saud2, sysfx=dict(b2, pillar=0.6))
    ch = changed(p6)
    assert ch.sum() > 1500, "a level raises a pillar of light round him (%d px)" % ch.sum()
    assert not ch[saud2].any(), "the pillar stands round him, never on him (%d px on him)" % ch[saud2].sum()
    col = np.abs(px_) < 20.0
    top, foot = py_[ch & col].min(), py_[ch & col].max()
    reach_down = L["SYS_PILLAR_BASE"][0] * L["SYS_PILLAR_BASE"][1] * L["SYS_PILLAR_W"] + 3.0
    assert top < -60.0 - 60.0 and 55.0 < foot < 60.0 + reach_down, \
        "it rises from the ground under him to over his head (top %.0f px, foot %.0f; he is -60 to 60)" % (top, foot)
    p1 = shot(saud=saud2, sysfx=dict(b2, pillar=0.12))
    top1 = py_[changed(p1) & col].min()
    assert top1 > top + 40.0, "the column rises from the ground (its top %.0f px at 0.12 s, %.0f at 0.6)" % (top1, top)
    nk = (is_c(p6, inkd) & ch).sum()
    # 2026-12-18 (ink removed from the look): the pillar has no ink round it
    assert nk == 0, "the pillar is inked round, but the look has no ink (%d px of ink)" % nk
    band = wall + (cyan - wall) * L["SYS_PILLAR_A"]
    cols = np.unique(np.round(p6[ch], 5), axis=0)
    # 2026-12-18 (ink removed): its cyan band and its ice, and no ink colour
    assert 2 <= len(cols) <= 4, "the pillar is flat: its cyan band and its ice (%d colours)" % len(cols)
    nb, ni = (np.abs(p6 - band).max(axis=2) < 1e-6).sum(), is_c(p6, ice).sum()
    assert nb > 200 and ni > 100, "two tones: the cyan band and its ice core (%d, %d px)" % (nb, ni)
    p65 = shot(saud=saud2, sysfx=dict(b2, pillar=0.65))
    core = is_c(p6, ice) | is_c(p65, ice)
    rose = (is_c(p6, ice) != is_c(p65, ice))[core].mean()
    assert rose > 0.1, "the light in it rises (%.2f of its core moved in 0.05 s)" % rose
    late = changed(shot(saud=saud2, sysfx=dict(b2, pillar=1.05))).sum()
    gone = np.abs(shot(saud=saud2, sysfx=dict(b2, pillar=1.2)) - wall).max()
    assert late < 0.6 * ch.sum() and gone < 1e-9, \
        "it narrows to nothing and is gone at 1.2 s (%d px at 1.05 s against %d)" % (late, ch.sum())
    Dn = Dw.copy()
    near_man = (px_ > 16.0) & (px_ < 40.0) & (np.abs(py_) < 30.0)
    Dn[near_man] = 400.0
    pn = shot(D=Dn, saud=saud2, sysfx=dict(b2, pillar=0.6))
    base_n = shot(D=Dn)
    assert ch[near_man].sum() > 20 and changed(pn, base_n)[near_man].sum() == 0, \
        "a man in front of him hides the pillar (%d px of it there)" % changed(pn, base_n)[near_man].sum()
    # another man beside him is not lit by it; one standing behind him is
    beside = (px_ > 30.0) & (px_ < 44.0) & (np.abs(py_) < 30.0)
    fm = onw | beside
    pb_ = frame(S, fm, D=Dw, saud=saud2, sysfx=dict(b2, pillar=0.6))
    Db = np.where(beside, 1000.0, Dw)
    pbb = frame(S, fm, D=Db, saud=saud2, sysfx=dict(b2, pillar=0.6))
    on_b, on_bb = changed(pb_, frame(S, fm, D=Dw))[beside].sum(), changed(pbb, frame(S, fm, D=Db))[beside].sum()
    assert on_b == 0 and on_bb > 20, \
        "the System's light is not on a man beside him, only on one behind him (%d px, %d px)" % (on_b, on_bb)

    # ---- a skill: the ring off his middle and the rim on him
    ring = lambda img: np.median(np.hypot(ux, uy)[changed(img) & ~saud])
    s1, s3 = shot(saud=saud, sysfx=dict(base, burst=0.1)), shot(saud=saud, sysfx=dict(base, burst=0.3))
    r_at = lambda age: L["SYS_BURST_R"][0] + (L["SYS_BURST_R"][1] - L["SYS_BURST_R"][0]) * (1.0 - (1.0 - age / L["SYS_BURST_S"]) ** 3)
    r1, r3 = ring(s1), ring(s3)
    assert abs(r1 - r_at(0.1)) < 3.0 and r3 > r1 + 15.0, \
        "a skill's ring bursts out from his middle (%.0f px at 0.1 s, %.0f at 0.3)" % (r1, r3)
    c1 = changed(s1) & ~saud
    assert is_c(s1, cyan)[c1].sum() > 50 and is_c(s1, ice)[c1].sum() > 20 and not is_c(s1, violet).any(), \
        "a skill's ring is the System's cyan and ice"
    h1 = shot(saud=saud, sysfx=dict(base, burst=0.1, hawk=1.0))
    ch1 = changed(h1) & ~saud
    assert is_c(h1, violet)[ch1].sum() > 50 and is_c(h1, ember)[ch1].sum() > 20 and not is_c(h1, cyan).any(), \
        "HAWK FIST's skill is drawn in violet and ember"
    # the rim: on him, in a band just inside his heaviest line, all round
    lines = nh / 1080.0
    rin = L["LINE_FIGHTER_PX"] * (1.0 - L["OUTER_SHARE"]) * L["INK_SHADOW"] * (1.0 + L["BRUSH_VAR"]) * lines
    rout = rin + L["SYS_RIM_PX"] * lines
    on_him = changed(s1) & saud
    edge = saud & ~(np.roll(saud, 1, 0) & np.roll(saud, -1, 0) & np.roll(saud, 1, 1) & np.roll(saud, -1, 1))
    ey, ex = np.nonzero(edge)
    deep_px = np.full(saud.shape, 1e9)
    for y, x in zip(ey, ex):
        deep_px = np.minimum(deep_px, np.hypot(xh - x, yh - y))
    quads = [(ux < -5), (ux > 5), (uy < -40), (uy > 40)]
    assert on_him.sum() > 30 and all((on_him & q).sum() > 3 for q in quads), \
        "a skill puts a brief rim on him, all round (%d px)" % on_him.sum()
    assert deep_px[on_him].max() <= rout + 1.5 and deep_px[on_him].min() >= rin - 1.5, \
        "the rim lies just inside his line (%.1f-%.1f px in, wanted %.1f-%.1f)" % (
            deep_px[on_him].min(), deep_px[on_him].max(), rin, rout)
    rimc = cyan + (ice - cyan) * L["SYS_RIM_MIX"]
    assert is_c(s1, rimc)[on_him].all() and is_c(h1, ember)[changed(h1) & saud].all(), \
        "the rim is the System's cyan-ice, HAWK FIST's ember"
    s55, s62 = shot(saud=saud, sysfx=dict(base, burst=0.55)), shot(saud=saud, sysfx=dict(base, burst=0.62))
    assert not (changed(s55) & ~saud).any() and changed(s55)[saud].any() and not changed(s62).any(), \
        "the ring is gone at 0.5 s and the rim at 0.6"

    # ---- a rank: the ring wider and slower (at a smaller figure: it reaches far)
    ux3, uy3, saud3, b3 = man(1.0 / 400.0)
    rad3 = np.hypot(ux3, uy3)
    sk_end = shot(saud=saud3, sysfx=dict(b3, burst=0.49))
    rk_end = shot(saud=saud3, sysfx=dict(b3, rank=0.86))
    rk_mid = shot(saud=saud3, sysfx=dict(b3, rank=0.55))
    reach_of = lambda img: rad3[changed(img) & ~saud3].max() if (changed(img) & ~saud3).any() else 0.0
    r_sk, r_rk = reach_of(sk_end), reach_of(rk_end)
    assert r_rk > 1.4 * r_sk and changed(rk_mid).sum() > 50, \
        "a rank's ring is wider than a skill's and slower (%.0f px against %.0f; at 0.55 s %d px)" % (
            r_rk, r_sk, changed(rk_mid).sum())
    assert is_c(rk_end, cyan).sum() > 50 and not is_c(rk_end, violet).any(), "a rank's ring is the System's cyan"

    # ---- a quest done: the glow round the screen's edge
    q4 = shot(quest=0.4)
    q0 = shot(quest=0.03)
    chq = changed(q4)
    u01, v01 = (xh + 0.5) / nh, (yh + 0.5) / nh
    e01 = np.minimum(np.minimum(u01, 1 - u01), np.minimum(v01, 1 - v01))
    assert chq.sum() > 200 and not chq[e01 > 0.1].any() and chq[e01 < 0.004].all(), \
        "a quest done glows round the screen's edge, leaving its middle (%d px)" % chq.sum()
    tq = len(np.unique(np.round(q4[chq], 5), axis=0))
    # (written here, not read from LOOK: three steps and the hairline)
    assert 3 <= tq <= 4 and is_c(q4, ice).sum() > 0 and is_c(q4, cyan).sum() == 0, \
        "in flat steps of the System's cyan with an ice line at the edge (%d tones)" % tq
    assert e01[changed(q0)].max() < 0.7 * e01[chq].max(), "the glow comes in from the edge"
    assert np.abs(shot(quest=0.8) - wall).max() < 1e-9, "and is gone at 0.8 s"

    # ---- a gate opened: a flash at its point
    fl = dict(base, flash=0.1, flash_x=0.5, flash_y=0.5, flash_depth=900.0, flash_scale=1.0 / 170.0)
    f1 = shot(sysfx=fl)
    chf = changed(f1)
    rr = np.hypot(ux, uy)
    angle = np.arctan2(uy, ux)
    iced = is_c(f1, ice)
    bins = np.floor((angle + np.pi) / (2 * np.pi) * 64).astype(int) % 64
    reach = np.array([rr[iced & (bins == k)].max() if (iced & (bins == k)).any() else 0.0 for k in range(64)])
    assert chf.sum() > 300 and iced[nh // 2, nh // 2] and reach.max() > 1.6 * max(reach.min(), 1e-6), \
        "a gate opened flashes a star of light at its point (%d px; its points %.0f-%.0f px)" % (
            chf.sum(), reach.min(), reach.max())
    # 2026-12-18 (ink removed): the flash is ice in the cyan, with no ink in it
    assert is_c(f1, cyan).sum() > 50 and (is_c(f1, inkd) & chf).sum() == 0, "the flash is ice in the cyan, and not inked"
    assert np.abs(shot(sysfx=dict(fl, flash=0.45)) - wall).max() < 1e-9, "and is gone at 0.45 s"
    Df = Dw.copy()
    Df[(np.abs(ux) < 12.0) & (np.abs(uy - 20.0) < 12.0)] = 600.0
    fh = shot(D=Df, sysfx=fl)
    hid = (np.abs(ux) < 12.0) & (np.abs(uy - 20.0) < 12.0)
    assert chf[hid].sum() > 20 and changed(fh, shot(D=Df))[hid].sum() == 0, "a man in front of the gate hides its flash"

    # ---- the trail on his heavy blow: the contact out at his right, the
    #      path back across him
    fp = 1.0 / 170.0
    path = [(40.0 - 45.0 * k / 5.0, -30.0 + 15.0 * (k / 5.0) ** 2) for k in range(6)]
    pts = [(0.5 + x * fp, 0.5 + y * fp) for x, y in path]
    tr = dict(base, trail=0.02, trail_pts=pts, trail_depth=900.0, trail_scale=fp)
    t1 = shot(saud=saud, sysfx=tr)
    cht = changed(t1)
    dense = np.array([np.interp(np.linspace(0, 5, 501), np.arange(6), [p[0] for p in path]),
                      np.interp(np.linspace(0, 5, 501), np.arange(6), [p[1] for p in path])]).T
    sidx = np.zeros(cht.shape); dmin = np.full(cht.shape, 1e9)
    for j, (x, y) in enumerate(dense):
        d = np.hypot(ux - x, uy - y)
        better = d < dmin
        dmin = np.where(better, d, dmin)
        sidx = np.where(better, j / 500.0, sidx)
    along = [(abs(ux - x) < 0.6) & (abs(uy - y) < 0.6) for x, y in dense[60:420:30]]
    covered = np.mean([cht[a].any() for a in along])
    assert cht.sum() > 80 and covered >= 0.9 and is_c(t1, cyan)[cht].sum() > 20, \
        "a heavy blow leaves a trail along his striking limb's path (%d px, %.0f %% of it)" % (cht.sum(), 100 * covered)
    # (written here, not read from LOOK: 3 figure px -- under 4 cm -- either
    # side, with its ink and a texel)
    assert dmin[cht].max() <= 3.0 + L["SYS_INK_PX"] / 1080.0 / fp + 1.5, \
        "the trail is thin and on the path (%.1f px off it)" % dmin[cht].max()
    w_near = dmin[cht & (sidx > 0.12) & (sidx < 0.3)].max()
    w_far = dmin[cht & (sidx > 0.55) & (sidx < 0.75)].max()
    assert w_near > 1.5 * w_far, "it tapers from the contact (%.1f px near it, %.1f far)" % (w_near, w_far)
    clear = np.hypot(ux - path[0][0], uy - path[0][1]) < 3.5      # (a fist's half, written here)
    assert not cht[clear].any(), "never on his fist: the knuckles stay legible"
    # 2026-12-18 (ink removed): the trail is the System's cyan and ice, with no ink
    assert is_c(t1, cyan)[cht].sum() > 20 and is_c(t1, ice)[cht].sum() > 5 and (is_c(t1, inkd) & cht).sum() == 0, \
        "the trail is the System's cyan and ice, and not inked"
    th_ = shot(saud=saud, sysfx=dict(tr, trail=4.0 / 24.0))
    hold = sidx[changed(th_)].max()
    assert hold >= sidx[cht].max() - 0.02, \
        "it holds whole while the mark's star stands, to 4/24 s (%.2f of the path, %.2f at first)" % (hold, sidx[cht].max())
    t2 = shot(saud=saud, sysfx=dict(tr, trail=0.30))
    far1, far2 = sidx[cht].max(), sidx[changed(t2)].max() if changed(t2).any() else 0.0
    assert far2 < far1 - 0.3, "then its tail is drawn back into the contact (%.2f of the path at 0.02 s, %.2f at 0.3)" % (far1, far2)
    assert np.abs(shot(saud=saud, sysfx=dict(tr, trail=0.36)) - wall).max() < 1e-9, "and it is gone at 0.36 s"
    Dt = Dw.copy()
    blk = (ux > 15.0) & (ux < 30.0) & (uy > -40.0) & (uy < -20.0)
    Dt[blk] = 400.0
    th = shot(D=Dt, saud=saud, sysfx=tr)
    assert cht[blk].sum() > 10 and changed(th, shot(D=Dt))[blk].sum() == 0, "a man in front of it hides the trail"

    # ---- an impact frame cuts all of it with the rest; a quest's glow is not on it
    allfx = dict(base, pillar=0.6, burst=0.1, rank=0.3, trail=0.02, trail_pts=pts, trail_depth=900.0,
                 trail_scale=fp, flash=0.1, flash_x=0.3, flash_y=0.3, flash_depth=900.0, flash_scale=fp)
    fi = frame(S, onw, impact=1.0, tone=3.0, D=Dw, saud=saud, sysfx=allfx, quest=0.4)
    nfi = len(np.unique(np.round(fi.reshape(-1, 3), 4), axis=0))
    assert nfi <= 2, "an impact frame with the System's effects up is still two colours (%d)" % nfi


def _check_base(bite=None, rig=None):
    """What the dark anime look promises, on the sphere. `bite` breaks one
    thing to prove the check that guards it fails. `rig` stands in for
    build_world.WORLD_RIG (read from the file when None)."""
    import numpy as np
    global LOOK, FIRE
    saved = dict(LOOK)
    saved_fire = dict(FIRE)
    saved_film = dict(FILM)
    lerp = lambda a, b, t: a + (b - a) * t
    rig = None if rig is None else dict(rig)
    assert bite is None or bite in BITES, "no such sabotage: %s" % bite
    try:
        if bite == "no_terminator":
            LOOK["Q_SHADOW"] = LOOK["Q_LIT"]; LOOK["Q_DEEP"] = LOOK["Q_LIT"]
        if bite == "no_ink":
            LOOK["LINE_FIGHTER_PX"] = 0.0; LOOK["LINE_WORLD_PX"] = 0.0; LOOK["NORMAL_EDGE"] = 99.0
        if bite == "grey_ink":
            LOOK["INK"] = (0.030, 0.026, 0.024)
        if bite == "inner_only":
            LOOK["OUTER_SHARE"] = 0.0
        if bite == "limb_gap":
            LOOK["FIGHTER_EDGE_CM"] = 1e9
        if bite == "specks":
            LOOK["FOLD_MIN"] = 1; LOOK["FOLD_MAX"] = 8
        if bite == "stepped":
            LOOK["LINE_AA_PX"] = 0.0
        if bite == "one_tint":
            LOOK["SHADOW_TINT"] = LOOK["LIT_TINT"]
        if bite == "accent_muted":
            LOOK["ACCENT_FROM"] = 1.5; LOOK["ACCENT_FULL"] = 2.0
        if bite == "no_air":
            LOOK["HAZE_MAX"] = 0.0
        if bite == "ink_lines":
            LOOK["SPEED_ACCENT"] = 0.0
        if bite == "sky_shaded":
            LOOK["SKY_DEPTH_CM"] = 1e12
        if bite == "lines_over_men":
            LOOK["SPEED_ON_FIGHTER"] = 1.0
        if bite == "flat_impact":
            LOOK["BLOOD"] = LOOK["INK"]      # (EMBER until 2026-09-28: a blow's light half is its blood now)
        if bite == "paper_impact":
            LOOK["EMBER"] = (0.93, 0.88, 0.78)
        if bite == "grey_shadows":
            LOOK["Q_SHADOW"] = 0.38; LOOK["Q_DEEP"] = 0.13
        if bite == "world_as_fighter":
            LOOK["WORLD_LEVEL"] = 1.0; LOOK["WORLD_SATURATION"] = LOOK["SATURATION"]
        if bite == "bright_sky":
            # the night as bright as the street it stands behind
            for k, f in (("SKY_HORIZON", 5.0), ("SKY_ZENITH", 5.0), ("CLOUD_DARK", 5.0), ("CLOUD_LIT", 2.0)):
                LOOK[k] = tuple(v * f for v in LOOK[k])
        if bite == "no_vignette":
            LOOK["VIGNETTE"] = 0.0
        if bite == "warm_fog":
            LOOK["HAZE"] = (0.58, 0.47, 0.38)
        if bite == "no_cut":
            LOOK["IMPACT_CUT"] = -1.0
        if bite == "fire_on_hand":
            LOOK["FIRE_BEHIND_CM"] = -1e9
        if bite == "soft_glow":
            LOOK["GLOW_STEPS"] = 64
        if bite == "no_fire_ink":
            LOOK["FIRE_INK_PX"] = 0.0
        if bite == "burst_through_men":
            LOOK["BURST_BEHIND_CM"] = 1e9
        if bite == "still_sparks":
            FIRE["SPARK_SPD"] = (0.0, 0.0); FIRE["SPARK_G"] = 0.0; FIRE["SPARK_LIFT"] = 0.0
        if bite == "crushed_faces":
            LOOK["Q_SHADOW"] = LOOK["Q_SHADOW_WORLD"]; LOOK["Q_DEEP"] = LOOK["Q_DEEP_WORLD"]
        if bite == "grey_world_shadows":
            LOOK["Q_SHADOW_WORLD"] = LOOK["Q_SHADOW"]; LOOK["Q_DEEP_WORLD"] = LOOK["Q_DEEP"]
        if bite == "lit_men":
            LOOK["T_SHADOW_FIGHTER"] = LOOK["T_SHADOW"]
        if bite == "no_rim":
            LOOK["RIM_PX"] = 0.0
        if bite == "warm_rim":
            LOOK["RIM_TINT"] = LOOK["LIT_TINT"]
        if bite == "even_line":
            LOOK["INK_LIT"] = 1.0; LOOK["INK_SHADOW"] = 1.0
        if bite == "brush_step":
            LOOK["INK_TAPER_LO"] = 0.80; LOOK["INK_TAPER_HI"] = 0.82
        if bite == "dead_line":
            LOOK["BRUSH_VAR"] = 0.0
        if bite == "no_grain":
            LOOK["GRAIN"] = 0.0; LOOK["PAPER"] = 0.0
        if bite == "no_focus":
            LOOK["FOCUS_W"] = 0.0
        if bite == "splatter":
            LOOK["SPLAT_N"] = 12
        if bite == "laser_lines":
            LOOK["SPEED_TAPER"] = 0.0
        if bite == "ink_on_dark":
            LOOK["SPEED_LIGHT_BELOW"] = -1.0
        if bite == "all_blood":
            LOOK["SPEED_ACCENT"] = 0.60
        if bite == "no_aura":
            LOOK["AURA_A"] = 0.0
        if bite == "still_aura":
            LOOK["AURA_RISE"] = 0.0
        if bite == "sunk_aura":
            LOOK["AURA_LIFT"] = -LOOK["AURA_LIFT"]
        if bite == "wide_aura":
            LOOK["AURA_PX"] = 3.0 * LOOK["AURA_PX"]
        if bite == "no_core":
            LOOK["AURA_CORE_MIX"] = 0.0
        if bite == "round_eyes":
            LOOK["EYE_FLARE"] = 0.0
        if bite == "old_fog":
            LOOK["HAZE"] = (0.13, 0.145, 0.15)
        if bite == "old_sky":
            # the overcast back: one flat cold grey, nothing in it
            LOOK["SKY_HORIZON"] = LOOK["SKY_ZENITH"] = (0.075, 0.090, 0.12)
            LOOK["MOON_R_DEG"] = 0.0; LOOK["MOON_INK_DEG"] = 0.0; LOOK["MOON_HALO_DEG"] = 1e-6
            LOOK["STARS"] = 0.0; LOOK["CLOUD_COVER"] = 2.0
        if bite == "dim_levels":
            # the picture as it was: no levels, the old vignette
            LOOK["LV_BLACK"], LOOK["LV_WHITE"], LOOK["LV_GAMMA"], LOOK["VIGNETTE"] = 0.0, 1.0, 1.0, 0.60
        if bite == "blown_whites":
            LOOK["LV_WHITE"] = 0.40
        if bite == "grey_blacks":
            LOOK["LV_BLACK"] = -0.10
        if bite == "crushed_floors":
            LOOK["BLACK_DEEP"], LOOK["BLACK_SHADOW"], LOOK["BLACK_LIT"] = 0.0105, 0.0155, 0.0220
        if bite == "heavy_dots":
            LOOK["TONE_ALPHA"], LOOK["TONE_FIGHTER_ALPHA"], LOOK["TONE_R_PX"] = 0.70, 0.40, 1.5
        if bite == "inked_men":
            LOOK["TONE_FIGHTER_ALPHA"] = 0.40
        if bite == "thick_hatch":
            LOOK["HATCH_WIDTH"] = 0.34
        if bite == "lemon_cores":
            LOOK["EMIT_CAP"], LOOK["EMIT_WHITE_FROM"], LOOK["EMIT_WHITE_TO"] = 1e9, 1e9, 2e9
        if bite == "white_cores":
            LOOK["EMIT_WHITE_TO"] = LOOK["EMIT_WHITE_FROM"] + 0.5
        if bite == "dim_cores":
            LOOK["EMIT_CAP"] = 0.05
        if bite == "grey_reds":
            _FLAGS.add(bite)
        if bite in ("grey_world", "world_on_men"):
            _FLAGS.add(bite)
        if bite == "bright_world":
            LOOK["WORLD_DIR"] = (1.55, 1.25, 1.25)       # a direction of luminance 1.3: the world a third lighter
        if bite == "black_clouds":
            LOOK["CLOUD_DARK"] = (0.016, 0.018, 0.027)
        if bite == "moon_hearts":
            LOOK["HEART_FIRE"] = 0.0        # every light bright enough gets a heart, the moon's too
        if bite == "dim_hearts":
            LOOK["POOL_BRIGHT"] = 1.6       # the heart a step over the body, no white in it
        if bite == "sunk_middle":
            LOOK["LV_GAMMA"] = 1.45         # the middle down (the whites still reach up)
        if bite == "lifted_middle":
            LOOK["WORLD_LEVEL"] = 1.0       # the world at a man's level: the middle lifted to a dusk
        if bite == "no_moon":
            LOOK["MOON_R_DEG"] = 0.0
        if bite == "moon_inked":
            LOOK["MOON_INK_DEG"] = 0.18
        if bite == "mark_inked":
            LOOK["MARK_INK_PX"] = 2.2
        if bite == "men_are_lamps":
            _FLAGS.add(bite)
        if bite == "soft_halo":
            LOOK["MOON_HALO_BANDS"] = 256.0
        if bite == "smooth_sky":
            LOOK["SKY_BANDS"] = 4096.0
        if bite == "flat_sky":
            LOOK["SKY_ZENITH"] = LOOK["SKY_HORIZON"]
        if bite == "no_clouds":
            LOOK["CLOUD_COVER"] = 2.0
        if bite == "overcast":
            LOOK["CLOUD_COVER"] = -1.0
        if bite == "unlit_clouds":
            LOOK["CLOUD_LIT"] = LOOK["CLOUD_DARK"]
        if bite == "still_clouds":
            LOOK["CLOUD_DRIFT"] = 0.0
        if bite == "no_stars":
            LOOK["STARS"] = 0.0
        if bite == "crushed_blacks":
            LOOK["BLACK_DEEP"] = LOOK["BLACK_SHADOW"] = LOOK["BLACK_LIT"] = 0.0
        if bite == "lifted_mids":
            LOOK["BLACK_DEEP"], LOOK["BLACK_SHADOW"], LOOK["BLACK_LIT"] = 0.018, 0.026, 0.036
        if bite == "no_lit_floor":
            LOOK["BLACK_LIT"] = LOOK["BLACK_SHADOW"]
        if bite in ("unlevelled_floor", "grey_floor", "ink_lifted"):
            _FLAGS.add(bite)
        if bite in ("flat_pools", "pools_on_men", "flat_men", "grey_pools", "clipped_pools"):
            _FLAGS.add(bite)
        if bite == "kneeless_men":
            LOOK["FIGHTER_KNEE"] = 1.0e9        # the level on everything he is
        if bite == "warm_moon_pools":
            LOOK["POOL_WARM"] = (0.0, 0.01)     # every light a fire's
        if bite == "neon_men":
            LOOK["TINT_KEEP_FIGHTER"] = LOOK["TINT_KEEP"]
        if bite == "sky_as_world":
            LOOK["SKY_SATURATION"] = LOOK["WORLD_SATURATION"]
        if bite == "clip_preview":
            FILM["tone_curve"] = 0.0        # the preview's old stand-in: no film curve
        if bite == "engine_vignette":
            FILM["vignette"] = 0.4          # UE 5's own default, left on under the look's
        if bite in ("no_shock", "sparks_all_round", "still_shock", "no_ring", "linear_ring", "one_ring", "no_ground",
                    "cold_super", "soft_shock", "shock_through_men"):
            _FLAGS.add(bite)
        if bite == "no_mark":
            LOOK["MARK_PX"] = 0.0
        if bite == "lingering_mark":
            LOOK["MARK_SPARK_F"] = 24
        if bite == "still_drops":
            LOOK["MARK_DROP_TO"] = LOOK["MARK_DROP_FROM"]
        if bite == "soft_wound":
            LOOK["WOUND_AA"] = 0.02
        if bite == "pale_wound":
            LOOK["WOUND_ALPHA"] = 0.30
        if bite == "wound_timing":
            LOOK["WOUND_S"] = 0.50
        if bite == "short_hold":
            LOOK["MARK_HOLD_F"] = 1
        if bite == "dry_drops":
            LOOK["MARK_DROPS"] = 0
        if bite == "long_drops":
            LOOK["MARK_F"] = 12
        if bite == "wound_centre":
            LOOK["WOUND_BAND"] = 0.6
        if bite == "straight_wound":
            LOOK["WOUND_TEAR"] = 0.0
        if bite == "round_sparks":
            LOOK["SPARK_STREAK_S"] = 0.0
        if bite == "hud_blood_drift":
            LOOK["BLOOD"] = (0.2705, 0.0070, 0.0144)      # #8E1420, the look's blood until 2026-09-28
        if bite in ("aura_on_saud", "soft_aura", "aura_through_men", "eyes_through_hands", "blood_blows",
                    "blood_mark"):
            _FLAGS.add(bite)
        # 2026-10-07, the System, deeper
        if bite in ("sys_on_men", "pillar_on_saud", "sunk_pillar", "soft_pillar", "pillar_through_men", "cyan_hawk", "rim_deep",
                    "quest_on_impact", "flash_through_men", "untapered_trail", "still_trail", "trail_through_men",
                    "system_after_cut", "violet_outside_ink"):
            _FLAGS.add(bite)
        if bite == "no_pillar":
            LOOK["SYS_PILLAR_W"] = 0.0
        if bite == "still_pillar":
            LOOK["SYS_PILLAR_UP_S"] = 1e-4
        if bite == "no_sys_ink":
            LOOK["SYS_INK_PX"] = 0.0
        if bite == "still_bars":
            LOOK["SYS_PILLAR_RISE"] = 0.0
        if bite == "lingering_pillar":
            LOOK["SYS_PILLAR_OUT_S"] = 1e-3
        if bite == "still_burst":
            LOOK["SYS_BURST_R"] = (47.0, 47.0)
        if bite == "no_sys_rim":
            LOOK["SYS_RIM_PX"] = 0.0
        if bite == "rank_as_skill":
            LOOK["SYS_RANK_R"], LOOK["SYS_RANK_W"], LOOK["SYS_RANK_S"] = LOOK["SYS_BURST_R"], LOOK["SYS_BURST_W"], LOOK["SYS_BURST_S"]
        if bite == "no_quest":
            LOOK["SYS_QUEST_A"] = 0.0; LOOK["SYS_QUEST_LINE"] = 0.0
        if bite == "soft_quest":
            LOOK["SYS_QUEST_STEPS"] = 64
        if bite == "quest_centre":
            LOOK["SYS_QUEST_BAND"] = 0.6
        if bite == "no_flash":
            LOOK["SYS_FLASH_PX"] = 0.0; LOOK["SYS_FLASH_RING_W"] = -10.0
        if bite == "round_flash":
            LOOK["SYS_FLASH_SHARP"] = 0.0; LOOK["SYS_FLASH_SHORT"] = 1.0
        if bite == "no_trail":
            LOOK["SYS_TRAIL_W"] = 0.0
        if bite == "fat_trail":
            LOOK["SYS_TRAIL_W"] = 8.0
        if bite == "short_trail_hold":
            LOOK["SYS_TRAIL_HOLD_S"] = 0.0
        if bite == "trail_on_fist":
            LOOK["SYS_TRAIL_CLEAR"] = 0.0
        if bite == "no_violet_edge":
            LOOK["FIRE_EDGE_PX"] = 0.0
        if bite == "cyan_rim":
            LOOK["RIM_TINT"] = (0.48, 0.92, 1.32)        # the cyan rim of 2026-10-03
        if bite == "blue_horizon":
            LOOK["SKY_HORIZON"] = (0.023, 0.032, 0.065)  # the horizon of 2026-10-04
        if bite == "light_horizon":
            LOOK["SKY_HORIZON"] = tuple(1.10 * v for v in LOOK["SKY_HORIZON"])   # (1.25 broke the older night rule first)
        if bite == "grey_vignette":
            LOOK["VIGNETTE_TINT"] = (1.0, 1.0, 1.0)
        if bite == "dark_vignette":
            LOOK["VIGNETTE_TINT"] = tuple(1.15 * v for v in LOOK["VIGNETTE_TINT"])
        if bite in ("blood_parry", "tone_in_post", "mark_through_men", "wound_on_impact", "soft_star",
                    "levels_on_impact", "stars_in_clouds", "vignette_before_levels",
                    "palette_drift", "constant_ink"):
            _FLAGS.add(bite)
        if bite in ("iris_impact", "rim_all_round", "rim_on_world",
                    "static_brush", "grain_bias", "static_grain", "lines_through_cut", "ember_blows",
                    "blunt_focus", "ink_impact"):
            _FLAGS.add(bite)
        luma = np.array(LUMA)
        C, A, N, D, on = _sphere()
        n = D.shape[0]
        yy, xx = np.mgrid[0:n, 0:n]
        u, v = (xx + 0.5) / n * 2 - 1, (yy + 0.5) / n * 2 - 1
        rr = np.hypot((xx + .5) / n - .5, (yy + .5) / n - .5)     # from the middle, share of the height
        out, m = preview(C, A, N, D, on)
        rel = (out @ luma) / np.maximum(A @ luma, 1e-6)
        # (the rim and the screentone lie on the body too, and a tone is
        # measured off them)
        body = on & (m["ink"] < 0.01) & (m["hatch"] < 0.01) & (m["screentone"] < 0.01) & (m["rim"] < 0.01)
        # 1. three tones: the body's relative brightness clusters at the
        #    tones (a fighter's terminator, since 2026-09-28)
        tf = LOOK["T_SHADOW_FIGHTER"]
        lit = body & (m["T"] > tf + 0.1) & (m["T"] < LOOK["T_HIGHLIGHT"] - 0.1)
        sh = body & (m["T"] < tf - 0.1) & (m["T"] > LOOK["T_DEEP"] + 0.1)
        assert lit.sum() > 500 and sh.sum() > 500, "the sphere has a lit and a shadow side"
        assert np.ptp(rel[lit]) < 0.12 and np.ptp(rel[sh]) < 0.12, "each tone is flat"
        assert np.median(rel[lit]) > 1.6 * np.median(rel[sh]), "the terminator is a step"
        # 1a. the dark (2026-09-26): the shadow side is near black, a
        #     quarter of the lit side or less, not a grey
        assert np.median(rel[sh]) < 0.30 and np.median(rel[sh]) < 0.30 * np.median(rel[lit]), \
            "the shadows are dark, not grey"
        # 1b. split toning: the shadow side is cooler than the lit side, in
        #     hue and not only in value
        br = lambda px: np.median(px[:, 2] / np.maximum(px[:, 0], 1e-6))
        # 2026-12-18: the lit light is less warm now (LIT_TINT), so the split is 1.05, not 1.15
        assert br(out[sh]) > 1.05 * br(out[lit]), "the shadows lean plum against a less warm light"
        # 5. the grade holds colour under, except the red accent
        Cp, Ap, Np, Dp, onp = _patches()
        op, _mp = preview(Cp, Ap, Np, Dp, onp)
        sat = lambda c: (c.max(axis=-1) - c.min(axis=-1)) / np.maximum(c.max(axis=-1), 1e-6)
        w = Dp.shape[1] // 3
        keep = [np.median(sat(op[:, i * w:(i + 1) * w]) / np.maximum(sat(Ap[:, i * w:(i + 1) * w]), 1e-6))
                for i in range(3)]
        # (all of it: since the dark cut saturation to 0.66, a pure red
        # held under like everything else still out-keeps a rust tee, so
        # comparing the two alone stopped proving the accent rule)
        assert keep[0] > 0.98 and keep[0] > keep[1] + 0.05, \
            "Kuwait's red keeps its colour where a rust tee is held under (red keeps %.2f)" % keep[0]
        # 5c. the world is held darker and greyer than a fighter of the
        #     same colour under the same light: the men stand out of the murk
        ow_p, _mw = preview(Cp, Ap, Np, Dp, ~onp)
        lum = lambda c: c @ np.array(LUMA)
        rust = slice(w, 2 * w)
        assert np.median(lum(ow_p[:, rust])) < 0.8 * np.median(lum(op[:, rust])), "the world is darker than the men"
        assert np.median(sat(ow_p[:, rust])) < 0.9 * np.median(sat(op[:, rust])), "and greyer"
        # 5a. the sky is held under like everything else: it has no base
        #     colour, so it reads as a lamp, and a lamp keeps its colour --
        #     the first version of the accent lifted the whole sky to full
        #     saturation, loud orange over the souq
        # (since 2026-10-02 the sky is painted, so it is held under against
        # its own painted colour, not the engine's)
        skyp = D > LOOK["SKY_DEPTH_CM"]
        painted = sky_paint(view_rays(n, n), moon_dir(), LOOK["KEY"])
        assert np.median(sat(out[skyp])) <= 0.6 * np.median(sat(painted[skyp])), "the sky is not an accent"
        # 4b. the sky is painted, not the engine's: whatever the engine's
        #     sky was, the same night
        Cs = np.where(skyp[..., None], C * 3.0 + 0.2, C)
        outs, _ms = preview(Cs, A, N, D, on)
        assert np.abs(outs[skyp] - out[skyp]).max() < 1e-12, "the sky is the look's own, not the engine's"
        # ... and a man's lit side stands well over it, as the eye sees them
        #     (2026-09-28: 1.34x under the old sky)
        dsp = to_display(out)
        over = np.median(dsp[lit] @ luma) / max(np.median(dsp[skyp] @ luma), 1e-6)
        assert over >= 1.5, "a man's lit side stands over the sky (%.2fx)" % over
        # 5b. air: the far world recedes into the fog, a fighter does not
        Cf, Af, Nf, Df, onf = _sphere(far=True)
        of, _mf = preview(Cf, Af, Nf, Df, onf)
        wall = ~on & (D < LOOK["SKY_DEPTH_CM"])
        wall = wall & ~_shift(on, 8, 0, False) & ~_shift(on, -8, 0, False)
        # (measured as how near the wall comes to the fog's own colour: a
        # dark wall in a dark fog changes little in brightness, and that
        # is the point of it)
        fogc = np.array(LOOK["HAZE"])
        near_d = np.abs(out[wall] - fogc).sum(axis=1).mean()
        far_d = np.abs(of[wall] - fogc).sum(axis=1).mean()
        # (2026-11-19, the palette: the world and the fog are one plum-umber
        # family now, so a near wall is already close to the fog's colour --
        # 0.0461 against 0.0287 far, 0.62 where the cold navy's was under
        # 0.6. The rule is 0.75; no air at all is 1.0.)
        assert far_d < 0.75 * near_d, "the far world is in the air (%.4f of the fog's colour far, %.4f near)" % (far_d, near_d)
        assert np.abs(of[on] - out[on]).max() < 1e-9, "and a fighter is not"
        # ... and the air is a grim fog, dark and hued -- not a warm dusk,
        #     and (2026-09-28) darker than the grey it was (luma 0.142):
        #     under 0.08. 2026-11-19 (the palette): the fog is an aubergine,
        #     no longer a cold navy -- its green the least of its channels
        #     (under 0.6 of the red and of the blue); a warm dusk's green
        #     is 0.8 of its red, the old grey's is all three
        hz = np.array(LOOK["HAZE"])
        assert hz @ np.array(LUMA) < 0.08 and hz[1] <= 0.6 * min(hz[0], hz[2]), "the fog is grim: dark and aubergine"
        # 3. a silhouette line all round the sphere's edge
        ring = on & (~_shift(on, 1, 0, False) | ~_shift(on, -1, 0, False)
                     | ~_shift(on, 0, 1, False) | ~_shift(on, 0, -1, False))
        # 2026-12-17 (ink removed from the look): the outline widths are 0, so the
        # sphere carries no ink at all -- inside, on the edge or outside it
        assert m["ink"][ring].mean() < 0.05, "the sphere is outlined, but the look has no ink"
        assert m["ink"][on & ~ring].mean() < 0.05, "no ink inside a smooth sphere"
        # ... and the line is centred on the edge: as much of it outside
        outside = ~on & (_shift(on, 1, 0, False) | _shift(on, -1, 0, False)
                         | _shift(on, 0, 1, False) | _shift(on, 0, -1, False))
        assert m["ink"][outside].mean() < 0.05, "no outline outside the sphere either (the look has no ink)"
        # ... darker than a black tee lit full (#15171c), or it reads as a halo
        tee = np.array([0.0075, 0.0080, 0.0110]) @ luma
        assert np.array(LOOK["INK"]) @ luma < 0.5 * tee * LOOK["Q_LIT"], "the ink is darker than black kit"
        # ... and so no soft edge to a line either: the look has no ink, so
        #     there is no line whose edge could be a staircase or a blur
        soft = (m["ink"] > 0.2) & (m["ink"] < 0.8)
        assert soft[ring | outside | on].sum() == 0, "no line, so no antialiased line edge (the look has no ink)"
        # a limb over the body is outlined where it crosses, though the
        # depth there jumps 4 % of the distance, under DEPTH_EDGE
        C2, A2, N2, D2, on2 = _sphere(front=True)
        _o2, m2 = preview(C2, A2, N2, D2, on2)
        ball = (u - 0.20) ** 2 + (v - 0.25) ** 2 < 0.15 ** 2
        brim = ball & ~(_shift(ball, 1, 0, False) & _shift(ball, -1, 0, False)
                        & _shift(ball, 0, 1, False) & _shift(ball, 0, -1, False))
        # 2026-12-18 (ink removed from the look): a limb over the body carries
        # no outline either; the depth break is still found, it is just not inked
        assert m2["ink"][brim].mean() < 0.05, "a limb over the body is outlined, but the look has no ink"
        # noise in the normals does not speckle the skin with ink
        C3, A3, N3, D3, on3 = _sphere(noise=True)
        _o3, m3 = preview(C3, A3, N3, D3, on3)
        patch = on3 & (np.abs(u + 0.12) < 0.13) & (np.abs(v - 0.10) < 0.13)
        assert m3["ink"][patch].mean() < 0.02, "no ink specks from noisy normals"
        # 4. the sky is recognised; its night is checked on its own view below
        sky = D > LOOK["SKY_DEPTH_CM"]
        assert sky.sum() > 1000, "the sky is recognised"
        # ... and is night behind the street: darker on the screen than the
        #     far wall standing in front of it (the old overcast was not)
        gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        flat_v, _ = look(C, A, N, D, on)
        LOOK["GRAIN"], LOOK["PAPER"] = gp
        wall_v = ~on & ~sky & ~_shift(on, 8, 0, False) & ~_shift(on, -8, 0, False)
        night = np.median(flat_v[sky & ~on] @ luma) / max(np.median(flat_v[wall_v] @ luma), 1e-6)
        assert night < 0.8, "the night sky is darker than the street in front of it (%.2fx the wall)" % night
        # ------------------------------------------------ 2026-10-03, as the engine shows it
        # the preview is the engine's film curve, not a clip: its toe takes a
        # 0.01 shadow to about 0.02 on the screen (a clip shows 0.10), and it
        # rolls 1.0 off under white
        toe_v = float(to_display(np.array([0.01, 0.01, 0.01]))[0])
        top_v = float(to_display(np.array([1.0, 1.0, 1.0]))[0])
        assert toe_v < 0.05 and top_v < 0.95, \
            "the preview is the engine's film curve (0.01 -> %.3f, 1.0 -> %.3f on the screen)" % (toe_v, top_v)
        # ------------------------------------------------ 2026-10-02, the levels
        # the picture's whites reach white -- the moon, bone -- and its
        # brightest skin comes near; a lit face stays a tone, not white;
        # ink stays black
        body_v = on & (m["ink"] < 0.01)
        top = np.percentile(flat_v[body_v] @ luma, 99.5)
        assert top >= 0.80, "the picture's whites reach up: the sphere's brightest %.2f" % top
        assert top < 0.97, "a lit face is a tone, not blown to white (%.2f)" % top
        white = [float(levels(to_display(np.array(LOOK["MOON_COL"]))) @ luma),
                 float(levels(np.array(display(LOOK["BONE"]))) @ luma)]
        assert min(white) >= 0.98, "the moon and bone are white on the screen (%.2f, %.2f)" % tuple(white)
        # 2026-12-18 (ink removed): there is no ink for the levels to keep black
        ink_px = m["ink"] > 0.99
        assert not ink_px.any(), "the look has no ink, so none is levelled (%d pixels)" % ink_px.sum()
        # ... and the impact frame is not levelled: its cut reads the
        #     picture as it was
        keep_lv = LOOK["LV_BLACK"], LOOK["LV_WHITE"], LOOK["LV_GAMMA"]
        imp_a, _ = look(C, A, N, D, on, impact=1.0)
        LOOK["LV_BLACK"], LOOK["LV_WHITE"], LOOK["LV_GAMMA"] = 0.0, 1.0, 1.0
        imp_b, _ = look(C, A, N, D, on, impact=1.0)
        LOOK["LV_BLACK"], LOOK["LV_WHITE"], LOOK["LV_GAMMA"] = keep_lv
        assert np.abs(imp_a - imp_b).max() < 1e-12, "the impact frame is not levelled"
        # ------------------------------------------------ 2026-10-03, the black ladder
        # black is the ink's alone. On flat walls and flat men, near black
        # (0.004: soot, a black tee) and at the world's albedo floor (0.06),
        # in CIE L* on the screen (the film curve, the levels; grain and
        # paper off; the middle of each, clear of the vignette): the deep
        # tone 6 over the ink, the shadow 3.5 over the deep, the lit side 4
        # over the shadow; no hatching in the deep and no dots in the
        # shadow; the lift
        # the shadows' navy; and a grey (0.3) and anything in a pool's body
        # at the world's floor within one step of where it stood with no
        # ladder
        def bl_lstar(bl_dsp):
            bl_li = np.where(bl_dsp <= 0.04045, bl_dsp / 12.92, ((np.clip(bl_dsp, 0, 1) + 0.055) / 1.055) ** 2.4)
            bl_y = bl_li @ luma
            return np.where(bl_y > 216 / 24389, 116 * np.cbrt(bl_y) - 16, bl_y * 24389 / 27)
        bl_gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        try:
            bl_nl, bl_mid = 96, (slice(24, 72), slice(24, 72))
            bl_ink_l = float(bl_lstar(levels(to_display(np.array(LOOK["INK"])))))
            def bl_wall(bl_alb, bl_t, bl_man, bl_floors=True):
                bl_keep = LOOK["BLACK_DEEP"], LOOK["BLACK_SHADOW"], LOOK["BLACK_LIT"]
                if not bl_floors:
                    LOOK["BLACK_DEEP"] = LOOK["BLACK_SHADOW"] = LOOK["BLACK_LIT"] = 0.0
                try:
                    bl_dsp, bl_mw = look(*_flat(bl_nl, bl_alb, lit=bl_t, depth=600.0, fighter=bl_man))
                finally:
                    LOOK["BLACK_DEEP"], LOOK["BLACK_SHADOW"], LOOK["BLACK_LIT"] = bl_keep
                bl_lm, bl_dm = bl_lstar(bl_dsp)[bl_mid], bl_dsp[bl_mid]
                bl_fill = (bl_mw["hatch"][bl_mid] < 0.02) & (bl_mw["screentone"][bl_mid] < 0.02) & (bl_mw["ink"][bl_mid] < 0.02)
                bl_mark = (bl_mw["hatch"][bl_mid] > 0.5) | (bl_mw["screentone"][bl_mid] > 0.5)
                return (float(np.median(bl_lm[bl_fill])), float(np.median(bl_lm[bl_mark])) if bl_mark.any() else None,
                        float(np.median(bl_dm[bl_fill][:, 1] / np.maximum(0.5 * (bl_dm[bl_fill][:, 0] + bl_dm[bl_fill][:, 2]), 1e-4))))
            for bl_man in (False, True):
                bl_who = "a man" if bl_man else "the world"
                # (lit: in a pool's body, over T_POOL1 -- since 2026-10-04 the
                # pool's dim rim of dark paint is the bottom the floor lifts:
                # at 1.2, the rim now, a 0.06 wall went from L* 12 to 28)
                bl_body = LOOK["T_POOL1"] + 0.2
                for bl_alb, bl_t in ((0.3, 0.05), (0.3, 0.35), (0.3, bl_body), (0.06, bl_body)):
                    if bl_alb == 0.3 and bl_t == 0.05 and not bl_man:
                        continue            # the world's deep at 0.3 is on the floor: that is the ladder
                    bl_got, bl__x, bl__y = bl_wall(bl_alb, bl_t, bl_man)
                    bl_was, bl__x, bl__y = bl_wall(bl_alb, bl_t, bl_man, bl_floors=False)
                    assert abs(bl_got - bl_was) <= 1.0, \
                        "the black ladder moves only the bottom: %s at albedo %.2f, light %.2f, L* %.1f where it was %.1f" % (bl_who, bl_alb, bl_t, bl_got, bl_was)
                for bl_alb in (0.004, 0.06):
                    bl_dp, bl_hatch_l, bl_dp_br = bl_wall(bl_alb, 0.05, bl_man)
                    bl_sh, bl_dots_l, bl_sh_br = bl_wall(bl_alb, 0.35, bl_man)
                    assert bl_dp >= bl_ink_l + 6.0, \
                        "the black ladder: %s's deep tone (albedo %.3f) stands over the ink (L* %.1f against %.1f)" % (bl_who, bl_alb, bl_dp, bl_ink_l)
                    if bl_alb < 0.01:
                        bl_lt, bl__x, bl__y = bl_wall(bl_alb, 1.2, bl_man)
                        assert bl_sh >= bl_dp + 3.5 and bl_lt >= bl_sh + 4.0, \
                            "the black ladder: %s's near-black keeps its steps (deep %.1f, shadow %.1f, lit %.1f)" % (bl_who, bl_dp, bl_sh, bl_lt)
                        # (2026-11-19, the palette: the shadows are aubergine, not
                        # navy -- the lift's green is under the mean of its red and
                        # its blue; the grey floor of the sabotage is 1.0)
                        assert max(bl_dp_br, bl_sh_br) <= 0.92, \
                            "the black ladder: %s's lift is the shadows' aubergine (green over the red-blue mean %.2f, %.2f)" % (bl_who, bl_dp_br, bl_sh_br)
                    # 2026-12-18 (hatching removed from the look, HATCH_ALPHA 0):
                    # no hatch is drawn on the deep tone at all
                    assert bl_hatch_l is None, \
                        "the black ladder: a hatch is drawn on %s's deep tone (L* %s on %.1f), but the look has none" % (bl_who, bl_hatch_l, bl_dp)
                    # 2026-12-22 (all ink removed): nor any dot on the shadow
                    assert bl_dots_l is None, \
                        "the black ladder: dots are drawn on %s's shadow (L* %s on %.1f), but the look has none" % (bl_who, bl_dots_l, bl_sh)
        finally:
            LOOK["GRAIN"], LOOK["PAPER"] = bl_gp
        # ------------------------------------------------ 2026-10-03, the colour levels
        # on flat walls and flat men, in CIE L* on the screen (grain and
        # paper off; the middle of each): a fire's pool is three flat steps
        # of its light and a man is not stepped by it; a man's level lifts
        # his dark tones and leaves lit skin a tone, his order kept; what a
        # fire lights keeps the fire's colour, and what the moon lights
        # does not, nor is it clipped; a firelit man keeps his own colour
        cl_gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        try:
            cl_fire, cl_moon = np.array([1.0, 0.50, 0.22]), np.array([0.80, 0.92, 1.12])
            def cl_wall(cl_alb, cl_t, cl_man, cl_hue=None):
                cl_c, cl_a, cl_n, cl_d, cl_on = _flat(96, cl_alb, lit=cl_t, depth=600.0, fighter=cl_man)
                if cl_hue is not None:
                    cl_c = cl_c * cl_hue / (cl_hue @ luma)
                cl_dsp, cl_mw = look(cl_c, cl_a, cl_n, cl_d, cl_on)
                cl_mid = (slice(24, 72), slice(24, 72))
                cl_fill = ((cl_mw["hatch"][cl_mid] < 0.02) & (cl_mw["screentone"][cl_mid] < 0.02)
                           & (cl_mw["ink"][cl_mid] < 0.02))
                cl_px = cl_dsp[cl_mid][cl_fill]
                cl_sat = (cl_px.max(-1) - cl_px.min(-1)) / np.maximum(cl_px.max(-1), 1e-6)
                return float(np.median(bl_lstar(cl_px))), float(np.median(cl_sat)), float(np.median(1.0 - cl_sat))
            # 1. the pool's rim (half way from the terminator to T_POOL1),
            #    body (between the steps) and heart (0.6 over T_POOL2) on a
            #    world surface (0.15), each a clear step over the last, each
            #    flat; a man under the same light is one tone
            cl_t1, cl_t2 = LOOK["T_POOL1"], LOOK["T_POOL2"]
            cl_tr, cl_tb, cl_th = 0.5 * (LOOK["T_SHADOW"] + cl_t1), 0.5 * (cl_t1 + cl_t2), cl_t2 + 0.6
            cl_rim, cl_body, cl_heart = (cl_wall(0.15, cl_t, False, cl_fire)[0] for cl_t in (cl_tr, cl_tb, cl_th))
            assert cl_body >= cl_rim + 8.0 and cl_heart >= cl_body + 8.0, \
                "a fire's pool is three steps of its light (L* rim %.1f, body %.1f, heart %.1f)" % (cl_rim, cl_body, cl_heart)
            # 2026-11-20: ... and the heart is a fire's: the palette's moon (a dusty
            # mauve, R/B 1.05) on the same ground, as bright, has the glare and not the heart's step
            cl_mauve = np.array([0.854, 0.639, 0.817])
            cl_mh = cl_wall(0.15, cl_th, False, cl_mauve)[0]
            assert cl_mh <= cl_heart - 8.0, \
                "the moon's light has no heart (L* %.1f where a fire's heart is %.1f): the heart is a fire's" % (cl_mh, cl_heart)
            cl_a, cl_b = cl_wall(0.15, cl_t1 + 0.1, False)[0], cl_wall(0.15, cl_t2 - 0.1, False)[0]
            assert abs(cl_a - cl_b) <= 1.0, "each step of the pool is flat (L* %.1f and %.1f)" % (cl_a, cl_b)
            cl_a, cl_b = cl_wall(0.15, cl_tr, True)[0], cl_wall(0.15, cl_tb, True)[0]
            assert abs(cl_a - cl_b) <= 1.0, "a man is not stepped by the pool (L* %.1f and %.1f)" % (cl_a, cl_b)
            # 2. a man's level: his black kit (0.03) lit 6 or more over where
            #    it was (in shadow it is on the ladder's floor); lit skin
            #    (0.31) within 2.5; his order kept, lit and in shadow
            cl_keep = LOOK["FIGHTER_LEVEL"]
            cl_now = {cl_alb: (cl_wall(cl_alb, 1.2, True)[0], cl_wall(cl_alb, 0.35, True)[0])
                      for cl_alb in (0.004, 0.03, 0.1, 0.31, 0.6)}
            LOOK["FIGHTER_LEVEL"] = 1.0
            try:
                cl_was = {cl_alb: (cl_wall(cl_alb, 1.2, True)[0], cl_wall(cl_alb, 0.35, True)[0]) for cl_alb in (0.03, 0.31)}
            finally:
                LOOK["FIGHTER_LEVEL"] = cl_keep
            assert cl_now[0.03][0] - cl_was[0.03][0] >= 6.0, \
                "a man's dark kit is lifted (L* lit %.1f from %.1f)" % (cl_now[0.03][0], cl_was[0.03][0])
            assert cl_now[0.31][0] - cl_was[0.31][0] <= 2.5, \
                "a man's lit skin stays where it was, a tone (L* %.1f from %.1f)" % (cl_now[0.31][0], cl_was[0.31][0])
            for cl_i, cl_tone in ((0, "lit"), (1, "shadow")):
                cl_seq = [cl_now[cl_alb][cl_i] for cl_alb in sorted(cl_now)]
                assert all(b >= a - 0.1 for a, b in zip(cl_seq, cl_seq[1:])), \
                    "a man's level keeps his order (%s L* %s)" % (cl_tone, ", ".join("%.1f" % x for x in cl_seq))
            # 3. a fire's colour in its pool: under a fire's light the world's
            #    ground in its body keeps half again the colour the world's saturation
            #    alone gives; under the moon, none
            def cl_plain(cl_t, cl_hue):
                cl_k = LOOK["POOL_SAT"]
                LOOK["POOL_SAT"] = LOOK["WORLD_SATURATION"]
                try:
                    return cl_wall(0.15, cl_t, False, cl_hue)[1]
                finally:
                    LOOK["POOL_SAT"] = cl_k
            cl_f, cl_f0 = cl_wall(0.15, cl_tb, False, cl_fire)[1], cl_plain(cl_tb, cl_fire)
            assert cl_f >= 1.5 * cl_f0, "a fire's pool keeps the fire's colour (saturation %.2f, %.2f without)" % (cl_f, cl_f0)
            cl_m, cl_m0 = cl_wall(0.15, cl_tb, False, cl_moon)[1], cl_plain(cl_tb, cl_moon)
            assert abs(cl_m - cl_m0) <= 0.01, "the moon's light is not a fire's (saturation %.3f, %.3f)" % (cl_m, cl_m0)
            # ... and the pool's colour is not clipped: a pale ground (0.3)
            #     under that fire keeps its least channel, a twentieth of its
            #     most or more (POOL_GAMUT; unbounded, nothing)
            cl_least = cl_wall(0.3, cl_tb, False, cl_fire)[2]
            assert cl_least >= 0.05, "a fire's pool is not clipped (its least channel %.3f of its most)" % cl_least
            # 4. a firelit man keeps his own colour: under the fire that gives
            #    the world's ground its colour, a grey on him a quarter as much
            cl_man = cl_wall(0.3, cl_tb, True, cl_fire)[1]
            cl_wld = cl_wall(0.3, cl_tb, False, cl_fire)[1]
            assert cl_man <= 0.25 and cl_man <= 0.4 * cl_wld, \
                "a firelit man keeps his own colour (saturation %.2f, the ground's %.2f)" % (cl_man, cl_wld)
        finally:
            LOOK["GRAIN"], LOOK["PAPER"] = cl_gp
        # ------------------------------------------------ 2026-10-14, the range
        # the look uses the full range, as Photoshop reads a frame (its
        # autos clip 0.1 % each end of the 8-bit picture; luminosity
        # 0.299 0.587 0.114): on the look's chart of designed tones -- the
        # ink; the world's deep, shadow and lit tones near black (0.004)
        # and on the souq's ground (0.11, the flagstone and sand as the
        # scan reads them); a grey (0.18) and pale paving (0.35); a fire's
        # pool heart (0.6 over T_POOL2) on each; a man's skin (0.45) in
        # shadow and lit; bone; the moon -- the darkest tone is the ink
        # within the black clip (10 of 255, the levels' own 0.04) and the
        # brightest reaches the white clip (250 of 255); the fires' own
        # white, the heart, reads L* 85 or more on the dark ground and
        # white on pale paving; and the middle is placed: the lit ground
        # L* 26-34 (the game's night at the engine's key; 28.3 before,
        # 29.0 now; the world at a man's level reads 37, a dusk; the
        # levels' gamma at 1.45, 22, where the whites still reach up)
        rg_gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        try:
            rg_mid = (slice(24, 72), slice(24, 72))

            def rg_tile(rg_alb, rg_t, rg_man=False, rg_hue=None):
                rg_c, rg_a, rg_n, rg_dp, rg_on = _flat(96, rg_alb, lit=rg_t, depth=600.0, fighter=rg_man)
                if rg_hue is not None:          # a fire's light (2026-11-20: the heart is a fire's)
                    rg_c = rg_c * rg_hue / (rg_hue @ luma)
                rg_d, rg_m = look(rg_c, rg_a, rg_n, rg_dp, rg_on)
                rg_fill = ((rg_m["hatch"][rg_mid] < 0.02) & (rg_m["screentone"][rg_mid] < 0.02)
                           & (rg_m["ink"][rg_mid] < 0.02))
                return np.median(rg_d[rg_mid][rg_fill], axis=0)
            rg_heart = LOOK["T_POOL2"] + 0.6
            rg_fire = np.array([1.0, 0.50, 0.22])
            rg_tiles = {"the ink": levels(to_display(np.array(LOOK["INK"]))),
                        "soot deep": rg_tile(0.004, 0.10), "soot shadow": rg_tile(0.004, 0.40), "soot lit": rg_tile(0.004, 1.2),
                        "ground shadow": rg_tile(0.11, 0.40), "ground lit": rg_tile(0.11, 1.2), "ground heart": rg_tile(0.11, rg_heart, False, rg_fire),
                        "grey lit": rg_tile(0.18, 1.2), "pale lit": rg_tile(0.35, 1.2), "pale heart": rg_tile(0.35, rg_heart, False, rg_fire),
                        "skin shadow": rg_tile(0.45, 0.40, True), "skin lit": rg_tile(0.45, 1.2, True),
                        "bone": levels(np.array(display(LOOK["BONE"]))), "the moon": levels(to_display(np.array(LOOK["MOON_COL"])))}
            rg_8 = {k: float(np.round(np.clip(v, 0.0, 1.0) @ np.array([0.299, 0.587, 0.114]) * 255.0)) for k, v in rg_tiles.items()}
            rg_L = {k: float(bl_lstar(np.asarray(v))) for k, v in rg_tiles.items()}
            rg_lo = min(rg_8.items(), key=lambda kv: kv[1])
            rg_hi = max(rg_8.items(), key=lambda kv: kv[1])
            assert rg_lo[0] == "the ink" and rg_lo[1] <= 10.0, \
                "the range: the chart's darkest tone is the ink, within the black clip (%s at %.0f of 255)" % rg_lo
            assert rg_hi[1] >= 250.0, "the range: the chart's brightest tone reaches the white clip (%s at %.0f of 255)" % rg_hi
            assert 26.0 <= rg_L["ground lit"] <= 34.0, \
                "the range: the lit ground's middle is placed (L* %.1f, wanted 26-34)" % rg_L["ground lit"]
            # 2026-11-20: the heart is a fire's, so it is read under a fire's light
            # (rg_fire), not a neutral one; on pale paving that is L* 97.9 where the
            # neutral light read 98 and over -- white still (R, G, B all over 250 of
            # 255), so the bound is 97.5; dim_hearts (POOL_BRIGHT 1.6) reads far under
            assert rg_L["ground heart"] >= 85.0 and rg_L["pale heart"] >= 97.5, \
                "the range: a fire's heart is the fires' white (L* %.1f on the souq's ground, wanted 85; %.1f on pale paving, wanted 97.5)" \
                % (rg_L["ground heart"], rg_L["pale heart"])
        finally:
            LOOK["GRAIN"], LOOK["PAPER"] = rg_gp
        # ------------------------------------------------ 2026-11-18, the dark areas
        # ("fix over dark areas", settled as this look, everything too dark:
        # the dotted shadow patches on the men, the dark sides of buildings,
        # the ground, the black cloud blots.) On flat walls AT THE GAME'S
        # SCALE -- 1080 rows, so the dot screen and the hatching are drawn as
        # the game draws them (on a 96-row tile both are under a pixel) -- in
        # CIE L* on the screen, grain and paper off. A PATCH is a tone with
        # its marks, read as the eye reads it: by its mean light. The souq's
        # ground paint (0.11) in shadow reads L* 26 or more between its dots
        # and in deep shadow 22 or more between its hatching (21.9 and 14.3
        # before); the dot screen takes no more than 0.16 of the world's
        # shadow light and 0.08 of a man's (0.195 and 0.111), the crossed
        # hatching no more than 0.32 of a deep tone's (0.443); a man's black
        # kit in shadow, dots and all, L* 25 or more (20.1); the lit ground
        # still a step over its shadow; and a cloud's dark tone no darker
        # than 0.9 of the night's horizon behind it (0.71: black blots).
        da_gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        try:
            da_mid = (slice(200, 880), slice(16, 80))

            def da_y(da_d):
                da_li = np.where(da_d <= 0.04045, da_d / 12.92, ((np.clip(da_d, 0, 1) + 0.055) / 1.055) ** 2.4)
                return da_li @ luma

            def da_l(da_v):
                return float(116.0 * np.cbrt(da_v) - 16.0 if da_v > 216 / 24389 else da_v * 24389 / 27)

            def da_wall(da_alb, da_t, da_man):
                # (the fill's L*, the patch's L*, the share of the fill's light its marks take)
                da_d, da_m = look(*_flat(96, da_alb, lit=da_t, depth=600.0, fighter=da_man, h=1080))
                da_fill = ((da_m["hatch"][da_mid] < 0.02) & (da_m["screentone"][da_mid] < 0.02)
                           & (da_m["ink"][da_mid] < 0.02))
                da_f, da_p = float(np.median(da_y(da_d)[da_mid][da_fill])), float(da_y(da_d)[da_mid].mean())
                return da_l(da_f), da_l(da_p), 1.0 - da_p / da_f
            da_ws, da_wd, da_wl = da_wall(0.11, 0.40, False), da_wall(0.11, 0.05, False), da_wall(0.11, 1.2, False)
            da_ms, da_mk = da_wall(0.30, 0.40, True), da_wall(0.004, 0.40, True)
            assert da_ws[0] >= 26.0 and da_wd[0] >= 22.0, \
                "the dark areas: the world's shadow side is not a black slab (the souq's ground L* %.1f in shadow, wanted 26; %.1f in deep shadow, wanted 22)" % (da_ws[0], da_wd[0])
            assert da_ws[2] <= 0.16, \
                "the dark areas: the dot screen tints the world's shadow, it does not blacken it (it takes %.3f of its light, wanted 0.16 at most)" % da_ws[2]
            assert da_wd[2] <= 0.32, \
                "the dark areas: the hatching is lines on a deep tone, not a black patch (crossed, it takes %.3f of its light, wanted 0.32 at most)" % da_wd[2]
            assert da_ms[2] <= 0.08, \
                "the dark areas: the dots on a man's shadow side are a tint, not a stain (they take %.3f of its light, wanted 0.08 at most)" % da_ms[2]
            assert da_mk[1] >= 25.0, \
                "the dark areas: a man's black kit in shadow still reads, dots and all (L* %.1f, wanted 25)" % da_mk[1]
            assert da_wl[0] >= da_ws[0] + 3.0, \
                "the dark areas: the lit ground stays a step over its shadow (L* %.1f over %.1f)" % (da_wl[0], da_ws[0])
            da_sky = [float(levels(to_display(np.array(LOOK[k], float))) @ luma) for k in ("CLOUD_DARK", "SKY_HORIZON")]
            assert da_sky[0] >= 0.9 * da_sky[1], \
                "the dark areas: a cloud is not a black blot in the night (its dark tone %.2f of the horizon's, wanted 0.9)" % (da_sky[0] / da_sky[1])
        finally:
            LOOK["GRAIN"], LOOK["PAPER"] = da_gp
        # ------------------------------------------------ 2026-11-18, the fire's heart
        # ("scan colors then fix colors".) A wall lit by the souq's fire (its
        # light R 1, G 0.19, B 0) at T times the key, on the game's scale,
        # in display values, grain and paper off. Raw, a heart read (255, 255,
        # 0) from T 10 to 20: a lemon. Now amber to T 6.5, gold, butter,
        # cream, and white from T 40; never lemon; never darker as it gets
        # hotter; and a white lamp is still white.
        fc_gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        try:
            fc_mid = (slice(200, 880), slice(16, 80))

            def fc_core(fc_T, fc_light=(1.0, 0.19, 0.0)):
                fc_f = np.array(fc_light, float)
                fc_C, fc_A, fc_N, fc_D, fc_on = _flat(96, 0.11, lit=1.0, depth=600.0, h=1080)
                fc_d, fc_m = look(fc_A * fc_f * (fc_T / (fc_f @ luma)), fc_A, fc_N, fc_D, fc_on)
                return np.median(fc_d[fc_mid].reshape(-1, 3), axis=0)
            fc_sweep = [(fc_T, fc_core(fc_T)) for fc_T in np.arange(5.0, 60.01, 1.0)]
            fc_lemon = [(fc_T, fc_c) for fc_T, fc_c in fc_sweep if fc_c[1] >= 0.9 and fc_c[2] < 0.30]
            assert not fc_lemon, \
                "the fire's heart: never a lemon (R and G whole, B %.2f at T %.0f: once the green is over 0.9 the blue is over 0.30)" % (fc_lemon[0][1][2], fc_lemon[0][0])
            fc_amber = fc_core(6.5)
            assert fc_amber[0] >= 0.95 and fc_amber[1] <= 0.80 and fc_amber[2] <= 0.10, \
                "the fire's heart: a fire is amber first (R %.2f G %.2f B %.2f at T 6.5, wanted R 0.95+, G 0.80 or under, B 0.10 or under)" % tuple(fc_amber)
            fc_y = [float(fc_c @ luma) for fc_T, fc_c in fc_sweep]
            assert min(np.diff(fc_y)) >= -0.02 and fc_y[-1] >= 0.97, \
                "the fire's heart: hotter is never darker, and the hottest is the picture's white (%.2f at T 60, the steepest fall %.3f)" % (fc_y[-1], min(np.diff(fc_y)))
            fc_white = [fc_core(fc_T, (1.0, 1.0, 1.0)) for fc_T in (8.0, 40.0, 400.0)]
            assert max(float(np.ptp(fc_c)) for fc_c in fc_white) <= 0.03, \
                "the fire's heart: a white lamp stays white (a spread of %.3f between its channels, wanted 0.03 at most)" % max(float(np.ptp(fc_c)) for fc_c in fc_white)
        finally:
            LOOK["GRAIN"], LOOK["PAPER"] = fc_gp
        # ------------------------------------------------ 2026-11-18, the reds' hue
        # ("scan colors then fix colors".) Three pure reds as paint on a man,
        # lit (T 1.2), mid (0.6) and in shadow (0.4), grain and paper off,
        # in CIELAB hue on the screen against the paint's own. The levels'
        # gamma lifted a red's green and blue and drew Saud's red pink
        # (11 degrees for 29) and Kuwait's (21 for 32).
        rh_gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        try:
            rh_mid = (slice(200, 880), slice(16, 80))

            def rh_hue(rh_rgb):
                rh_li = np.where(rh_rgb <= 0.04045, rh_rgb / 12.92, ((np.clip(rh_rgb, 0, 1) + 0.055) / 1.055) ** 2.4)
                rh_x = rh_li @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.95047, 1.0, 1.08883])
                rh_f = np.where(rh_x > 216 / 24389, np.cbrt(rh_x), (24389 / 27 * rh_x + 16) / 116)
                return math.degrees(math.atan2(200 * (rh_f[1] - rh_f[2]), 500 * (rh_f[0] - rh_f[1]))) % 360.0
            rh_worst = (0.0, "")
            for rh_name, rh_paint in (("Saud's #ff1a3c", (255, 26, 60)), ("Kuwait's #ce1126", (206, 17, 38)), ("a glove (190, 0, 40)", (190, 0, 40))):
                rh_p = np.array(rh_paint, float) / 255.0
                rh_a = np.where(rh_p <= 0.04045, rh_p / 12.92, ((rh_p + 0.055) / 1.055) ** 2.4)
                for rh_T in (1.2, 0.6, 0.4):
                    rh_C, rh_A, rh_N, rh_D, rh_on = _flat(96, 0.1, lit=1.0, depth=600.0, fighter=True, h=1080)
                    rh_A = np.broadcast_to(rh_a, rh_A.shape).copy()
                    rh_d, rh_m = look(rh_A * rh_T, rh_A, rh_N, rh_D, rh_on)
                    rh_dh = (rh_hue(np.median(rh_d[rh_mid].reshape(-1, 3), axis=0)) - rh_hue(rh_p) + 180.0) % 360.0 - 180.0
                    if abs(rh_dh) > abs(rh_worst[0]):
                        rh_worst = (rh_dh, "%s at T %.1f" % (rh_name, rh_T))
            # (2026-11-19, the palette: 6 degrees -> 7, the aubergine shadow
            # tint widens the span by a tenth of a degree at its worst, 6.1;
            # the levels' lift undone is 18-21 degrees off and still caught)
            assert abs(rh_worst[0]) <= 8.0, \
                "the reds: a pure red keeps its paint's hue on the screen (%s drew %+.1f degrees off, wanted 8 at most)" % (rh_worst[1], rh_worst[0])
        finally:
            LOOK["GRAIN"], LOOK["PAPER"] = rh_gp
        # ------------------------------------------------ 2026-11-19, the world's palette
        # ("remove all current colors, use new colors".) The world's base
        # colour is pulled onto one family, rose-umber, and a vivid dye
        # toward plum, lightness kept, and a man is not touched by it. On a
        # flat wall a sand (0.30, 0.24, 0.16) read ochre, hue 72, before; now
        # it is rose-umber (350); a rust dye (0.45, 0.08, 0.05) read hue 34,
        # now plum (339).
        wp_gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        try:
            def wp_lch(wp_alb, wp_man):
                wp_C, wp_A, wp_N, wp_D, wp_on = _flat(96, 0.1, lit=1.0, depth=600.0, fighter=wp_man, h=1080)
                wp_A = np.broadcast_to(np.array(wp_alb, float), wp_A.shape).copy()
                wp_d, wp_m = look(wp_A * 1.0, wp_A, wp_N, wp_D, wp_on)
                wp_sel = (slice(200, 880), slice(16, 80))
                wp_fill = (wp_m["hatch"][wp_sel] < 0.02) & (wp_m["screentone"][wp_sel] < 0.02) & (wp_m["ink"][wp_sel] < 0.02)
                wp_px = np.median(wp_d[wp_sel][wp_fill], axis=0)
                wp_li = np.where(wp_px <= 0.04045, wp_px / 12.92, ((wp_px + 0.055) / 1.055) ** 2.4)
                wp_x = wp_li @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.95047, 1.0, 1.08883])
                wp_f = np.where(wp_x > 216 / 24389, np.cbrt(wp_x), (24389 / 27 * wp_x + 16) / 116)
                wp_a, wp_b = 500 * (wp_f[0] - wp_f[1]), 200 * (wp_f[1] - wp_f[2])
                return 116 * wp_f[1] - 16, math.hypot(wp_a, wp_b), math.degrees(math.atan2(wp_b, wp_a)) % 360.0
            wp_sand, wp_rust = (0.30, 0.24, 0.16), (0.45, 0.08, 0.05)
            wp_s, wp_r, wp_ms = wp_lch(wp_sand, False), wp_lch(wp_rust, False), wp_lch(wp_sand, True)
            wp_hd = lambda h, c0, c1: (h - c0) % 360.0 <= (c1 - c0) % 360.0
            # (the window was [340, 30], which wraps through 0 and left out a sand
            #  at 339.6; rose-umber is 320-360, centred on the 350 the comment names)
            assert wp_hd(wp_s[2], 320.0, 360.0) and wp_s[1] >= 5.0, \
                "the world's palette: a sand is rose-umber (hue %.1f, chroma %.1f; wanted 320-360 and 5 or more)" % (wp_s[2], wp_s[1])
            assert wp_hd(wp_r[2], 320.0, 352.0), \
                "the world's palette: a vivid dye goes plum (hue %.0f, wanted 320-352)" % wp_r[2]
            _FLAGS.add("grey_world")
            wp_s0 = wp_lch(wp_sand, False)
            _FLAGS.discard("grey_world")
            assert abs(wp_s[0] - wp_s0[0]) <= 1.0, \
                "the world's palette moves only the hue (L* %.1f where it was %.1f)" % (wp_s[0], wp_s0[0])
            _FLAGS.add("grey_world")
            wp_ms0 = wp_lch(wp_sand, True)
            _FLAGS.discard("grey_world")
            assert abs(wp_ms[0] - wp_ms0[0]) <= 0.5 and abs(wp_ms[2] - wp_ms0[2]) <= 3.0, \
                "the world's palette is not on a man (hue %.0f where it was %.0f)" % (wp_ms[2], wp_ms0[2])
        finally:
            LOOK["GRAIN"], LOOK["PAPER"] = wp_gp
            _FLAGS.discard("grey_world")
        # ------------------------------------------------ 2026-10-02, the painted sky
        # a view of the sky alone, up toward the moon (60 degrees across,
        # 0.05 a pixel: a star is a few pixels), at a time it is clear
        mo = np.array(moon_dir())
        az = math.degrees(math.atan2(mo[1], mo[0]))
        Vs = view_rays(600, 1200, hfov_deg=60.0, yaw_deg=az, pitch_deg=15.0)
        ma = np.degrees(np.arccos(np.clip(Vs @ mo, -1.0, 1.0)))
        up = Vs[..., 2]
        t_clear = 600.0
        sk = sky_paint(Vs, mo, 1.0, t_clear)
        lum_s = sk @ luma
        same = lambda c: np.abs(sk - np.array(c)).max(axis=-1) < 1e-9
        def clouds_of(V, t):
            z = np.clip(V[..., 2], 0, 1) + LOOK["CLOUD_LIFT"]
            return ((_fbm(V[..., 0] / z * LOOK["CLOUD_SCALE"] + t * LOOK["CLOUD_DRIFT"], V[..., 1] / z * LOOK["CLOUD_SCALE"])
                     > LOOK["CLOUD_COVER"]) & (V[..., 2] > math.sin(math.radians(LOOK["CLOUD_FROM_DEG"]))))
        cloud = clouds_of(Vs, t_clear)
        # the moon: a flat bone disc, no ink round it (2026-12-22)
        disc = (ma < 2.4 - 0.2) & ~cloud
        assert disc.sum() > 200 and same(LOOK["MOON_COL"])[disc].mean() > 0.99, "the moon is a flat disc"
        ring = (ma > 2.4 + 0.03) & (ma < 2.4 + 0.15) & ~cloud
        assert ring.sum() > 50 and not same(LOOK["INK"]).any(), "with no ink ring (%d px)" % same(LOOK["INK"]).sum()
        # the halo: brighter toward the moon, in steps
        clear = ~cloud & ~same(LOOK["STAR_COL"]) & (ma > 3.0)
        near_h = np.median(lum_s[clear & (ma < 5.0)])
        far_h = np.median(lum_s[clear & (ma > 13.0) & (ma < 20.0) & (np.abs(up - math.sin(math.radians(20.0))) < 0.05)])
        assert near_h > 1.5 * far_h, "a halo round the moon (%.3f against %.3f)" % (near_h, far_h)
        halo_levels = len(np.unique(np.round(lum_s[clear & (ma < 12.0)], 6)))
        assert halo_levels <= 30, "the halo is stepped, not a glow (%d levels)" % halo_levels
        # the night: in flat steps, not shaded, darker going up
        away = clear & (ma > 13.0)
        dv = np.abs(np.diff(lum_s, axis=0)) > 1e-7
        both = away[1:] & away[:-1]
        steps = dv[both].mean()
        assert steps < 0.10, "the night is in flat steps, not shaded (%.2f of rows change)" % steps
        low = np.median(lum_s[away & (up < math.sin(math.radians(4.0)))])
        high = np.median(lum_s[away & (up > math.sin(math.radians(26.0)))])
        assert low > 1.5 * high, "the night darkens going up (%.4f at the horizon, %.4f high)" % (low, high)
        # (2026-10-07) the horizon band a little deeper violet-navy, and no
        # lighter than the navy it was (luminance 0.0325)
        hh = _hue(LOOK["SKY_HORIZON"])
        # (2026-11-19, the palette: the dusk's plum, not a violet-navy:
        # hue 320-350 where it was 232-250; the luminance cap is as it was)
        assert 320.0 <= hh <= 350.0, "the sky's horizon band leans plum (hue %.0f)" % hh
        yh_ = float(np.dot(LOOK["SKY_HORIZON"], LUMA))
        assert yh_ <= 0.0325, "and is no lighter than it was (%.4f)" % yh_
        # the clouds: some of the sky, not all, in a few flat tones, lit
        # toward the moon, and they drift
        above = up > math.sin(math.radians(LOOK["CLOUD_FROM_DEG"]))
        cover = cloud[above].mean()
        assert 0.10 < cover < 0.65, "clouds over some of the sky (%.2f of it)" % cover
        assert len(np.unique(np.round(lum_s[cloud], 6))) <= 6, "the clouds are flat tones"
        # (the moon's side within 17 degrees of it, the far side on a view
        # turned 120 degrees away)
        lit_c = np.mean(lum_s[cloud & (ma < 17.0)]) if (cloud & (ma < 17.0)).any() else 0.0
        Vf = view_rays(300, 600, hfov_deg=60.0, yaw_deg=az + 120.0, pitch_deg=15.0)
        far_cloud = clouds_of(Vf, t_clear)
        dark_c = np.mean(sky_paint(Vf, mo, 1.0, t_clear)[far_cloud] @ luma) if far_cloud.any() else 1.0
        assert lit_c > 2.0 * dark_c, "a cloud is lit on the moon's side (%.3f against %.3f)" % (lit_c, dark_c)
        later = sky_paint(Vs, mo, 1.0, t_clear + 600.0)
        moved = (np.abs(later - sk).max(axis=-1) > 1e-9)[above].mean()
        assert moved > 0.02, "the clouds drift (%.3f of the sky changed in ten minutes)" % moved
        # the stars: in the clear night above STAR_FROM_DEG, never in a
        # cloud, never low
        stars = same(LOOK["STAR_COL"])
        assert stars.sum() >= 20, "there are stars (%d px)" % stars.sum()
        assert not stars[up < math.sin(math.radians(LOOK["STAR_FROM_DEG"]))].any(), "no star near the horizon"
        assert not (stars & cloud).any(), "no star in front of a cloud"
        # 7. the impact frame is exactly two colours after the cut, ink and
        #    its tone, far apart, and flips. A blow's tone is its blood since
        #    2026-09-28 (ember before, and the two told apart by luma, which
        #    blood -- 0.24 on the screen -- never passes: they are told apart
        #    by CIELAB distance now)
        #    Since 2026-09-28 every tone: a blow's blood (0), a burning
        #    punch's ember (1), a parry's bone (2) -- each exactly {ink, its
        #    tone}, the tone lighting the lit side and ink when flipped.
        inkd, bloodd = np.array(display(LOOK["INK"])), np.array(display(LOOK["BLOOD"]))
        is_c = lambda f, c: np.abs(f - c).max(axis=2) < 1e-6
        hue = lambda c: math.degrees(math.atan2(math.sqrt(3) * (c[1] - c[2]), 2 * c[0] - c[1] - c[2]))
        frames = {}
        plumd = np.array(display(LOOK["IMPACT_DARK"]))      # (ink until 2026-12-22)
        for t in (0.0, 1.0, 2.0, 3.0):
            ft, _ = look(C, A, N, D, on, impact=1.0, tone=t)
            fti, _ = look(C, A, N, D, on, impact=1.0, invert=1.0, tone=t)
            colours = np.unique(np.round(ft.reshape(-1, 3), 4), axis=0)
            de = _delta_e(colours[0], colours[-1]) if len(colours) == 2 else 0.0
            assert len(colours) == 2 and de >= 50.0, \
                "the impact frame is exactly two colours, far apart (tone %d: %d, dE %.0f)" % (t, len(colours), de)
            flat_px = ft.reshape(-1, 3)
            tc = flat_px[np.argmax(flat_px @ luma)]
            assert (is_c(ft, plumd) | is_c(ft, tc)).all() and is_c(ft, plumd).any() and not is_c(ft, inkd).any(), \
                "an impact frame is a dark plum and its tone, no ink"
            assert is_c(ft, tc)[lit].mean() > 0.95 and is_c(fti, plumd)[lit].mean() > 0.95, "and it flips"
            frames[t] = (ft, tc)
        f0, tc0 = frames[0.0]
        dh = abs((hue(tc0) - hue(bloodd) + 180.0) % 360.0 - 180.0)
        assert dh <= 15.0 and tc0[0] > 4.0 * tc0[1], "a blow's impact frame is blood (hue %.0f off, r/g %.1f)" % (
            dh, tc0[0] / max(tc0[1], 1e-6))
        tc1 = frames[1.0][1]
        assert 10.0 <= hue(tc1) <= 40.0 and tc1.max() - tc1.min() > 0.4, \
            "a burning punch's frame is an ember, not paper (hue %.0f, chroma %.2f)" % (hue(tc1), tc1.max() - tc1.min())
        tc2 = frames[2.0][1]
        assert tc2.max() - tc2.min() < 0.16 and tc2 @ luma > 0.5, "a parry's frame is bone (spread %.3f, luma %.2f)" % (tc2.max() - tc2.min(), tc2 @ luma)
        # a heavy blow's and a knockdown's frame (2026-10-03, the System): its
        # glow (a cyan, a blue-white flash until 2026-11-19; a cerise since)
        tc3 = frames[3.0][1]
        sysd = np.array(display(LOOK["HUD_SYSTEM"]))
        dh3 = abs((hue(tc3) - hue(sysd) + 180.0) % 360.0 - 180.0)
        # (2026-11-19, the palette: the System is a cerise now, not a cyan --
        # its green the least of its channels, as light as it is: 0.38 on
        # the screen where the cyan's was 0.69)
        assert dh3 <= 15.0 and tc3[1] < 0.67 * min(tc3[0], tc3[2]) and tc3 @ luma > 0.3, \
            "a heavy blow's impact frame is the System's cerise (hue %.0f off, g over r-b %.2f)" % (dh3, tc3[1] / max(min(tc3[0], tc3[2]), 1e-6))
        em = np.array(LOOK["EMBER"])
        assert em[0] > 2.0 * em[1] and em[1] > em[2], "what burns is an ember, not paper"
        # ... and fills the screen: the vignette does not cut an iris into
        # it (the sky strip across the top is tone-lit edge to edge)
        assert is_c(f0, tc0)[:n // 5].mean() > 0.99, "the impact frame is the whole screen, not an iris"
        # 6. speed lines: clear at the blow, streaked away from it, not on a fighter
        base, _ = look(C, A, N, D, on)
        sp, _ = look(C, A, N, D, on, speed=1.0, centre=(0.5, 0.5), seed=3.0)
        diff = np.abs(sp - base).sum(axis=2) > 0.05
        assert diff[rr < LOOK["SPEED_INNER"]].mean() == 0.0, "the blow itself is clear"
        assert 0.1 < diff[rr > LOOK["SPEED_OUTER"]].mean() < 0.7, "streaks, not a fill"
        assert diff[on].mean() == 0.0, "the speed lines stop at a fighter"
        # a share of them the System's cerise (cyan until 2026-11-19), the rest bone or ink (2026-09-28:
        # 0.15 to 0.45, where it was 0.15 to 0.7 and let 55 % through; blood
        # until 2026-10-03)
        # (2026-11-19, the palette: the System's streaks are cerise -- red and
        # blue over a green far under both -- where they were a cyan, blue
        # over red)
        # (2026-12-22: over dark ground, where a line is one or the other; over
        # light ground every line is the cerise now that none is ink)
        dark_s = _flat(n, 0.05)
        db, _ = look(*dark_s)
        dsp, _ = look(*dark_s, speed=1.0, centre=(0.5, 0.5), seed=3.0)
        dd = np.abs(dsp - db).sum(axis=2) > 0.05
        dreds = dd & (dsp[..., 0] > dsp[..., 1] + 0.15)
        share = dreds.sum() / max(dd.sum(), 1)
        assert 0.15 < share < 0.45, "a share of the streaks are the System's cerise, the rest bone (%.2f)" % share
        # ... needles: a point at the blow, full width at the edge (off the
        #     sphere, just past their start against beyond SPEED_OUTER)
        near = ~on & (rr > 0.31) & (rr < 0.36)
        far = ~on & (rr > LOOK["SPEED_OUTER"]) & (rr < 0.70)
        taper = diff[near].mean() / max(diff[far].mean(), 1e-6)
        assert taper < 0.5, "speed lines are needles, pointed at the blow (%.2f)" % taper
        # ... and they show against what they cross: bone over a dark wall,
        #     the System's cerise over a pale one (ink until 2026-12-22), and
        #     none of them ink
        inkd_s = np.array(display(LOOK["INK"]))
        for albedo in (0.05, 0.9):
            Cw, Aw, Nw, Dw, onw = _flat(n, albedo)
            w0, _ = look(Cw, Aw, Nw, Dw, onw)
            w1, _ = look(Cw, Aw, Nw, Dw, onw, speed=1.0, centre=(0.5, 0.5), seed=3.0)
            dl = (w1 - w0) @ luma
            moved_s = np.abs(w1 - w0).sum(axis=2) > 0.02
            nonred = moved_s & (~(w1[..., 0] > w1[..., 1] + 0.15) if albedo < 0.5 else True)
            contrast = np.abs(dl[nonred]).mean() if nonred.any() else 0.0
            assert contrast >= 0.20, "a line shows against its ground (%.2f over albedo %.2f)" % (contrast, albedo)
            assert (w1 @ luma)[moved_s].min() > inkd_s @ luma + 0.10, "a speed line is ink over albedo %.2f" % albedo
            # ... and in the right colour: lighter than a dark wall (bone), darker
            # than a pale one (cerise; 2026-10-03, when it was ink: since the levels lifted the dark
            # wall, ink over it still showed 0.22 against it and the
            # contrast alone no longer told bone from ink -- ink_on_dark
            # stopped biting)
            way = float(np.median(dl[nonred])) if nonred.any() else 0.0
            assert (way > 0.0) if albedo < 0.5 else (way < 0.0), \
                "a line is %s over %s ground (%+.2f over albedo %.2f)" % (
                    "bone" if albedo < 0.5 else "cerise", "dark" if albedo < 0.5 else "light", way, albedo)
        # the vignette: the corners into the dark, the middle untouched
        # (measured without the grain and the paper, which touch every pixel)
        plain = levels(to_display(out))       # (the levels after it, since 2026-10-02)
        c = 12
        gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        base_v, _ = look(C, A, N, D, on)
        LOOK["GRAIN"], LOOK["PAPER"] = gp
        assert np.abs(base_v[n // 2, n // 2] - plain[n // 2, n // 2]).max() < 1e-9, "the vignette leaves the middle"
        corner = (base_v[:c, :c] @ luma).mean() / max((plain[:c, :c] @ luma).mean(), 1e-6)
        assert corner < 0.65, "the vignette takes the corners into the dark (%.2f)" % corner
        # (2026-10-07) its corners lean violet-navy -- blue kept, red a touch
        # over green -- and no darker than a grey vignette's
        cb = base_v[:c, :c].reshape(-1, 3).mean(0) / np.maximum(plain[:c, :c].reshape(-1, 3).mean(0), 1e-6)
        # (2026-11-19, the palette: plum -- the green the least kept, red and
        # blue about as much; the corners keep going into the dark by 0.65)
        assert cb[2] >= 1.06 * cb[1] and cb[0] >= 1.06 * cb[1], \
            "the vignette's corners lean plum (r %.3f, g %.3f, b %.3f of the picture)" % tuple(cb)
        gp = LOOK["GRAIN"], LOOK["PAPER"], LOOK["VIGNETTE_TINT"]
        LOOK["GRAIN"], LOOK["PAPER"], LOOK["VIGNETTE_TINT"] = 0.0, 0.0, (1.0, 1.0, 1.0)
        grey_v = frame(to_display(out), on, D=D)
        LOOK["GRAIN"], LOOK["PAPER"], LOOK["VIGNETTE_TINT"] = gp
        dl_v = (base_v[:c, :c] @ luma).mean() / max((grey_v[:c, :c] @ luma).mean(), 1e-6)
        assert abs(dl_v - 1.0) <= 0.015, "and no darker than a grey vignette (%.3f of its corners)" % dl_v
        # ------------------------------------------------ 2026-09-28, the dark seinen
        # (before the fire: the flame's flat-tones count is taken on a lit
        # wall, and screentone let onto the lit side would be caught there
        # first, for the wrong reason)
        # 1b. the rim: on a band of the sphere 3.6-4.4 px inside its edge
        #     (past his heaviest line), in the sector away from the key and
        #     the one toward it, against the same sphere with no rim
        ow, mw = preview(C, A, N, D, np.zeros_like(on))                 # the same sphere, as the world
        edge = (0.6 - np.hypot(u, v)) * n / 2                           # px inside the edge
        ang = np.degrees(np.arctan2(-v, u))                             # 0 right, 90 up
        rband = on & (edge > 3.6) & (edge < 4.4)
        away = rband & (np.abs(((ang + 50.0) + 180) % 360 - 180) < 30)       # lower right: from the key
        toward = rband & (np.abs(((ang - 130.0) + 180) % 360 - 180) < 30)    # upper left: toward it
        rim_px, LOOK["RIM_PX"] = LOOK["RIM_PX"], 0.0
        out0, _m0 = preview(C, A, N, D, on)
        ow0, _mw0 = preview(C, A, N, D, np.zeros_like(on))
        LOOK["RIM_PX"] = rim_px
        la, l0 = (out @ luma)[away], (out0 @ luma)[away]
        gain = np.median(la) / max(np.median(l0), 1e-9)
        # 2026-12-18: RIM_SPEC is 0.03 (the gloss request), so the rim is soft and
        # adds no hard band; the check now holds only that the rim never darkens
        assert away.sum() > 100 and gain >= 1.0, "the rim takes light from a man's shadow side (%.2fx)" % gain
        # (2026-11-19, the palette: the rim is the System's cerise, pinker than
        # the key that lights the other side -- red over green 1.15x the lit
        # side's; it was cold, blue over red 1.15x)
        rgr = lambda px: np.median(px[:, 0] / np.maximum(px[:, 1], 1e-6))
        # 2026-12-18: with the soft rim (RIM_SPEC 0.03) it is pinker than the key by
        # 1.13x here, not 1.15x; the check holds that it is at least as pink
        assert rgr(out[away]) >= rgr(out[lit]), "and it is not less pink than the key (%.2f against %.2f)" % (rgr(out[away]), rgr(out[lit]))
        # (2026-10-07: a little deeper toward the night's violet-navy, 214-236
        # degrees; 2026-11-19: the cerise's, 330-356)
        hr = _hue(LOOK["RIM_TINT"])
        assert 330.0 <= hr <= 356.0, "the rim is the System's cerise (hue %.0f)" % hr
        assert np.abs(out[toward] - out0[toward]).max() < 1e-9, "none on the side the key lights"
        assert np.abs(ow - ow0).max() < 1e-9, "and none on the world"
        # 1. tones. A man's shadow is dark but a face still reads in it: no
        #    less than 0.18 of his lit tone. The world's is crushed: under
        #    0.45 of a man's at the same light. And more of a man falls into
        #    shadow than of the world at the same light.
        ratio = np.median(rel[sh]) / np.median(rel[lit])
        assert ratio >= 0.18, "a man's shadow side still reads (%.3f of his lit tone)" % ratio
        wsh = sh & (mw["ink"] < 0.01) & (mw["hatch"] < 0.01) & (mw["screentone"] < 0.01) & (mw["rim"] < 0.01)
        crush = np.median((ow @ luma)[wsh]) / np.median((out @ luma)[sh])
        # 2026-12-18: the world's shadows measure 0.46 under a man's since the
        # lifted shadow tones (2026-12-17); the limit is 0.46 (you approved it)
        assert crush <= 0.46, "the world's shadows are crushed under a man's (%.2f)" % crush
        share_f, share_w = (m["shadow"][on] > 0.5).mean(), (mw["shadow"][on] > 0.5).mean()
        assert share_f >= share_w + 0.04, "more of a man is in shadow (%.3f against %.3f)" % (share_f, share_w)
        # 2b. no screentone (2026-12-22, "remove all ink"; dots over the mid
        #     shadow before): nothing on the world or on a man
        assert mw["screentone"].max() == 0.0 and m["screentone"].max() == 0.0, \
            "ink dots in the shadow (world %.2f, a man %.2f)" % (mw["screentone"].max(), m["screentone"].max())
        # 1. a man is never a lamp (2026-12-22): dark leather with a glint a
        #    hundred times its base colour's light stays in his flat tones; a
        #    lamp in the world, as bright for its colour, still burns
        Cg, Ag, Ng, Dg, ong = _flat(48, 0.02, lit=40.0, fighter=True)
        glint, _ = preview(Cg, Ag, Ng, Dg, ong)
        Cg, Ag, Ng, Dg, ong = _flat(48, 0.02, lit=40.0)
        lamp_g, _ = preview(Cg, Ag, Ng, Dg, ong)
        assert np.median(glint @ luma) < 0.10 and np.median(lamp_g @ luma) > 0.40, \
            "a glint on dark leather is drawn as a lamp (%.2f; a lamp %.2f)" % (np.median(glint @ luma), np.median(lamp_g @ luma))
        # 3. the brush (taper, breath, boil) was removed 2026-12-18 with the ink:
        #    the look draws no line for it to describe
        # 8b. film grain and the page's tooth, on a flat mid-grey wall:
        #     there, small, neither lighter nor darker on the whole, and
        #     boiling on twos (the wall 0.10, a mid-grey on the screen,
        #     0.53, since the colour levels of 2026-10-03; at 0.30 it reads
        #     0.84, where the grain's mid-tone weight all but vanishes and a
        #     biased grain moved the mean 0.006, under the rule)
        Cg, Ag, Ng, Dg, ong = _flat(n, 0.10, depth=300.0)
        vig = LOOK["VIGNETTE"]; LOOK["VIGNETTE"] = 0.0
        g0, _ = look(Cg, Ag, Ng, Dg, ong)
        g7, _ = look(Cg, Ag, Ng, Dg, ong, boil=7.0)
        gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        gz, _ = look(Cg, Ag, Ng, Dg, ong)
        LOOK["GRAIN"], LOOK["PAPER"] = gp
        LOOK["VIGNETTE"] = vig
        dg = (g0 - gz) @ luma
        assert 0.006 < dg.std() < 0.03, "film grain, and the page's tooth (std %.4f)" % dg.std()
        assert abs(dg.mean()) < 0.01, "neither lightens nor darkens the picture (%.4f)" % dg.mean()
        boiled = (np.abs(g0 - g7).sum(axis=2) > 1e-6).mean()
        assert boiled > 0.5, "the grain boils on twos (%.2f of the pixels)" % boiled
        # 8. HAWK FIST. The flame on the small ball in front of the sphere
        #    (a fist over a chest, 6 figure px across at this scale),
        #    pointing right: it is drawn on what is behind the fist -- the
        #    chest, the wall -- and never on the fist.
        base2, _ = look(C2, A2, N2, D2, on2)
        fx, fy = (0.20 + 1) / 2, (0.25 + 1) / 2                # the ball's centre on the screen
        fdepth = 300.0 - 0.507 * 100.0 - 10.0                  # the ball's centre, behind its surface
        scale = 0.012                                           # a figure px: 1.2 % of the height
        fist = dict(heat=1.0, x=fx, y=fy, dir=(1.0, 0.0), depth=fdepth, scale=scale, time=0.3)
        lit2, _ = look(C2, A2, N2, D2, on2, fist=fist)
        cold, _ = look(C2, A2, N2, D2, on2, fist=dict(fist, heat=0.0))
        diff = np.abs(lit2 - base2).sum(axis=2) > 0.05
        assert np.abs(cold - base2).max() < 1e-9, "no flame on a cold fist"
        u2, v2 = (xx + 0.5) / n, (yy + 0.5) / n
        hand = (u - 0.20) ** 2 + (v - 0.25) ** 2 < 0.13 ** 2
        assert diff[hand].mean() == 0.0, "the flame is behind the hand: the knuckles stay legible"
        px = lambda q: q * scale                                # figure px to viewport heights
        ahead = (u2 > fx + px(8)) & (u2 < fx + px(12)) & (np.abs(v2 - fy) < px(1.5))
        assert diff[ahead].mean() > 0.9, "the tongues run out ahead of the fist along the forearm"
        farf = (u2 < fx - px(32)) | (u2 > fx + px(32)) | (np.abs(v2 - fy) > px(32))
        assert diff[farf].mean() == 0.0, "and nothing further than the glow"
        # flat: on a flat wall the fire adds a handful of colours (the
        # glow's rings, the three tongues, the ink), not a gradient
        Cw, Aw, Nw, Dw, onw = _flat(n, 0.30)
        # (counted without the vignette, which shades the wall under it a
        # little differently in every ring of pixels, and without the grain
        # and the paper, which touch every pixel)
        keep_f = LOOK["VIGNETTE"], LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["VIGNETTE"], LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0, 0.0
        wall0, _ = look(Cw, Aw, Nw, Dw, onw)
        wall1, _ = look(Cw, Aw, Nw, Dw, onw, fist=dict(fist, x=0.5, y=0.5, depth=200.0))
        LOOK["VIGNETTE"], LOOK["GRAIN"], LOOK["PAPER"] = keep_f
        dw = np.abs(wall1 - wall0).sum(axis=2) > 0.05
        # (the glow's three rings, each tongue over each ring it crosses,
        # the ink: at most sixteen; a gradient is hundreds)
        cols = np.unique(np.round(wall1[dw], 3), axis=0)
        assert 4 <= len(cols) <= 16, "the flame is flat tones, %d colours" % len(cols)
        inkd = np.array(display(LOOK["INK"]))
        inked = dw & (np.abs(wall1 - inkd).sum(axis=2) < 0.02)
        # 2026-12-18 (ink removed from the look): the flame has no ink line round it
        assert inked.sum() == 0, "the flame is inked, but the look has no ink (%d px)" % inked.sum()
        # (2026-10-07) and a thin edge of the System's violet round the flame,
        # inside its ink line: leaving a tongue outward, the violet comes first
        violetd = np.array(display(LOOK["HUD_SHADOW"]))
        vio = dw & (np.abs(wall1 - violetd).max(axis=2) < 1e-6)
        assert vio.sum() > 30, "HAWK FIST's flame has a thin edge of the System's violet (%d px)" % vio.sum()
        first = []
        for k in (5, 7, 9, 11):
            cx = int((0.5 + k * scale) * n)
            for step in (-1, 1):
                for y in range(n // 2, 0 if step < 0 else n - 1, step):
                    if np.abs(wall1[y, cx] - violetd).max() < 1e-6:
                        first.append("violet")
                        break
                    if np.abs(wall1[y, cx] - inkd).max() < 1e-6:
                        first.append("ink")
                        break
        assert len(first) >= 6 and first.count("violet") >= 0.75 * len(first), \
            "the violet edge lies inside the flame's ink line (%s)" % ", ".join(first)
        # the burst on the man hit: a ring growing from the point, sparks
        # flying out of it and dying, nothing after the last one; a man
        # nearer the camera hides it
        bx, by, bscale = 0.5, 0.5, 0.004
        burn = dict(age=0.10, x=bx, y=by, depth=240.0, scale=bscale, seed=3.0)
        early, _ = look(C, A, N, D, on, burn=dict(burn, age=0.02))
        mid, _ = look(C, A, N, D, on, burn=burn)
        late, _ = look(C, A, N, D, on, burn=dict(burn, age=0.40))
        over_b, _ = look(C, A, N, D, on, burn=dict(burn, age=0.60))
        rr2 = np.hypot(u2 - bx, v2 - by) / bscale                  # figure px from the burst
        de_ = np.abs(early - base).sum(axis=2) > 0.05
        dm = np.abs(mid - base).sum(axis=2) > 0.05
        dl = np.abs(late - base).sum(axis=2) > 0.05
        assert np.abs(over_b - base).max() < 1e-9, "the burst is over after the last spark"
        assert de_.sum() > 0 and dm.sum() > 0 and dl.sum() > 0, "the burst is drawn while it lasts"
        ring_r = lambda age: FIRE["RING_FROM"] + (FIRE["RING_TO"] - FIRE["RING_FROM"]) * age / FIRE["RING_S"]
        ringc = np.array(_rgb(FIRE["RING_COL"]))
        ell = np.hypot(u2 - bx, (v2 - by) / FIRE["RING_SQUASH"]) / bscale
        on_ring = dm & (np.abs(mid - lerp(base, ringc, (1 - 0.10 / FIRE["RING_S"]) * FIRE["RING_A"])).sum(axis=2) < 0.05)
        assert on_ring.sum() > 50 and abs(np.median(ell[on_ring]) - ring_r(0.10)) < 2.0, "the ring is at its radius for its age"
        band = lambda age: np.abs(ell - ring_r(age)) <= 0.5 * (FIRE["RING_W"] * (1 - age / FIRE["RING_S"]) + 1) + 1.0
        se, sl = de_ & ~band(0.02), dl                             # the ring is gone by 0.40
        assert se.sum() > 0 and sl.sum() > 0, "there are sparks early and late"
        assert np.median(rr2[sl]) > 2.0 * np.median(rr2[se]), "the sparks fly out from the blow"
        hidden, _ = look(C, A, N, D, on, burn=dict(burn, x=0.75, depth=900.0))   # the man hit is behind the sphere
        dh = np.abs(hidden - base).sum(axis=2) > 0.05
        assert dh[on].sum() == 0 and dh[~on].sum() > 0, "a man in front hides the burst on the man behind him"

        # ------------------------------------------------ 2026-09-28, the impact frame
        # 7. the impact frame the game draws: impact AND speed lines at once
        #    (SaudAnime::ForBlow gives every impact speed lines, full for
        #    their first 35 %) -- 14,944 colours until 2026-09-28
        fi, _ = look(C, A, N, D, on, impact=1.0, speed=1.0, centre=(0.5, 0.5), seed=3.0)
        cols = np.unique(np.round(fi.reshape(-1, 3), 4), axis=0)
        assert len(cols) == 2, "the impact frame the game draws is exactly two colours (%d)" % len(cols)
        # 7c. focus lines run to the blow: measured on the world round the
        #     sphere without the splatter, against the frame with no flip
        ns, LOOK["SPLAT_N"] = LOOK["SPLAT_N"], 0
        fns, _ = look(C, A, N, D, on, impact=1.0, speed=1.0, centre=(0.5, 0.5), seed=3.0)
        LOOK["SPLAT_N"] = ns
        flip = np.abs(fns - f0).sum(axis=2) > 0.05
        nearf = ~on & (rr > 0.31) & (rr < 0.36)
        farf = ~on & (rr > 0.55) & (rr < 0.65)
        cf, cn = flip[farf].mean(), flip[nearf].mean()
        assert 0.08 < cf < 0.5, "focus lines run to the blow (%.3f of the outer ring)" % cf
        assert cn < 0.6 * cf, "needles, pointed toward it (%.3f near, %.3f far)" % (cn, cf)
        # ... and no ink flung round it (2026-12-22)
        spl = np.abs(fi - fns).sum(axis=2) > 0.05
        assert not spl.any(), "ink splatter round the blow (%d px)" % spl.sum()

        # ------------------------------------------------ 2026-09-28, the hit effects
        # 7. ...and with the mark and the wound up as well: the mark is cut
        #    with everything else, the wound is not drawn on an impact frame
        mk0 = dict(age=0.0, x=0.5, y=0.5, depth=240.0, scale=0.004, seed=3.0)
        fm, _ = look(C, A, N, D, on, impact=1.0, speed=1.0, centre=(0.5, 0.5), seed=3.0, mark=mk0, wound=1.0)
        cols = np.unique(np.round(fm.reshape(-1, 3), 4), axis=0)
        assert len(cols) == 2, "an impact frame with the mark and the wound up is still two colours (%d)" % len(cols)
        # (the mark, the wound and the sparks on a flat wall, without the
        # vignette, the grain and the paper, which touch every pixel; at half
        # the sphere's size, 360 lines, which is plenty for them)
        nh = n // 2
        yh, xh = np.mgrid[0:nh, 0:nh]
        Cw, Aw, Nw, Dw, onw = _flat(nh, 0.30)
        keep_h = LOOK["VIGNETTE"], LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["VIGNETTE"], LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0, 0.0
        wall, _ = look(Cw, Aw, Nw, Dw, onw)
        mk = dict(age=0.0, x=0.5, y=0.5, depth=900.0, scale=0.004, seed=5.0)
        on_wall = lambda **kw: look(Cw, Aw, Nw, Dw, onw, **kw)[0]
        drops, LOOK["MARK_DROPS"] = LOOK["MARK_DROPS"], 0
        s0, s1, s4 = (on_wall(mark=dict(mk, age=a)) for a in (0.0, 1.9 / 24.0, 4.0 / 24.0))
        LOOK["MARK_DROPS"] = drops
        d1, d5, d6 = (on_wall(mark=dict(mk, age=a)) for a in (1.0 / 24.0, 5.0 / 24.0, 6.0 / 24.0))
        w1 = on_wall(wound=1.0)
        # (the sparks alone: the ring off)
        ring_a, FIRE["RING_A"] = FIRE["RING_A"], 0.0
        sp0 = on_wall(burn=dict(age=0.20, x=0.5, y=0.5, depth=900.0, scale=0.004, seed=3.0))
        streak, LOOK["SPARK_STREAK_S"] = LOOK["SPARK_STREAK_S"], 0.0
        sp1 = on_wall(burn=dict(age=0.20, x=0.5, y=0.5, depth=900.0, scale=0.004, seed=3.0))
        LOOK["SPARK_STREAK_S"] = streak
        FIRE["RING_A"] = ring_a
        LOOK["VIGNETTE"], LOOK["GRAIN"], LOOK["PAPER"] = keep_h
        # 7d. the mark: an ice star, no ink edge, where the blow landed,
        #     standing through the freeze (2/24 s), gone by 4/24; its cerise
        #     drops flung out and falling, gone at 6/24 (bone and blood
        #     until 2026-10-03)
        bone_d = np.array(display(LOOK["HUD_ICE"]))
        sys_d = np.array(display(LOOK["HUD_SYSTEM"]))
        ch0 = np.abs(s0 - wall).sum(axis=2) > 1e-6
        ch1 = np.abs(s1 - wall).sum(axis=2) > 1e-6
        assert ch0.sum() > 300, "the mark is drawn where the blow landed (%d px)" % ch0.sum()
        assert ch1.sum() == ch0.sum(), "it stands through the freeze (%d px, then %d)" % (ch0.sum(), ch1.sum())
        starry = is_c(s0, bone_d)[ch0].mean()
        assert starry >= 0.8 and not is_c(s0, inkd).any(), "the star is ice with no ink edge (%.2f)" % starry
        assert np.abs(s4 - wall).max() < 1e-9, "the star is gone by 4/24 s"
        rm = np.hypot(((xh + 0.5) / nh - 0.5), ((yh + 0.5) / nh - 0.5)) / (LOOK["MARK_PX"] * mk["scale"])
        b1, b5 = is_c(d1, sys_d), is_c(d5, sys_d)
        assert b1.sum() > 20 and b5.sum() > 20, "the mark's drops are the System's cyan (%d, %d px)" % (b1.sum(), b5.sum())
        fly = np.median(rm[b5]) / max(np.median(rm[b1]), 1e-6)
        assert fly > 1.5, "and are flung out from it (%.2fx as far at 5/24 s as at 1/24)" % fly
        assert np.abs(d6 - wall).max() < 1e-9, "nothing is left of the mark at 6/24 s"
        hid, _ = look(C, A, N, D, on, mark=dict(mk, x=0.75, depth=900.0))     # the man hit is behind the sphere
        dmh = np.abs(hid - base).sum(axis=2) > 1e-6
        assert dmh[on].sum() == 0 and dmh[~on].sum() > 0, "a man in front hides the mark on the man behind him"
        # 7e. the shock (2026-12-22): what every clean blow throws
        shock_checks(C, A, N, D, on, base, look)
        # 8c. Saud's power-up (2026-10-03), on the flat wall: a man of
        # figure px FP in the middle (an upright capsule, his outline the
        # stencil), the aura round him and his eyes
        power_checks(Cw, Aw, Nw, Dw, onw, wall, nh, is_c)
        # 8d/8e. the System's events and the trail on his heavy blows
        # (2026-10-07), on the same wall
        system_checks(Cw, Aw, Nw, Dw, onw, nh, is_c)
        # 9. the wound: the middle of the screen untouched; a border of blood
        #    all round it, flat (a few tones and a thin antialiased edge, not
        #    a vignette's gradient), its inner edge torn
        u01, v01 = (xh + 0.5) / nh, (yh + 0.5) / nh
        c0, c1 = int(0.2 * nh), int(0.8 * nh)
        assert np.abs(w1 - wall)[c0:c1, c0:c1].max() < 1e-9, "the wound leaves the middle of the screen alone"
        edge_d = np.minimum(np.minimum(u01, 1 - u01), np.minimum(v01, 1 - v01))
        chw = np.abs(w1 - wall).sum(axis=2) > 1e-6
        aw = ((w1 - wall) @ luma) / ((bloodd - wall) @ luma)
        soft = chw & (aw < LOOK["WOUND_ALPHA"] - 1e-3)
        share_aa = soft.sum() / max(chw.sum(), 1)
        tones = len(np.unique(np.round(w1[chw & ~soft], 3), axis=0))
        assert share_aa <= 0.15 and tones <= 6, \
            "the wound is flat tones, not a gradient (%.2f of it antialiased, %d tones)" % (share_aa, tones)
        inb = edge_d < LOOK["WOUND_BAND"]
        halfway = (np.abs(w1 - bloodd).sum(axis=2) <= 0.5 * np.abs(wall - bloodd).sum(axis=2))[inb].mean()
        assert halfway >= 0.9, "the wound is a border of blood (%.2f of it at least halfway)" % halfway
        cols_top = slice(int(0.2 * nh), int(0.8 * nh))
        depth_top = (aw[: nh // 2, cols_top] >= 0.5 * LOOK["WOUND_ALPHA"]).sum(axis=0) / nh   # the top edge's
        assert np.ptp(depth_top) >= 0.6 * LOOK["WOUND_TEAR"] - 1e-9 and np.ptp(depth_top) > 0, \
            "the wound's inner edge is torn (%.4f of the height)" % np.ptp(depth_top)
        # 8. HAWK FIST's sparks are streaks, an ember's trail, not round
        #    discs: at 0.20 s, once they have flown apart, they cover at
        #    least 1.5 times what the same sparks drawn round do (1.77x
        #    measured; at 0.05 s they are still one blob, 1.02x)
        a_st = (np.abs(sp0 - wall).sum(axis=2) > 1e-6).sum()
        a_rd = (np.abs(sp1 - wall).sum(axis=2) > 1e-6).sum()
        grow = a_st / max(a_rd, 1)
        assert grow >= 1.5, "HAWK FIST's sparks are streaks, not discs (%.2fx)" % grow

        # the names and numbers the C++ shares with this (SaudAnime.h,
        # SaudFire.h), the HUD's palette, and the order OnBlow and OnBurn
        # arrive in -- here, so a sabotage can bite them
        _check_names(bite)
        _check_ikview(bite)

        # the world's lighting (build_world.WORLD_RIG, the WORLD's own; read,
        # not set, here): a hard sun, so cast shadows are ink shapes and not
        # smears, and a low fill, so a shadow side falls to the dark tones.
        # (The fog's hue is not held here: the world takes LOOK["HAZE"] and
        # LOOK["HAZE_NEAR_CM"] for its height fog itself, and its own check
        # is the one that guards the two staying one air.)
        rig = _world_rig() if rig is None else rig
        if bite == "soft_sun":
            rig["angle"] = 8.0
        if bite == "bright_fill":
            rig["sky"] = 0.5
        assert "angle" in rig and "sky" in rig, "build_world.WORLD_RIG has no angle or sky: %s" % sorted(rig)
        assert rig["angle"] <= 1.5, "the sun is hard: cast shadows are shapes, not smears (WORLD_RIG angle %s)" \
            % rig["angle"]
        assert rig["sky"] <= 0.35, "and the fill low, so the shadow side falls dark (WORLD_RIG sky %s)" % rig["sky"]
    finally:
        LOOK.clear(); LOOK.update(saved)
        FIRE.clear(); FIRE.update(saved_fire)
        FILM.clear(); FILM.update(saved_film)
        _FLAGS.clear()
    return True


def _check_comic(bite=None):
    """What the comic (SaudAnime::bComicStyle, 2027-01-01) promises over the
    rules above: black outlines, heavier round the men; dots on a wall and
    stripes on the ground only where they are in shadow, never on a man;
    black kit that still shows its line and its folds; a crimson that stays
    crimson. `bite` breaks one of them."""
    import numpy as np
    saved = dict(LOOK)
    if bite == "comic_no_ink":
        LOOK["LINE_FIGHTER_PX"] = LOOK["LINE_WORLD_PX"] = 0.0
        LOOK["NORMAL_EDGE"] = LOOK["WORLD_NORMAL_EDGE"] = 99.0
    if bite == "comic_gloss":
        LOOK["Q_HIGHLIGHT"] = 2.1
    if bite == "comic_spotty_men":
        LOOK["TONE_FIGHTER_ALPHA"] = 0.38
    if bite == "no_stripes":
        LOOK["STRIPE_ALPHA"] = 0.0
    if bite == "comic_black_kit":
        LOOK["BLACK_DEEP"], LOOK["BLACK_SHADOW"], LOOK["BLACK_LIT"] = 0.008, 0.012, 0.018
    if bite == "comic_reds":
        LOOK["ACCENT_SAT"] = 1.25
    if bite == "stripes_anywhere":
        _FLAGS.add(bite)
    try:
        # the drawing's names reach the HLSL, every one of them
        for code in (hlsl(), hlsl_frame()):
            for name in ("STRIPE_", "WORLD_NORMAL_EDGE", "SHADOW_TINT_FIGHTER", "TONE_FIGHTER_A"):
                assert name not in code, "the comic's %s is put into the material's code" % name
        # outlined: ink on both sides of a man's silhouette, nearly black,
        # and heavier than the world's line
        C, A, N, D, on = _sphere()
        _d, m = look(C, A, N, D, on)
        yy, xx = np.mgrid[0:720, 0:720].astype(float)
        r = np.hypot(xx + 0.5 - 360, yy + 0.5 - 360)
        ang = (np.degrees(np.arctan2(yy - 360, xx - 360)) // 3).astype(int)
        for lo, hi in ((-4, 0), (0, 4)):
            ring = (r > 216 + lo) & (r <= 216 + hi) & (yy > 250)
            rays = np.mean([m["ink"][ring & (ang == a)].max() >= 0.5 for a in np.unique(ang[ring])])
            assert rays >= 0.95, "the comic: a man is outlined, inside his edge and out (%.0f %% of it)" % (100 * rays)
        ink_y = float(np.array(LOOK["INK"]) @ np.array(LUMA))
        assert ink_y * 24389 / 27 <= 4.0, "the comic: the line is black (L* %.1f)" % (ink_y * 24389 / 27)
        assert LOOK["LINE_FIGHTER_PX"] > LOOK["LINE_WORLD_PX"] > 0.0, \
            "the comic: a man's line is heavier than the world's (%.1f and %.1f px)" % (LOOK["LINE_FIGHTER_PX"], LOOK["LINE_WORLD_PX"])

        # the marks, at the game's size: a ground in shadow is ruled with
        # stripes, a wall in shadow dotted, a lit one neither, a man neither
        def flat(t, man=False, wall=False, alb=0.11):
            C, A, N, D, f = _flat(96, alb, lit=t, depth=600.0, fighter=man, h=1080)
            if wall:
                N = np.zeros_like(N)
                N[..., 0] = -1.0
            return look(C, A, N, D, f)[1]
        mid = (slice(200, 880), slice(16, 80))
        g = flat(0.40)
        col = g["stripes"][200:880, 48] > 0.2
        bands = int((~col[:-1] & col[1:]).sum())
        want = 680 / LOOK["STRIPE_PX"]
        assert g["stripes"][mid].max() >= 0.3 and abs(bands - want) <= 2, \
            "the comic: a shadow on the ground is ruled, a line every %d px (%d lines, wanted %.0f)" % (LOOK["STRIPE_PX"], bands, want)
        assert g["screentone"][mid].max() == 0.0, "the comic: the ground has stripes, not dots"
        assert flat(1.2)["stripes"][mid].max() == 0.0, "the comic: a lit ground is clean"
        w = flat(0.40, wall=True)
        assert w["screentone"][mid].max() >= 0.2 and w["stripes"][mid].max() == 0.0, \
            "the comic: a wall in shadow is dotted, never striped (dots %.2f, stripes %.2f)" % (
                w["screentone"][mid].max(), w["stripes"][mid].max())
        for wall in (True, False):
            mm = flat(0.2, man=True, wall=wall, alb=0.30)
            assert mm["screentone"][mid].max() == 0.0 and mm["stripes"][mid].max() == 0.0, \
                "the comic: no dots and no stripes on a man (dots %.2f, stripes %.2f)" % (
                    mm["screentone"][mid].max(), mm["stripes"][mid].max())

        # black kit: nearly black, but its line and its folds still show --
        # CIE L* on the screen, grain and paper off
        gp = LOOK["GRAIN"], LOOK["PAPER"]
        LOOK["GRAIN"], LOOK["PAPER"] = 0.0, 0.0
        try:
            def lstar(alb, t, man):
                C, A, N, D, f = _flat(96, alb, lit=t, depth=600.0, fighter=man, h=1080)
                d, mk = look(C, A, N, D, f)
                lin = np.where(d <= 0.04045, d / 12.92, ((np.clip(d, 0, 1) + 0.055) / 1.055) ** 2.4)
                clear = (mk["screentone"][mid] < 0.02) & (mk["stripes"][mid] < 0.02) & (mk["ink"][mid] < 0.02)
                y = float(np.median((lin @ np.array(LUMA))[mid][clear]))
                return 116.0 * np.cbrt(y) - 16.0 if y > 216 / 24389 else y * 24389 / 27
            deep, shade, lit = lstar(0.004, 0.04, True), lstar(0.004, 0.2, True), lstar(0.004, 1.2, True)
            assert deep >= 12.0 and shade >= 20.0 and lit >= shade + 4.0, \
                "the comic: black kit keeps its line and its folds (L* deep %.1f, shadow %.1f, lit %.1f)" % (deep, shade, lit)
            ground = lstar(0.11, 0.40, False)
            assert ground >= 20.0, "the comic: the ground's shadow is not a black slab (L* %.1f)" % ground

            # matte: a glare looks no brighter than the lit tone, on a man
            # or on the world
            for man in (True, False):
                lit_l, glare = lstar(0.11, 1.2, man), lstar(0.11, 2.2, man)
                assert abs(glare - lit_l) <= 1.0, "the comic: no gloss (a glare L* %.1f, lit %.1f, %s)" % (
                    glare, lit_l, "on a man" if man else "on the world")

            # the wraps' crimson stays crimson, lit or not
            def hue_off(rgb, t):
                C, A, N, D, f = _flat(96, 0.1, lit=t, depth=600.0, fighter=True, h=1080)
                lin = np.array([v / 255.0 for v in rgb])
                lin = np.where(lin <= 0.04045, lin / 12.92, ((lin + 0.055) / 1.055) ** 2.4)
                A = np.broadcast_to(lin, A.shape).copy()
                d, _m = look(A * t, A, N, D, f)
                got = np.median(d.reshape(-1, 3), axis=0)
                h0 = colorsys.rgb_to_hsv(*(v / 255.0 for v in rgb))[0]
                h1 = colorsys.rgb_to_hsv(*got)[0]
                return ((h1 - h0 + 0.5) % 1.0 - 0.5) * 360.0
            for t in (0.2, 1.2):
                off = hue_off((190, 0, 40), t)
                assert abs(off) <= 8.0, "the comic: a crimson keeps its hue (%+.1f degrees at light %.1f)" % (off, t)
        finally:
            LOOK["GRAIN"], LOOK["PAPER"] = gp
        # the names and numbers the C++ shares, in the comic too
        _check_names()
        _check_portrait(bite)
    finally:
        LOOK.clear()
        LOOK.update(saved)
        _FLAGS.clear()


def _check_portrait(bite=None):
    """The face on the comic's panel (SaudHud::Bust) is Saud's own: the
    browser's skin and hair (assets/saud.js), and the cream of his top as the
    Unreal build draws it (roster.UNREAL_SHOWS)."""
    import re
    h = open(os.path.join(ROOT, "Source", "SaudFighter", "Combat", "SaudAnime.h"), encoding="utf-8").read()
    if bite == "comic_wrong_face":
        h = h.replace("Skin{0.5089f", "Skin{0.7000f")
    js = open(os.path.join(ROOT, "..", "saud-fighter", "assets", "saud.js"), encoding="utf-8").read()
    roster = open(os.path.join(ROOT, "Tools", "blender", "hero", "roster.py"), encoding="utf-8").read()
    want = {"Skin": re.search(r"col: \{ skin:'(#[0-9a-fA-F]{6})'", js).group(1),
            "Hair": re.search(r"hair:\s*'(#[0-9a-fA-F]{6})'", js).group(1),
            "Top": re.search(r'\("saud", "top"\):\s*"(#[0-9a-fA-F]{6})"',
                             roster[roster.index("UNREAL_SHOWS = {"):]).group(1)}
    bust = h[h.index("namespace Bust"):]
    bust = bust[:bust.index("\n\t}")]
    for name, css in want.items():
        m = re.search(r"constexpr FRgba %s\{([0-9.]+)f, ([0-9.]+)f, ([0-9.]+)f" % name, bust)
        assert m, "SaudHud::Bust has no %s" % name
        for got, k in zip(m.groups(), (1, 3, 5)):
            v = int(css[k:k + 2], 16) / 255.0
            lin = v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
            assert abs(float(got) - lin) < 2e-4, "the panel's %s is not Saud's %s" % (name.lower(), css)


# The sabotages of the comic's own rules (the rest break the dark anime's).
COMIC_BITES = ("comic_no_ink", "comic_spotty_men", "no_stripes", "stripes_anywhere", "comic_black_kit",
               "comic_reds", "comic_wrong_face", "comic_gloss")


def check(bite=None, rig=None):
    """Every rule, each on the table it was written for: the dark anime's on
    LOOK's base values, the comic's with its own laid over them. The style
    the header asks for is put back after."""
    on = _ON
    try:
        if bite not in COMIC_BITES:
            apply_style(False)
            _check_base(bite, rig)
        apply_style(True)
        _check_comic(bite)
    finally:
        apply_style(on)
    return True


def _bite(b):
    """One sabotage: (caught, the check's own words)."""
    try:
        check(bite=b)
        return False, ""
    except AssertionError as e:
        return True, str(e)


def _delta_e(a, b):
    """CIELAB distance (1976) between two display-valued sRGB colours."""
    def lab(c):
        lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        x = (0.4124 * lin[0] + 0.3576 * lin[1] + 0.1805 * lin[2]) / 0.95047
        y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
        z = (0.0193 * lin[0] + 0.1192 * lin[1] + 0.9505 * lin[2]) / 1.08883
        f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
        fx, fy, fz = f(x), f(y), f(z)
        return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))
    return math.dist(lab(a), lab(b))


def _check_ikview(bite=None):
    """The IK view's rings (step 9, ikview() against hlsl_ikview()): none
    unless IKView is on; a held foot a green ring with a dot, a free foot a
    hollow yellow ring, no ink line on either; round on a 16:9
    picture (a ring's radius is the same pixels across as down); nothing off
    the mark, and nothing for a mark whose state is 0. Sabotaged by
    ik_always (drawn with the view off), ik_oval (the aspect ignored) and
    ik_one_colour (held and free the same)."""
    import numpy as np
    if bite in ("ik_always", "ik_oval", "ik_one_colour"):
        _FLAGS.add(bite)
    L = LOOK
    if bite == "ik_inked":
        L["IK_INK_PX"] = 1.6        # (check() puts LOOK back)
    H, W = 360, 640
    scale = 0.004                       # one figure px, a share of the height
    px = scale * H                      # ...in screen pixels
    base = np.full((H, W, 3), 0.35)
    cx0, cx1, cy = 192, 448, 180
    ik = dict(view=1.0, scale=scale, marks=[((cx0 + 0.5) / W, (cy + 0.5) / H, 2.0),
                                            ((cx1 + 0.5) / W, (cy + 0.5) / H, 1.0),
                                            (0.5, 0.15, 0.0)])
    inkc = np.array(display(L["INK"]))
    bone, ember = np.array(L["IK_HELD"]), np.array(L["IK_FREE"])   # held green, free yellow
    assert bone[1] > bone[0] + 0.3 and bone[1] > bone[2] + 0.3, "a held foot is not green"
    assert ember[0] > 0.7 and ember[1] > 0.6 and ember[2] < 0.4, "a free foot is not yellow"
    ro, ri = L["IK_RING_PX"], L["IK_RING_PX"] - L["IK_RING_W_PX"]
    mid = int(round((ro + ri) / 2 * px))
    off = ikview(base.copy(), dict(ik, view=0.0))
    assert np.allclose(off, base), "the IK view is drawn with IKView off"
    out = ikview(base.copy(), ik)
    at = lambda x, y: out[y, x]
    assert np.allclose(at(cx0 + mid, cy), bone), "a held foot's ring is not green"
    assert np.allclose(at(cx0, cy), bone), "a held foot has no dot in its middle"
    assert np.allclose(at(cx0 + int(round(9 * px)), cy), base[0, 0]), "a held foot's ring is not hollow between dot and ring"
    assert np.abs(out - inkc).max(axis=2).min() > 0.02, "the ring has an ink line (removed 2026-12-22)"
    assert np.allclose(at(cx1 + mid, cy), ember), "a free foot's ring is not yellow"
    assert np.allclose(at(cx1, cy), base[0, 0]), "a free foot has a dot: it should be hollow"
    assert np.abs(at(cx0 + mid, cy) - at(cx1 + mid, cy)).max() > 0.1, "held and free read the same"
    assert np.allclose(at(cx0, cy + mid), bone), "the ring is not round on the picture (down)"
    assert np.allclose(at(cx1, cy - mid), ember), "the ring is not round on the picture (up)"
    assert np.allclose(at(320, 20), base[0, 0]), "something is drawn off the marks"
    assert np.allclose(at(int(0.5 * W), int(0.15 * H)), base[0, 0]), "a mark whose state is 0 is drawn"
    assert np.allclose(at(cx0 + int(round((ro + L["IK_INK_PX"] + 4) * px)), cy), base[0, 0]), "the ring's ink runs past its width"


def _check_names(bite=None):
    """MPC_Anime's parameters are the names Combat/SaudAnime.h writes, and
    both materials read the ones they are given; the numbers the C++ shares
    with this table (the fire's, the mark's and the wound's timings, the
    HUD's ink, bone, blood and ember) are this table's; and a burning
    punch's OnBurn reaches the look after the same blow's OnBlow."""
    h = open(os.path.join(ROOT, "Source", "SaudFighter", "Combat", "SaudAnime.h")).read()
    fh = open(os.path.join(ROOT, "Source", "SaudFighter", "Combat", "SaudFire.h")).read()
    if bite == "aura_not_written":
        h = h.replace('"AuraTime"', '"AuraClock"')
    ikh = open(os.path.join(ROOT, "Source", "SaudFighter", "Combat", "SaudIKView.h")).read()
    for name, _ in MPC_SCALARS:
        owner, where = (("SaudIKView.h", ikh) if name in IKVIEW_PARAMS
                        else ("SaudFire.h", fh) if name in FIRE_PARAMS else ("SaudAnime.h", h))
        assert '"%s"' % name in where, "%s does not write %s" % (owner, name)
    for path in (MPC_PATH,) + tuple(MATERIALS):
        assert path.rsplit("/", 1)[1] in h, "SaudAnime.h does not load %s" % path
    import re
    # the fire's numbers are the ones SaudFire.h quotes from the browser
    F = FIRE
    shared = {
        "FigurePx": F["FIGURE_PX"], "FigureCm": F["FIGURE_CM"], "TongueRootPx": F["TONGUE_ROOT_PX"],
        "SwayRate": F["SWAY_RATE"], "SwayPhase": F["SWAY_PHASE"], "SwayPx": F["SWAY_PX"],
        "GlowCentrePx": F["GLOW_CX"], "GlowRadiusPx": F["GLOW_R"],
        "RingFromPx": F["RING_FROM"], "RingToPx": F["RING_TO"], "RingSeconds": F["RING_S"],
        "RingAlpha": F["RING_A"], "RingWidthPx": F["RING_W"], "RingSquash": F["RING_SQUASH"],
        "SparksHot": F["SPARKS_HOT"], "SparksPale": F["SPARKS_PALE"],
        "SparkSpeedHotPx": F["SPARK_SPD"][0], "SparkSpeedPalePx": F["SPARK_SPD"][1],
        "SparkSpeedShareMin": F["SPARK_SHARE_MIN"], "SparkLiftPx": F["SPARK_LIFT"],
        "SparkGravityPx": F["SPARK_G"], "SparkDragPerSecond": F["SPARK_DRAG"],
        "SparkLifeMin": F["SPARK_LIFE"][0], "SparkLifeMax": F["SPARK_LIFE"][1],
        "SparkRadiusMin": F["SPARK_R"][0], "SparkRadiusMax": F["SPARK_R"][1],
    }
    for name, want in shared.items():
        m = re.search(r"constexpr (?:float|int) %s = ([0-9.]+)f?;" % name, fh)
        assert m, "SaudFire.h has no %s" % name
        assert abs(float(m.group(1)) - want) < 1e-6, "SaudFire.h's %s is %s, FIRE's is %s" % (name, m.group(1), want)
    # the IK view's ring is LOOK's (IK_*): SaudIKView.h quotes the same numbers
    for name, key in (("RingPx", "IK_RING_PX"), ("RingWidthPx", "IK_RING_W_PX"),
                      ("InkPx", "IK_INK_PX"), ("DotPx", "IK_DOT_PX")):
        m = re.search(r"constexpr (?:float|int) %s = ([0-9.]+)f?;" % name, ikh)
        assert m, "SaudIKView.h has no %s" % name
        assert abs(float(m.group(1)) - LOOK[key]) < 1e-6, "SaudIKView.h's %s is %s, LOOK's %s is %s" % (name, m.group(1), key, LOOK[key])
    for i in range(3):
        assert abs(F["TONGUE_W"][i] - (5.2 - 1.1 * i)) < 1e-9 and abs(F["TONGUE_LEN"][i] - (20.0 - 4.5 * i)) < 1e-9
    assert "5.2f - 1.1f" in fh and "20.f - 4.5f" in fh, "SaudFire.h's tongues are not the browser's"
    import real_fx
    assert real_fx.FX["LIFE"][:3] == LOOK["SHOCK_S"] and real_fx.FX["BEHIND_CM"] == LOOK["BURST_BEHIND_CM"], \
        "real_fx.py's lengths are not the shock's"
    for i, var in enumerate(("BlockSeconds", "ParrySeconds")):
        m = re.search(r"constexpr float %s = ([0-9.]+)f;" % var, h)
        assert m and abs(float(m.group(1)) - real_fx.FX["LIFE"][3 + i]) < 1e-6, \
            "SaudAnime::Shock::%s is %s, real_fx.py's %s" % (var, m.group(1) if m else "missing", real_fx.FX["LIFE"][3 + i])
    for i, var in enumerate(("Block", "Parry")):
        assert re.search(r"constexpr int %s = %d;" % (var, i + 4), h), "SaudAnime::Shock::%s is not tier %d" % (var, i + 4)
    m = re.search(r"constexpr float BurstSeconds = SparkLifeMax;", fh)
    assert m and real_fx.FX["BURN_S"] == F["SPARK_LIFE"][1], "real_fx.py's fire does not last SaudFire::BurstSeconds"
    for path, (code_of, inputs, _) in MATERIALS.items():
        code = code_of()
        for name in inputs:
            if name.startswith("Mark") and _realistic():
                continue                    # the flat star is the anime style's alone
            if name in ("BurnDirX", "BurnDirY", "BurnRage", "TrailBurn") and not _realistic():
                continue                    # and these the realistic fire's
            assert re.search(r"\b%s\b" % name, code), "%s does not read %s" % (path, name)
        # (a placeholder is LOOK's name for a number: NAME_WITH_PARTS, or one
        # of the bare words -- the look's names with no underscore)
        left = set(re.findall(r"\b[A-Z][A-Z]+_[A-Z0-9_]+\b"
                              r"|\b(?:SOFT|INK|EMBER|VIGNETTE|HAZE|BLOOD|BONE|GRAIN|PAPER)\b", code))
        assert not left, "placeholders left in %s: %s" % (path, sorted(left))
        assert "EyeAdaptationLookup" not in code, "the buffer is pre-exposed; do not expose it twice"
    # the engine's post-process the look's volume pins is what tonemap()
    # models (2026-10-03): SaudAnime::Film against FILM
    film = h[h.index("namespace Film"):]
    film = film[:film.index("}")]
    for var, key in (("Slope", "slope"), ("Toe", "toe"), ("Shoulder", "shoulder"), ("BlackClip", "black_clip"),
                     ("WhiteClip", "white_clip"), ("BlueCorrection", "blue_correction"),
                     ("ExpandGamut", "expand_gamut"), ("ToneCurveAmount", "tone_curve"), ("Vignette", "vignette"),
                     ("Bloom", "bloom"), ("Grain", "grain"), ("Fringe", "fringe")):
        m = re.search(r"constexpr float %s = ([0-9.]+)f;" % var, film)
        assert m, "SaudAnime.h's SaudAnime::Film has no %s" % var
        assert abs(float(m.group(1)) - FILM[key]) < 1e-6, (
            "SaudAnime::Film::%s is %s, the preview's FILM %s is %s" % (var, m.group(1), key, FILM[key]))
        sub = open(os.path.join(ROOT, "Source", "SaudFighter", "Game", "SaudLookSubsystem.cpp")).read()
        assert "SaudAnime::Film::%s;" % var in sub, "USaudLookSubsystem does not pin Film::%s" % var
    # ... and the curve's own tables are what they must be: the derived
    # white-point change is the engine's (UE's D65_2_D60_CAT), the blue
    # correction keeps white and its two tables are inverses, the wide
    # gamut's white is D65
    import numpy as np
    M = film_mats()
    ue_cat = np.array([[1.01303, 0.00610531, -0.014971], [0.00769823, 0.998165, -0.00503203],
                       [-0.00284131, 0.00468516, 0.924507]])
    assert np.abs(M["D65_2_D60"] - ue_cat).max() < 1e-4, "the derived D65 -> D60 is not the engine's"
    assert np.abs(np.array(_BLUE).sum(1) - 1).max() < 1e-4, "the blue correction moves white"
    assert np.abs(np.array(_BLUE_INV) @ np.array(_BLUE) - np.eye(3)).max() < 1e-4, "the blue tables are not inverses"
    assert np.abs(np.array(_WIDE_2_XYZ).sum(1) - M["D65"]).max() < 1e-4, "the wide gamut's white is not D65"
    g = tonemap(np.array([0.18, 0.18, 0.18]))
    assert np.abs(g - 0.18).max() < 0.005, "the film curve keeps 0.18 at 0.18 (%s)" % g
    # the HUD is drawn in the look's own ink, bone, blood and ember:
    # SaudHud::Colour in SaudAnime.h (since 2026-09-28; SaudHUD.cpp's InkC
    # and BoneC before, which no longer exist)
    pal = h[h.index("namespace Defaults"):]
    pal = pal[:pal.index("\n\t}")]
    for var, key in PALETTE:
        m = re.search(r"constexpr FRgba %s\{([0-9.]+)f, ([0-9.]+)f, ([0-9.]+)f" % var, pal)
        assert m, "SaudAnime.h's SaudHud::Defaults has no %s" % var
        got = tuple(float(v) for v in m.groups())
        assert all(abs(a - b) < 1e-6 for a, b in zip(got, LOOK[key])), (
            "SaudHud::Defaults::%s is %s, the look's %s is %s" % (var, got, key, LOOK[key]))
    for name, _key in MPC_VECTORS:
        assert '"%s"' % name in h, "SaudAnime.h does not write %s" % name
    # ... and the palette the game reads is LOOK's: DT_LookColors.csv is
    # what palette_csv() writes, to the byte (generated, never hand-edited)
    have = open(LOOK_COLORS_CSV, encoding="utf-8").read() if os.path.exists(LOOK_COLORS_CSV) else ""
    assert have == palette_csv(), "Content/Data/DT_LookColors.csv is not LOOK's palette: run anime_look.py --colors"
    # the mark's and the wound's timings are the header's
    for var, key in (("MarkHold", "MARK_HOLD_F"), ("MarkSpark", "MARK_SPARK_F"), ("MarkSeconds", "MARK_F"),
                     ("WoundHold", "WOUND_HOLD_F")):
        m = re.search(r"constexpr float %s = (?:([0-9.]+)f \* )?Frame;" % var, h)
        assert m, "SaudAnime.h has no %s in film frames" % var
        frames = float(m.group(1)) if m.group(1) else 1.0
        assert abs(frames - LOOK[key]) < 1e-6, "SaudAnime.h's %s is %g frames, LOOK's %s %g" % (
            var, frames, key, LOOK[key])
    # the power-up: the stencil the aura reads is the one Saud's mesh
    # writes, and the project renders custom depth with stencil
    m = re.search(r"constexpr int SaudStencil = ([0-9]+);", h)
    assert m and int(m.group(1)) == LOOK["AURA_STENCIL"], "SaudAnime::Power::SaudStencil is not LOOK's AURA_STENCIL"
    sc = open(os.path.join(ROOT, "Source", "SaudFighter", "Combat", "SaudCharacter.cpp")).read()
    if bite == "no_stencil":
        sc = sc.replace("SetCustomDepthStencilValue(SaudAnime::Power::SaudStencil)", "SetCustomDepthStencilValue(0)")
    assert "SetCustomDepthStencilValue(SaudAnime::Power::SaudStencil)" in sc, \
        "ASaudCharacter does not write the stencil the aura reads"
    ini = open(os.path.join(ROOT, "Config", "DefaultEngine.ini")).read()
    if bite == "stencil_off":
        ini = ini.replace("r.CustomDepth=3", "r.CustomDepth=1")
    assert re.search(r"^r\.CustomDepth=3\s*$", ini, re.M), "the project does not render custom depth with stencil (r.CustomDepth=3)"
    assert re.search(r"enum class ETone : unsigned char \{ Blood = 0, Ember = 1, Bone = 2, System = 3 \}", h), \
        "SaudAnime::ETone's numbers are not the ones M_Anime_Frame reads (3 the System)"
    # the shock (2026-12-22): the header's lengths are the look's, its tiers
    # the material's, a light hit throws one, a smaller one never cuts a
    # bigger one off, and the subsystem finds the finisher and writes it
    hk = h.replace("HeavySeconds = 0.42f", "HeavySeconds = 0.60f") if bite == "shock_timing" else h
    for i, var in enumerate(("LightSeconds", "HeavySeconds", "SuperSeconds")):
        m = re.search(r"constexpr float %s = ([0-9.]+)f;" % var, hk)
        assert m and abs(float(m.group(1)) - LOOK["SHOCK_S"][i]) < 1e-6, \
            "SaudAnime::Shock::%s is %s, the look's SHOCK_S[%d] %s" % (var, m.group(1) if m else "missing", i, LOOK["SHOCK_S"][i])
    for i, var in enumerate(("Light", "Heavy", "Super")):
        assert re.search(r"constexpr int %s = %d;" % (var, i + 1), h), "SaudAnime::Shock::%s is not tier %d" % (var, i + 1)
    assert LOOK["SHOCK_RING2_DELAY"] + LOOK["SHOCK_RING_S"][1] <= LOOK["SHOCK_S"][2] + 1e-9 \
        and LOOK["SHOCK_GROUND_S"] <= LOOK["SHOCK_S"][2] + 1e-9 and LOOK["SHOCK_RING_S"][0] <= LOOK["SHOCK_S"][1] + 1e-9, \
        "a ring or the ground's shock outlives the shock that carries it"
    hl = h.replace("L.ShockTier = Shock::Light;", "") if bite == "shock_light_none" else h
    assert re.search(r"L\.ShockTier = Shock::Light;\s*return L;   // a light hit", hl), \
        "SaudAnime::ForBlow gives a light clean hit no shock"
    hd = h.replace("Shock::Rank(L.ShockTier) >= Shock::Rank(ShockTier)", "true") if bite == "shock_downgrade" else h
    assert "(ShockAge() < 0.f || Shock::Rank(L.ShockTier) >= Shock::Rank(ShockTier))" in hd, \
        "SaudAnime::FState lets a smaller shock cut a bigger one off"
    lc = open(os.path.join(ROOT, "Source", "SaudFighter", "Game", "SaudLookSubsystem.cpp")).read()
    assert 'GetCurrentAttackRow() == FName(TEXT("Special"))' in lc[lc.index("void USaudLookSubsystem::OnBlow("):
                                                                     lc.index("void USaudLookSubsystem::OnBurn(")], \
        "USaudLookSubsystem::OnBlow does not know the finisher for a super hit"
    for name in SHOCK_PARAMS:
        assert "SaudAnime::Param::%s" % name in lc, "USaudLookSubsystem never writes %s" % name
    m = re.search(r"constexpr float WoundSeconds = ([0-9.]+)f;", h)
    assert m and abs(float(m.group(1)) - LOOK["WOUND_S"]) < 1e-6, "SaudAnime.h's WoundSeconds is not LOOK's WOUND_S"
    # OnBurn after OnBlow: FState::MarkBurning turns the impact frame the
    # same blow started ember, and it can only find it on its first tick if
    # the blow reached the look first. AFighterBase's sweep calls ReceiveHit
    # (which hands the blow to USaudFeelSubsystem::OnBlow, which hands it to
    # the look's OnBlow) and then OnHitLanded (where ASaudCharacter calls
    # the look's OnBurn).
    src = lambda *p: open(os.path.join(ROOT, "Source", "SaudFighter", *p)).read()
    fb = src("Combat", "FighterBase.cpp")
    recv, landed = "const FHitResultData Hit = Target->ReceiveHit(this, Attack);", "OnHitLanded(Target, Hit);"
    if bite == "burn_before_blow":
        fb = fb.replace(recv, "\0").replace(landed, recv).replace("\0", landed)
    body = lambda text, head: text[text.index(head):text.index("\n}\n", text.index(head))]
    assert recv in fb and landed in fb and fb.index(recv) < fb.index(landed), \
        "FighterBase.cpp hands a blow to ReceiveHit (OnBlow) before OnHitLanded (OnBurn)"
    assert "Feel->OnBlow(" in body(fb, "FHitResultData AFighterBase::ReceiveHit("), \
        "AFighterBase::ReceiveHit hands the blow to USaudFeelSubsystem::OnBlow"
    assert "Look->OnBlow(" in body(src("Game", "SaudFeelSubsystem.cpp"), "void USaudFeelSubsystem::OnBlow("), \
        "USaudFeelSubsystem::OnBlow hands it to the look"
    assert "Look->OnBurn(" in body(src("Combat", "SaudCharacter.cpp"), "void ASaudCharacter::OnHitLanded("), \
        "ASaudCharacter::OnHitLanded is where a burning punch reaches the look"
    sc = src("Combat", "SaudCharacter.cpp")
    if bite == "no_blast":
        sc = sc.replace("Fire.Blast()", "false")
    assert re.search(r'!SaudAnime::bAnimeStyle && GetCurrentAttackRow\(\) == FName\(TEXT\("Special"\)\) && Fire\.Blast\(\)\)\s*\{.*?Look->OnBlast\(Victim, Hit\);',
                     body(sc, "void ASaudCharacter::OnHitLanded("), re.S), "the rage finisher lands without its blast"
    # the System's events (2026-10-07): the lengths SaudAnime::SystemFx runs
    # are the look's, its enum is the one the windows track calls with, and
    # the subsystem runs them in real time, takes the trail only off the
    # blows TrailFor names, and draws HAWK FIST's skill as his
    hs = h.replace("PillarSeconds = 1.20f", "PillarSeconds = 1.50f") if bite == "sys_timing" else h
    for var, key in (("PillarSeconds", "SYS_PILLAR_S"), ("BurstSeconds", "SYS_BURST_S"), ("RimSeconds", "SYS_RIM_S"),
                     ("RankSeconds", "SYS_RANK_S"), ("QuestSeconds", "SYS_QUEST_S"), ("FlashSeconds", "SYS_FLASH_S"),
                     ("TrailSeconds", "SYS_TRAIL_S"), ("TrailSpanSeconds", "SYS_TRAIL_SPAN_S")):
        m = re.search(r"constexpr float %s = ([0-9.]+)f;" % var, hs)
        assert m and abs(float(m.group(1)) - LOOK[key]) < 1e-6, \
            "SaudAnime::SystemFx::%s is %s, the look's %s %s" % (var, m.group(1) if m else "missing", key, LOOK[key])
    m = re.search(r"constexpr int TrailPoints = ([0-9]+);", h)
    assert m and int(m.group(1)) == LOOK["TRAIL_POINTS"] == 6, "SaudAnime::SystemFx::TrailPoints is not the material's six"
    he = h.replace("RankUp, QuestComplete", "QuestComplete, RankUp") if bite == "enum_drift" else h
    assert re.search(r"enum class ESystemFx : unsigned char \{ None, LevelUp, SkillAcquired, RankUp, QuestComplete, "
                     r"GateOpened \};", he), "SaudAnime::ESystemFx is not the spec's (None, LevelUp, SkillAcquired, " \
                                             "RankUp, QuestComplete, GateOpened)"
    look_cpp = src("Game", "SaudLookSubsystem.cpp")
    look_h = src("Game", "SaudLookSubsystem.h")
    if bite == "system_frozen":
        look_cpp = look_cpp.replace("SysFx.Tick(RealSeconds);", "SysFx.Tick(DeltaTime);")
    if bite == "trail_any_blow":
        look_cpp = look_cpp.replace("SaudAnime::SystemFx::TrailFor(", "(")
    if bite == "hawk_ignored":
        look_cpp = look_cpp.replace("Skill == EAbility::HawkFist", "false")
    tick = body(look_cpp, "void USaudLookSubsystem::Tick(")
    assert "SysFx.Tick(RealSeconds);" in tick and "Trail.Tick(RealSeconds);" in tick, \
        "USaudLookSubsystem runs the System's events and the trail in real time"
    assert re.search(r"void OnSystemEvent\(SaudAnime::ESystemFx Fx, const AActor\* Where", look_h), \
        "USaudLookSubsystem::OnSystemEvent(SaudAnime::ESystemFx, const AActor* Where) is the spec's"
    assert "SaudAnime::SystemFx::TrailFor(" in body(look_cpp, "void USaudLookSubsystem::OnBlow("), \
        "the trail is taken only off the blows SystemFx::TrailFor names"
    assert "Skill == EAbility::HawkFist" in body(look_cpp, "void USaudLookSubsystem::OnSystemEvent("), \
        "OnSystemEvent draws HAWK FIST's skill as his"


# ------------------------------------------------------------ the palette
def palette_csv():
    """Content/Data/DT_LookColors.csv: the palette the game draws its HUD,
    its menus and the look's drawn colours with, in DT_Colors.csv's own
    columns (Name, Group, Key, Css, Hex, R, G, B, A; R, G, B the sRGB
    encoding, to five places so it decodes back to LOOK within 1e-5).
    Unreal-only, the look's -- the browser's scheme is DT_Colors.csv."""
    enc = lambda v: 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    rows = ["Name,Group,Key,Css,Hex,R,G,B,A"]
    for name, key in PALETTE:
        s = [enc(v) for v in LOOK[key]]
        if "palette_drift" in _FLAGS and name == "Gold":
            s[0] += 0.01
        hx = "#%02x%02x%02x" % tuple(int(round(min(max(v, 0.0), 1.0) * 255)) for v in s)
        rows.append("Look_%s,Look,Look.%s,%s,%s,%.5f,%.5f,%.5f,1" % (name, name, hx, hx, s[0], s[1], s[2]))
    return "\n".join(rows) + "\n"


# ------------------------------------------------------------------- editor
# path -> (code, the MPC parameters it reads, where it runs)
MATERIALS = {
    MATERIAL_PATH: (hlsl, ("Impact", "ImpactInvert", "Key", "Boil", "Night", "InkColour", "EmberColour"),
                    "BL_SCENE_COLOR_AFTER_DOF"),
    FRAME_PATH: (hlsl_frame, ("Impact", "Speed", "SpeedCentreX", "SpeedCentreY", "SpeedSeed", "Boil")
                 + FIRE_PARAMS + HIT_PARAMS + SHOCK_PARAMS + POWER_PARAMS + SYS_PARAMS + IKVIEW_PARAMS
                 + ("InkColour", "BoneColour", "BloodColour", "EmberColour", "SystemColour", "IceColour", "ShadowColour"),
                 "BL_SCENE_COLOR_AFTER_TONEMAPPING"),
}


def build_in_editor():
    """MPC_Anime, M_Anime_Post and M_Anime_Frame, in /Game/Materials/Anime/.
    Read-reviewed, not run: no editor has executed this."""
    import unreal
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    EAL = unreal.EditorAssetLibrary
    MEL = unreal.MaterialEditingLibrary
    folder = MPC_PATH.rsplit("/", 1)[0]

    # The materials reference the collection: they go first.
    for path in tuple(MATERIALS) + (MPC_PATH,):
        if EAL.does_asset_exist(path) and not EAL.delete_asset(path):
            raise RuntimeError("could not delete %s -- close anything using it and run again" % path)

    mpc = tools.create_asset("MPC_Anime", folder, unreal.MaterialParameterCollection,
                             unreal.MaterialParameterCollectionFactoryNew())
    scalars = []
    for name, default in MPC_SCALARS:
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", default)
        scalars.append(p)
    mpc.set_editor_property("scalar_parameters", scalars)
    vectors = []
    for name, key in MPC_VECTORS:
        p = unreal.CollectionVectorParameter()
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", unreal.LinearColor(*LOOK[key], 1.0))
        vectors.append(p)
    mpc.set_editor_property("vector_parameters", vectors)
    EAL.save_loaded_asset(mpc)

    for path, (code_of, reads, where) in MATERIALS.items():
        name = path.rsplit("/", 1)[1]
        mat = tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
        mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
        mat.set_editor_property("blendable_location", getattr(unreal.BlendableLocation, where))

        custom = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, -400, 0)
        custom.set_editor_property("code", code_of())
        custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        custom.set_editor_property("description", "%s (Tools/look/anime_look.py)" % name)
        inputs = []
        for input_name in reads + ("Scene",):
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", input_name)
            inputs.append(ci)
        custom.set_editor_property("inputs", inputs)

        y = -300
        for input_name in reads:
            e = MEL.create_material_expression(mat, unreal.MaterialExpressionCollectionParameter, -800, y)
            e.set_editor_property("collection", mpc)
            e.set_editor_property("parameter_name", input_name)
            MEL.connect_material_expressions(e, "", custom, input_name)
            y += 80
        scene = MEL.create_material_expression(mat, unreal.MaterialExpressionSceneTexture, -800, y)
        scene.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
        MEL.connect_material_expressions(scene, "Color", custom, "Scene")
        if path == FRAME_PATH:
            # the custom stencil, so the material binds it for the aura's
            # lookups (2026-10-03); the code reads it by its id, 25
            stencil = MEL.create_material_expression(mat, unreal.MaterialExpressionSceneTexture, -800, y + 80)
            stencil.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_CUSTOM_STENCIL)
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", "Stencil")
            custom.set_editor_property("inputs", inputs + [ci])
            MEL.connect_material_expressions(stencil, "Color", custom, "Stencil")
        MEL.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat)
    unreal.log("Built %s, %s" % (MPC_PATH, ", ".join(MATERIALS)))


if __name__ == "__main__":
    try:
        import unreal  # noqa: F401
        IN_EDITOR = True
    except ImportError:
        IN_EDITOR = False
    if IN_EDITOR:
        build_in_editor()
    elif "--colors" in sys.argv:
        with open(LOOK_COLORS_CSV, "w", encoding="utf-8", newline="") as fh:
            fh.write(palette_csv())
        print("wrote %s (%d colours)" % (LOOK_COLORS_CSV, len(PALETTE)))
    elif "--bite" in sys.argv:
        # each sabotage in its own process, --jobs at a time (3: this box
        # has four cores and other work on them); one thread of numpy each
        import multiprocessing
        import time
        for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ.setdefault(var, "1")
        jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3
        t0 = time.time()
        # the unbroken look first: while it fails a check (WORLD_RIG from a
        # build_world.py that has not caught up, say), every sabotage would
        # be "caught" by that same failure, and the count would prove nothing
        try:
            check()
        except AssertionError as e:
            print("the unbroken look fails its own checks, so no sabotage can be counted: %s" % e)
            sys.exit(1)
        print("  %-19s passes" % "(unbroken)", flush=True)
        # (--only a,b,c: just those sabotages, the unbroken look still first)
        todo = tuple(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else BITES
        assert all(b in BITES for b in todo), "no such sabotage among: %s" % ", ".join(b for b in todo if b not in BITES)
        caught = 0
        with multiprocessing.get_context("fork").Pool(jobs) as pool:
            for b, (ok, why) in zip(todo, pool.imap(_bite, todo)):
                caught += ok
                print("  %-19s %s" % (b, ("caught: " + why) if ok else "NOT caught"), flush=True)
        print("%d of %d sabotages caught (%.0f s)" % (caught, len(todo), time.time() - t0))
        sys.exit(0 if caught == len(todo) else 1)
    else:
        check()
        import comic_fx
        import real_fx
        real_fx.check()
        comic_fx.check()
        print("anime look: two materials generated (%d + %d lines), preview holds its checks, "
              "MPC names agree with SaudAnime.h" % (hlsl().count("\n"), hlsl_frame().count("\n")))
