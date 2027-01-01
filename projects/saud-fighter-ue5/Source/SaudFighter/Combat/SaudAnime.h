#pragma once

/**
 * The anime look's moving parts -- impact frames, speed lines, and the
 * manga HUD's shapes -- with no engine in it.
 *
 * Since 2026-09-24 (Riyadh) this build is drawn as a gritty fight seinen
 * (Baki, Kengan Ashura, Hajime no Ippo): asked as "make all theme game style
 * like adult japanese anime". The still half of the look -- flat tones, ink,
 * hatching, the banded sky -- is one post-process material,
 * M_Anime_Post, built from Tools/look/anime_look.py. This is the half that
 * moves: what a blow does to that material, through the Material Parameter
 * Collection MPC_Anime, and the geometry the HUD is drawn with.
 *
 * None of these numbers are the browser's. The browser build is stylised
 * its own way and has no impact frame; the timings here are anime's, and
 * they are in anime's unit, the frame at 24 a second, so that "one frame of
 * ink" means what an animator means by it. They run in REAL time, like
 * SaudFeel's shake: an impact frame is drawn during the freeze, and the
 * freeze stops the game's clock, not the picture's.
 *
 * Only blows that matter get one. An impact frame on every jab stops being
 * an impact: a heavy clean hit, a knockdown and a parry do; a light hit and
 * a block do not. Since 2026-09-28 (the dark seinen) the frame has a tone --
 * a blow's blood, a parry's bone, a burning punch's ember -- and a blow that
 * lands heavy leaves a mark where it landed, and, when it lands on the
 * player, a torn blood border round the screen (the wound).
 *
 * Header of free functions and plain structs, like SaudFeel.h, so
 * Tools/harness builds it with g++ and checks it (tests/anime.cpp).
 */

#if defined(SAUD_HARNESS)
	#include "HarnessTypes.h"
	#define SAUD_TEXT(s) s
#else
	#include "CoreMinimal.h"
	#define SAUD_TEXT(s) TEXT(s)
#endif
#include <cmath>

namespace SaudAnime
{
	// 2026-12-22, "remove graphics style and create full improve" (realistic
	// 3D). False: the engine's own picture -- no tones pass, no film pins, no
	// impact frame and no speed lines. The hit shock, HAWK FIST's fire and
	// the System's effects stay. True: the dark anime, as before.
	constexpr bool bAnimeStyle = false;

	// 2027-01-01, "make new visual theme style", settled on the author's
	// reference pictures: a bold cel-shaded comic. The drawing only -- the
	// tones pass (flat tones, black lines, dots and stripes in the shadows,
	// the painted sky) and the film pins its preview models, laid over the
	// realistic hits and fire above. The dark anime's own effects stay with
	// bAnimeStyle.
	constexpr bool bComicStyle = true;

#if defined(SAUD_HARNESS)
	using SaudChar = char;
#else
	using SaudChar = TCHAR;
#endif
	// ------------------------------------------------------------ the assets
	// Built in the editor by Tools/look/anime_look.py, which checks these
	// names against its own.
	constexpr const SaudChar* CollectionPath = SAUD_TEXT("/Game/Materials/Anime/MPC_Anime.MPC_Anime");
	/** The tones and the ink, before tonemapping. */
	constexpr const SaudChar* PostMaterialPath = SAUD_TEXT("/Game/Materials/Anime/M_Anime_Post.M_Anime_Post");
	/** The speed lines and the impact frame's hard cut, after tonemapping
	    (so after TSR and bloom, which would soften a one-frame cut). */
	constexpr const SaudChar* FrameMaterialPath = SAUD_TEXT("/Game/Materials/Anime/M_Anime_Frame.M_Anime_Frame");

	/** What the look's volume pins in the engine's own post-process
	    (2026-10-03, "improve colors accuracy"): the film curve at UE 5's
	    defaults, set rather than inherited so a level's volume or a project
	    setting cannot make the game differ from the preview, which models
	    exactly this curve (anime_look.FILM, checked against these); and the
	    engine's vignette, bloom, grain and colour fringe off -- the look
	    draws its own vignette in M_Anime_Frame and none of the others, and
	    each would land on the picture before that material sees it. */
	namespace Film
	{
		constexpr float Slope = 0.88f;
		constexpr float Toe = 0.55f;
		constexpr float Shoulder = 0.26f;
		constexpr float BlackClip = 0.0f;
		constexpr float WhiteClip = 0.04f;
		constexpr float BlueCorrection = 0.6f;
		constexpr float ExpandGamut = 1.0f;
		constexpr float ToneCurveAmount = 1.0f;
		constexpr float Vignette = 0.0f;
		constexpr float Bloom = 0.0f;
		constexpr float Grain = 0.0f;
		constexpr float Fringe = 0.0f;
	}

	namespace Param
	{
		constexpr const SaudChar* Impact = SAUD_TEXT("Impact");
		constexpr const SaudChar* ImpactInvert = SAUD_TEXT("ImpactInvert");
		constexpr const SaudChar* Speed = SAUD_TEXT("Speed");
		constexpr const SaudChar* SpeedCentreX = SAUD_TEXT("SpeedCentreX");
		constexpr const SaudChar* SpeedCentreY = SAUD_TEXT("SpeedCentreY");
		constexpr const SaudChar* SpeedSeed = SAUD_TEXT("SpeedSeed");
		constexpr const SaudChar* Key = SAUD_TEXT("Key");
		/** The ink's brush pressure and the film grain move on twos: FState::
		    Seed(), written every tick (SpeedSeed only while the speed lines
		    are up). Since 2026-09-28. */
		constexpr const SaudChar* Boil = SAUD_TEXT("Boil");
		/** 1 on a night level (the monkey island, the first level): the comic
		    paints a night's sky and air there, a day's everywhere else. */
		constexpr const SaudChar* Night = SAUD_TEXT("Night");
		/** The palette the look draws its ink, bone, blood and ember with
		    (2026-10-03): vectors, linear, from the live palette, so the
		    impact cut, the speed lines, the mark and the wound are the
		    data's colours too. */
		constexpr const SaudChar* InkColour = SAUD_TEXT("InkColour");
		constexpr const SaudChar* BoneColour = SAUD_TEXT("BoneColour");
		constexpr const SaudChar* BloodColour = SAUD_TEXT("BloodColour");
		constexpr const SaudChar* EmberColour = SAUD_TEXT("EmberColour");
		/** The System's three (2026-10-03): the cerise a heavy blow's impact
		    frame, the mark's drops and a share of the speed lines are drawn
		    in; the ice (cream) of the mark's star, the aura's core and the
		    eyes; the pink of Saud's aura. */
		constexpr const SaudChar* SystemColour = SAUD_TEXT("SystemColour");
		constexpr const SaudChar* IceColour = SAUD_TEXT("IceColour");
		constexpr const SaudChar* ShadowColour = SAUD_TEXT("ShadowColour");
		/** Since 2026-09-28, the hit effects of the dark seinen: the impact
		    frame's tone (ETone as a number: 0 blood, 1 ember, 2 bone), the
		    player's wound border, and the mark at the point of contact --
		    its age (-1: none), where it is (viewport fraction, Y down), how
		    deep (cm), one figure pixel there (share of the viewport's
		    height, as the fire's) and its seed. */
		constexpr const SaudChar* ImpactTone = SAUD_TEXT("ImpactTone");
		constexpr const SaudChar* Wound = SAUD_TEXT("Wound");
		constexpr const SaudChar* MarkAge = SAUD_TEXT("MarkAge");
		constexpr const SaudChar* MarkX = SAUD_TEXT("MarkX");
		constexpr const SaudChar* MarkY = SAUD_TEXT("MarkY");
		constexpr const SaudChar* MarkDepth = SAUD_TEXT("MarkDepth");
		constexpr const SaudChar* MarkScale = SAUD_TEXT("MarkScale");
		constexpr const SaudChar* MarkSeed = SAUD_TEXT("MarkSeed");
		/** The shock (2026-12-22): what a blow throws -- its age in real
		    seconds (< 0: none), its tier (SaudAnime::Shock), whether it is a
		    burning punch's, where the contact is on the screen (0..1 of the
		    viewport, Y down), the blow's direction there (ScreenWay: as long
		    as it is side-on), how deep and how big a figure pixel is, its
		    seed, and the ground under the man hit. */
		constexpr const SaudChar* ShockAge = SAUD_TEXT("ShockAge");
		constexpr const SaudChar* ShockTier = SAUD_TEXT("ShockTier");
		constexpr const SaudChar* ShockEmber = SAUD_TEXT("ShockEmber");
		constexpr const SaudChar* ShockX = SAUD_TEXT("ShockX");
		constexpr const SaudChar* ShockY = SAUD_TEXT("ShockY");
		constexpr const SaudChar* ShockDirX = SAUD_TEXT("ShockDirX");
		constexpr const SaudChar* ShockDirY = SAUD_TEXT("ShockDirY");
		constexpr const SaudChar* ShockDepth = SAUD_TEXT("ShockDepth");
		constexpr const SaudChar* ShockScale = SAUD_TEXT("ShockScale");
		constexpr const SaudChar* ShockSeed = SAUD_TEXT("ShockSeed");
		constexpr const SaudChar* ShockFootX = SAUD_TEXT("ShockFootX");
		constexpr const SaudChar* ShockFootY = SAUD_TEXT("ShockFootY");
		/** Saud's power-up (2026-10-03, the System's style): the aura's
		    strength (FPower::Level, 0 none), where his middle is on the
		    screen (viewport fraction, Y down), how deep (cm) and one figure
		    pixel there (share of the viewport's height, as the fire's); and
		    his two eyes the same way (one depth and scale for both). */
		constexpr const SaudChar* Aura = SAUD_TEXT("Aura");
		constexpr const SaudChar* AuraX = SAUD_TEXT("AuraX");
		constexpr const SaudChar* AuraY = SAUD_TEXT("AuraY");
		constexpr const SaudChar* AuraDepth = SAUD_TEXT("AuraDepth");
		constexpr const SaudChar* AuraScale = SAUD_TEXT("AuraScale");
		constexpr const SaudChar* AuraTime = SAUD_TEXT("AuraTime");
		constexpr const SaudChar* EyeX0 = SAUD_TEXT("EyeX0");
		constexpr const SaudChar* EyeY0 = SAUD_TEXT("EyeY0");
		constexpr const SaudChar* EyeX1 = SAUD_TEXT("EyeX1");
		constexpr const SaudChar* EyeY1 = SAUD_TEXT("EyeY1");
		constexpr const SaudChar* EyeDepth = SAUD_TEXT("EyeDepth");
		constexpr const SaudChar* EyeScale = SAUD_TEXT("EyeScale");
		/** The System's events seen in the picture (2026-10-07, SystemFx
		    below): each effect's age in real seconds (-1: none), HAWK FIST's
		    skill (1: pink and ember), Saud's middle and his feet on the
		    screen (viewport fraction, Y down), how deep (cm) and one figure
		    pixel there (share of the viewport's height, as the fire's); the
		    gate's flash the same way. */
		constexpr const SaudChar* SysPillarAge = SAUD_TEXT("SysPillarAge");
		constexpr const SaudChar* SysBurstAge = SAUD_TEXT("SysBurstAge");
		constexpr const SaudChar* SysBurstHawk = SAUD_TEXT("SysBurstHawk");
		constexpr const SaudChar* SysRankAge = SAUD_TEXT("SysRankAge");
		constexpr const SaudChar* SysQuestAge = SAUD_TEXT("SysQuestAge");
		constexpr const SaudChar* SysFlashAge = SAUD_TEXT("SysFlashAge");
		constexpr const SaudChar* SysX = SAUD_TEXT("SysX");
		constexpr const SaudChar* SysY = SAUD_TEXT("SysY");
		constexpr const SaudChar* SysFootX = SAUD_TEXT("SysFootX");
		constexpr const SaudChar* SysFootY = SAUD_TEXT("SysFootY");
		constexpr const SaudChar* SysDepth = SAUD_TEXT("SysDepth");
		constexpr const SaudChar* SysScale = SAUD_TEXT("SysScale");
		constexpr const SaudChar* SysFlashX = SAUD_TEXT("SysFlashX");
		constexpr const SaudChar* SysFlashY = SAUD_TEXT("SysFlashY");
		constexpr const SaudChar* SysFlashDepth = SAUD_TEXT("SysFlashDepth");
		constexpr const SaudChar* SysFlashScale = SAUD_TEXT("SysFlashScale");
		/** The trail of a heavy blow of Saud's (2026-10-07): its age in real
		    seconds (-1: none), its points newest (the contact) first, how
		    deep (the nearest point, cm) and one figure pixel there. */
		constexpr const SaudChar* TrailAge = SAUD_TEXT("TrailAge");
		constexpr const SaudChar* TrailDepth = SAUD_TEXT("TrailDepth");
		constexpr const SaudChar* TrailScale = SAUD_TEXT("TrailScale");
		constexpr const SaudChar* TrailBurn = SAUD_TEXT("TrailBurn");   // 1: a burning punch's, drawn as fire
		constexpr const SaudChar* TrailX[6] = {SAUD_TEXT("TrailX0"), SAUD_TEXT("TrailX1"), SAUD_TEXT("TrailX2"),
		                                       SAUD_TEXT("TrailX3"), SAUD_TEXT("TrailX4"), SAUD_TEXT("TrailX5")};
		constexpr const SaudChar* TrailY[6] = {SAUD_TEXT("TrailY0"), SAUD_TEXT("TrailY1"), SAUD_TEXT("TrailY2"),
		                                       SAUD_TEXT("TrailY3"), SAUD_TEXT("TrailY4"), SAUD_TEXT("TrailY5")};
	}

	/** The System's events the picture shows (2026-10-07, the windows track
	    calls USaudLookSubsystem::OnSystemEvent with one). unsigned char is
	    the engine's uint8. */
	enum class ESystemFx : unsigned char { None, LevelUp, SkillAcquired, RankUp, QuestComplete, GateOpened };

	// ------------------------------------------------------------- the frame
	constexpr float Frame = 1.f / 24.f;        // one frame of film
	constexpr float OnTwos = 2.f * Frame;      // the speed lines redraw on twos

	/** What the impact frame's light half is: since 2026-10-03 (the
	    System's style) a heavy blow's or a knockdown's SYSTEM cerise -- a
	    hot pink flash -- where it was the dark seinen's BLOOD (2026-09-28);
	    a parry's BONE (the reversal, as paper was); and EMBER only for what
	    burns -- a burning HAWK FIST punch's own frame (FState::MarkBurning).
	    Blood keeps its number and is drawn by nothing ForBlow asks for now.
	    The numbers are what M_Anime_Frame reads from MPC_Anime.ImpactTone. */
	enum class ETone : unsigned char { Blood = 0, Ember = 1, Bone = 2, System = 3 };

	/** An impact frame's shape: how long, which of its halves are the
	    flipped one (ink for its tone), and its tone. */
	struct FImpact
	{
		float Seconds = 0.f;
		bool bInvertFirst = false;
		bool bInvertSecond = false;
		ETone Tone = ETone::Blood;
	};

	/** The mark at the point of contact (since 2026-09-28): a needle star
	    with an ink edge -- ice since 2026-10-03, bone before -- full for
	    MarkHold -- at least the heavy freeze, SaudFeel::HitStopHeavy, so it
	    stands for the whole of it -- shrinking to nothing at MarkSpark, and
	    drops flung out of it and falling -- the System's cerise, blood
	    before -- gone at MarkSeconds. Heavy clean hits and knockdowns only. */
	constexpr float MarkHold = 3.f * Frame;
	constexpr float MarkSpark = 4.f * Frame;
	constexpr float MarkSeconds = 6.f * Frame;

	/** The wound: a torn blood border round the screen when the PLAYER is
	    hit heavy or knocked down -- the "you were hurt" the picture had no
	    cue for. Full for one film frame, then straight down to nothing at
	    WoundSeconds. */
	constexpr float WoundSeconds = 0.30f;
	constexpr float WoundHold = Frame;

	/** The shock (2026-12-22, "make fighting hits and super hits full highest
	    quality and motion and vfx"): what a clean blow throws off the point
	    of contact, by its tier. Light: a fan of sparks along the blow.
	    Heavy (a heavy hit or a knockdown): more of them and a ring. Super
	    (the rage finisher, or a burning HAWK FIST punch): sparks all round,
	    two rings, and a ring and dust on the ground under the man hit.
	    Blocks and parries throw nothing in the anime style: nothing landed.
	    In the realistic one (2026-12-23) a guard's stop throws a few pale
	    sparks back off the guard, and a parry more of them and a ring of
	    light. Its lengths are the look's (Tools/look/anime_look.py, SHOCK_S,
	    and real_fx.py's LIFE; checked). */
	namespace Shock
	{
		constexpr int None = 0;
		constexpr int Light = 1;
		constexpr int Heavy = 2;
		constexpr int Super = 3;
		constexpr int Block = 4;
		constexpr int Parry = 5;
		constexpr float LightSeconds = 0.25f;
		constexpr float HeavySeconds = 0.42f;
		constexpr float SuperSeconds = 0.75f;
		constexpr float BlockSeconds = 0.24f;
		constexpr float ParrySeconds = 0.40f;
		/** How long a super hit's speed lines stay: longer than a knockdown's. */
		constexpr float SuperSpeedSeconds = 0.60f;

		inline float Seconds(int Tier)
		{
			switch (Tier)
			{
			case Light: return LightSeconds;
			case Heavy: return HeavySeconds;
			case Super: return SuperSeconds;
			case Block: return BlockSeconds;
			case Parry: return ParrySeconds;
			default:    return 0.f;
			}
		}

		/** Its weight against another's: a guard's stop is a light hit's, a
		    parry a super hit's -- the reversal is as big as anything landed. */
		inline int Rank(int Tier)
		{
			return Tier == Block ? Light : (Tier == Parry ? Super : Tier);
		}

		/** Nothing landed: it was stopped. */
		inline bool Stopped(int Tier)
		{
			return Tier == Block || Tier == Parry;
		}
	}

	/** A direction in the world as it lies on the screen (2026-12-23). Dx, Dy:
	    Cm of it projected, the aspect applied, Y down, in viewport heights;
	    Scale: one of the browser's figure pixels there, CmPerPx centimetres of
	    the world, the same way. What comes out points along it and is as long
	    as it is side-on: 1 across the picture, 0 straight at the camera. */
	inline void ScreenWay(float Dx, float Dy, float Cm, float CmPerPx, float Scale, float& OutX, float& OutY)
	{
		const float Whole = Cm / CmPerPx * Scale;
		const float Long = FMath::Max(Whole, static_cast<float>(std::sqrt(Dx * Dx + Dy * Dy)));   // (nearer the camera than its start, it is a little longer)
		OutX = Long > 1e-6f ? Dx / Long : 0.f;
		OutY = Long > 1e-6f ? Dy / Long : 0.f;
	}

	/** What one blow asks of the picture. */
	struct FBlowLook
	{
		FImpact Impact;
		float SpeedSeconds = 0.f;   // how long the speed lines stay
		float MarkLife = 0.f;       // MarkSeconds, or 0: no mark
		float WoundAmp = 0.f;       // 1 when the player is the one hit, or 0
		int ShockTier = Shock::None;   // what it throws off the contact
	};

	/** Heavy clean hit: one frame of ink and the System's cerise, a mark where
	    it landed.
	    Knockdown: two, the second flipped -- the cut to black a fall gets --
	    and a mark. Parry: two in bone, the first flipped, because the parry
	    is the reversal; no mark (nothing landed). Light hits and blocks:
	    nothing, so the big ones stay big. The wound only when the man hit is
	    the player (bVictimIsPlayer; defaulted so a caller that does not say
	    never wounds). Every clean blow throws a shock by its tier, and in the
	    realistic look what a guard or a parry stopped its own; a super
	    hit (bSuper: the rage finisher landing clean) is a knockdown's cut
	    whatever it does to him, with longer speed lines and the full shock. */
	inline FBlowLook ForBlow(bool bHeavy, bool bBlocked, bool bParried, bool bKnockdown,
	                         bool bVictimIsPlayer = false, bool bSuper = false)
	{
		FBlowLook L;
		if (bParried)
		{
			L.Impact = {2.f * Frame, true, false, ETone::Bone};
			L.SpeedSeconds = 0.30f;
			L.ShockTier = bAnimeStyle ? Shock::None : Shock::Parry;
			return L;
		}
		if (bBlocked)
		{
			L.ShockTier = bAnimeStyle ? Shock::None : Shock::Block;
			return L;
		}
		if (bSuper)
		{
			L.Impact = {2.f * Frame, false, true, ETone::System};
			L.SpeedSeconds = Shock::SuperSpeedSeconds;
			L.ShockTier = Shock::Super;
		}
		else if (bKnockdown)
		{
			L.Impact = {2.f * Frame, false, true, ETone::System};
			L.SpeedSeconds = 0.45f;
			L.ShockTier = Shock::Heavy;
		}
		else if (bHeavy)
		{
			L.Impact = {Frame, false, false, ETone::System};
			L.SpeedSeconds = 0.30f;
			L.ShockTier = Shock::Heavy;
		}
		else
		{
			L.ShockTier = Shock::Light;
			return L;   // a light hit
		}
		L.MarkLife = MarkSeconds;
		if (bVictimIsPlayer)
		{
			L.WoundAmp = 1.f;
		}
		return L;
	}

	/** Share of the speed lines' life they are at full strength before they
	    start to thin. */
	constexpr float SpeedHold = 0.35f;

	/** The picture's state between frames. Like SaudFeel::FState, a blow
	    only ever makes it bigger: a longer impact replaces a shorter one
	    that is running, never the other way; so does a wound. A new mark
	    always restarts the mark (it is where the new blow landed). */
	struct FState
	{
		FImpact Impact;
		float ImpactElapsed = 0.f;
		float SpeedTotal = 0.f;
		float SpeedElapsed = 0.f;
		float MarkTotal = 0.f;
		float MarkElapsed = 0.f;
		int MarkSerial = 0;          // one more for every mark: its seed
		float WoundAmp = 0.f;
		float WoundElapsed = 0.f;
		int ShockTier = Shock::None;
		float ShockElapsed = 0.f;
		bool bShockEmber = false;
		int ShockSerial = 0;         // one more for every shock: its seed
		float Clock = 0.f;

		void Add(const FBlowLook& L)
		{
			// a smaller shock never replaces a bigger one still running: a
			// jab after the finisher does not cut the finisher's rings off
			if (L.ShockTier > Shock::None && (ShockAge() < 0.f || Shock::Rank(L.ShockTier) >= Shock::Rank(ShockTier)))
			{
				ShockTier = L.ShockTier;
				ShockElapsed = 0.f;
				bShockEmber = false;
				ShockSerial = (ShockSerial + 1) % 997;
			}
			const float Left = Impact.Seconds - ImpactElapsed;
			if (L.Impact.Seconds > 0.f && L.Impact.Seconds >= Left)
			{
				Impact = L.Impact;
				ImpactElapsed = 0.f;
			}
			if (L.SpeedSeconds > 0.f && L.SpeedSeconds >= SpeedTotal - SpeedElapsed)
			{
				SpeedTotal = L.SpeedSeconds;
				SpeedElapsed = 0.f;
			}
			if (L.MarkLife > 0.f)
			{
				MarkTotal = L.MarkLife;
				MarkElapsed = 0.f;
				MarkSerial = (MarkSerial + 1) % 997;
			}
			if (L.WoundAmp > 0.f && L.WoundAmp >= WoundValue())
			{
				WoundAmp = L.WoundAmp;
				WoundElapsed = 0.f;
			}
		}

		void Tick(float RealSeconds)
		{
			Clock += RealSeconds;
			ImpactElapsed = FMath::Min(ImpactElapsed + RealSeconds, Impact.Seconds);
			SpeedElapsed = FMath::Min(SpeedElapsed + RealSeconds, SpeedTotal);
			MarkElapsed = FMath::Min(MarkElapsed + RealSeconds, MarkTotal);
			WoundElapsed = FMath::Min(WoundElapsed + RealSeconds, WoundSeconds);
			ShockElapsed = FMath::Min(ShockElapsed + RealSeconds, Shock::Seconds(ShockTier));
		}

		/** A burning HAWK FIST punch: the impact frame this same blow just
		    started goes ember. OnBurn arrives after OnBlow in the one call
		    (AFighterBase::ReceiveHit, then OnHitLanded -- anime_look.py
		    checks that order in the source), so the frame is still on its
		    first tick; a frame already running, and a parry's bone, are left
		    alone. */
		void MarkBurning()
		{
			if (Impact.Seconds > 0.f && ImpactElapsed <= 0.f && Impact.Tone == ETone::System)
			{
				Impact.Tone = ETone::Ember;
			}
			// ... and the shock the same blow just threw is a super hit's, in
			// the fire's colours. One that was stopped keeps its own: the
			// burst on the guard is all its fire.
			if (ShockTier > Shock::None && !Shock::Stopped(ShockTier) && ShockElapsed <= 0.f)
			{
				ShockTier = Shock::Super;
				bShockEmber = true;
			}
		}

		/** Seconds since the shock was thrown, in real time; -1 when there
		    is none. */
		float ShockAge() const
		{
			return ShockTier > Shock::None && ShockElapsed < Shock::Seconds(ShockTier) ? ShockElapsed : -1.f;
		}

		/** Its tier, as MPC_Anime.ShockTier: 0 when none. */
		float ShockTierValue() const
		{
			return ShockAge() >= 0.f ? static_cast<float>(ShockTier) : 0.f;
		}

		float ShockEmberValue() const
		{
			return ShockAge() >= 0.f && bShockEmber ? 1.f : 0.f;
		}

		/** New sparks for every shock. */
		float ShockSeed() const
		{
			return static_cast<float>(ShockSerial);
		}

		/** 1 while the impact frame is up, 0 otherwise: it is a cut, not a
		    fade. */
		float ImpactValue() const
		{
			return ImpactElapsed < Impact.Seconds ? 1.f : 0.f;
		}

		/** 1 while the half being shown is the flipped one. */
		float InvertValue() const
		{
			if (ImpactValue() <= 0.f)
			{
				return 0.f;
			}
			const bool bFirst = ImpactElapsed < 0.5f * Impact.Seconds;
			return (bFirst ? Impact.bInvertFirst : Impact.bInvertSecond) ? 1.f : 0.f;
		}

		/** The impact frame's tone, as MPC_Anime.ImpactTone: 0 when none. */
		float ToneValue() const
		{
			return ImpactValue() > 0.f ? static_cast<float>(static_cast<int>(Impact.Tone)) : 0.f;
		}

		/** The speed lines: full for the first SpeedHold of their life, then
		    thinning straight to nothing. */
		float SpeedValue() const
		{
			if (SpeedTotal <= 0.f || SpeedElapsed >= SpeedTotal)
			{
				return 0.f;
			}
			const float T = SpeedElapsed / SpeedTotal;
			return T <= SpeedHold ? 1.f : 1.f - (T - SpeedHold) / (1.f - SpeedHold);
		}

		/** Seconds since the mark was made, in real time; -1 when there is
		    none (M_Anime_Frame draws nothing at a negative age). */
		float MarkAge() const
		{
			return MarkElapsed < MarkTotal ? MarkElapsed : -1.f;
		}

		/** A new star and new drops for every mark. */
		float MarkSeed() const
		{
			return static_cast<float>(MarkSerial);
		}

		/** The wound border's strength: its blow's amp for WoundHold, then
		    straight down to 0 at WoundSeconds. */
		float WoundValue() const
		{
			if (WoundAmp <= 0.f || WoundElapsed >= WoundSeconds)
			{
				return 0.f;
			}
			if (WoundElapsed < WoundHold)
			{
				return WoundAmp;
			}
			return WoundAmp * (1.f - (WoundElapsed - WoundHold) / (WoundSeconds - WoundHold));
		}

		/** Changes every other frame of film, so the lines are redrawn on
		    twos, as a hand-drawn streak would be. */
		float Seed() const
		{
			return static_cast<float>(static_cast<int>(Clock / OnTwos) % 997);
		}
	};

	/**
	 * Saud's power-up (2026-10-03, "#94": the System's style, none of its
	 * names). When his rage is full a pink aura burns round him -- flat
	 * tongues of pink over a cream core, rising off his outline, drawn by
	 * M_Anime_Frame from the custom-stencil value SaudStencil his mesh
	 * writes -- and his eyes glow cream with a pink halo and a flare either
	 * side. Through the finisher it burns at full. The level eases up over
	 * RiseSeconds and down over FallSeconds, in real time (a blow's freeze
	 * holds the world, not the aura).
	 */
	namespace Power
	{
		constexpr float Ready = 0.55f;          // rage full
		constexpr float Finisher = 1.f;         // the finisher thrown
		constexpr float RiseSeconds = 0.25f;
		constexpr float FallSeconds = 0.60f;
		/** The custom-stencil value Saud's mesh writes (and nobody else's);
		    the project needs the custom depth-stencil pass with stencil
		    (r.CustomDepth=3). */
		constexpr int SaudStencil = 1;
		/** His eyes from the head joint, which is at the eye line (no eye
		    bones): this far forward along the face, this far apart. */
		constexpr float EyeForwardCm = 9.f;
		constexpr float EyeApartCm = 6.4f;

		/** How much of his eyes' light the camera sees (2026-12-23), by Facing:
		    his face's direction along the line from him to the camera. All of
		    it from in front, a glint from the side, none from behind. */
		inline float EyesSeen(float Facing)
		{
			const float T = FMath::Clamp((Facing + 0.05f) / 0.35f, 0.f, 1.f);
			return T * T * (3.f - 2.f * T);
		}

		inline float Target(bool bRageReady, bool bFinisher)
		{
			return bFinisher ? Finisher : (bRageReady ? Ready : 0.f);
		}

		struct FPower
		{
			float Level = 0.f;
			float Clock = 0.f;     // real seconds, MPC_Anime.AuraTime: the tongues rise on it

			void Tick(float TargetLevel, float RealSeconds)
			{
				Clock = FMath::Fmod(Clock + RealSeconds, 3600.f);
				const float T = FMath::Clamp(TargetLevel, 0.f, 1.f);
				if (Level < T)
				{
					Level = FMath::Min(T, Level + RealSeconds / RiseSeconds);
				}
				else
				{
					Level = FMath::Max(T, Level - RealSeconds / FallSeconds);
				}
			}
		};
	}

	/**
	 * The System's events, seen in the picture (2026-10-07: "the System,
	 * deeper", its style, none of its names). The windows say what happened;
	 * this is what the picture does at the same moment, drawn by
	 * M_Anime_Frame step 8d from the ages written here:
	 *
	 *  - LevelUp: a pillar of the System's cerise light rising round Saud from
	 *    the ground, flat-toned, inked, PillarSeconds;
	 *  - SkillAcquired: a ring burst off his middle and a brief cerise-cream rim
	 *    on him (BurstSeconds, RimSeconds) -- HAWK FIST's in pink and ember;
	 *  - RankUp: a wider, slower ring (RankSeconds);
	 *  - QuestComplete: a short glow round the screen's edge (QuestSeconds);
	 *  - GateOpened: a flash at the gate's own point on the screen
	 *    (FlashSeconds).
	 *
	 * And the System's energy on his strikes: a heavy blow of Saud's that
	 * lands leaves a thin cerise trail along the path his striking limb took
	 * the last TrailSpanSeconds, for TrailSeconds -- never an enemy's.
	 *
	 * All of it runs in REAL time, like FPower: a blow's freeze holds the
	 * world, not the System. Each effect has its own slot, so a quest that
	 * completes with a level and a rank shows all three; a second event of
	 * one kind restarts it.
	 */
	namespace SystemFx
	{
		constexpr float PillarSeconds = 1.20f;
		constexpr float BurstSeconds = 0.50f;
		constexpr float RimSeconds = 0.60f;
		constexpr float RankSeconds = 0.90f;
		constexpr float QuestSeconds = 0.80f;
		constexpr float FlashSeconds = 0.45f;
		constexpr float TrailSeconds = 0.36f;
		constexpr float TrailSpanSeconds = 0.12f;
		constexpr int TrailPoints = 6;

		/** How long an event's slot runs: a skill's slot lasts as long as
		    the longer of its ring and its rim. */
		inline float SecondsOf(ESystemFx Fx)
		{
			switch (Fx)
			{
			case ESystemFx::LevelUp:       return PillarSeconds;
			case ESystemFx::SkillAcquired: return BurstSeconds > RimSeconds ? BurstSeconds : RimSeconds;
			case ESystemFx::RankUp:        return RankSeconds;
			case ESystemFx::QuestComplete: return QuestSeconds;
			case ESystemFx::GateOpened:    return FlashSeconds;
			default:                       return 0.f;
			}
		}

		/** Drawn about Saud (projected from him each tick), rather than at
		    the gate or round the screen. */
		inline bool OnSaud(ESystemFx Fx)
		{
			return Fx == ESystemFx::LevelUp || Fx == ESystemFx::SkillAcquired || Fx == ESystemFx::RankUp;
		}

		constexpr int Slots = 6;   // ESystemFx's values, None's slot unused

		struct FEvents
		{
			float Age[Slots] = {-1.f, -1.f, -1.f, -1.f, -1.f, -1.f};
			bool bHawk = false;    // the skill showing is HAWK FIST

			void Add(ESystemFx Fx, bool bHawkFist = false)
			{
				if (Fx == ESystemFx::None)
				{
					return;
				}
				Age[static_cast<int>(Fx)] = 0.f;
				if (Fx == ESystemFx::SkillAcquired)
				{
					bHawk = bHawkFist;
				}
			}

			void Tick(float RealSeconds)
			{
				for (int i = 1; i < Slots; ++i)
				{
					if (Age[i] < 0.f)
					{
						continue;
					}
					Age[i] += RealSeconds;
					if (Age[i] >= SecondsOf(static_cast<ESystemFx>(i)))
					{
						Age[i] = -1.f;
					}
				}
			}

			/** Seconds since the event, real time; -1 when it is not showing. */
			float AgeOf(ESystemFx Fx) const
			{
				return Fx == ESystemFx::None ? -1.f : Age[static_cast<int>(Fx)];
			}

			/** Anything drawn about Saud is showing: he must be projected. */
			bool AnyOnSaud() const
			{
				return Age[static_cast<int>(ESystemFx::LevelUp)] >= 0.f
					|| Age[static_cast<int>(ESystemFx::SkillAcquired)] >= 0.f
					|| Age[static_cast<int>(ESystemFx::RankUp)] >= 0.f;
			}

			float HawkValue() const
			{
				return bHawk ? 1.f : 0.f;
			}
		};

		/** Which blows leave the trail: Saud's own heavy ones, and since
		    2026-12-23 his burning punches, that were not parried (a parry takes
		    the swing away) -- never a blow an enemy lands on him. */
		inline bool TrailFor(bool bAttackerIsPlayer, bool bHeavy, bool bParried, bool bBurning = false)
		{
			return bAttackerIsPlayer && (bHeavy || bBurning) && !bParried;
		}

		/** One place the striking limb's tip was, and when (real seconds). */
		struct FTrailSample
		{
			FVector P = FVector::ZeroVector;
			float T = 0.f;
		};

		/**
		 * The striking limb's path and the trail made from it. While a heavy
		 * swing of his runs, every tick pushes the tip's world position; a
		 * blow that lands takes the last TrailSpanSeconds of it as
		 * TrailPoints points at even times, the newest -- the contact -- first,
		 * and shows them for TrailSeconds. The points stay where they are in
		 * the world (an after-image), projected each tick.
		 */
		struct FTrail
		{
			static constexpr int Ring = 32;
			FTrailSample Samples[Ring];
			int Count = 0;
			int Next = 0;
			FVector Points[TrailPoints];
			float Age = -1.f;
			bool bFire = false;       // the one showing is a burning punch's

			void Push(const FVector& P, float T)
			{
				Samples[Next].P = P;
				Samples[Next].T = T;
				Next = (Next + 1) % Ring;
				Count = Count < Ring ? Count + 1 : Ring;
			}

			/** The swing is over (or another began): its path is forgotten.
			    A trail already showing is left alone. */
			void Forget()
			{
				Count = 0;
				Next = 0;
			}

			/** The i-th newest sample (0 the newest). */
			const FTrailSample& Newest(int i) const
			{
				return Samples[(Next - 1 - i + 2 * Ring) % Ring];
			}

			/** Where the tip was at time T: the samples either side, mixed;
			    before the first, the first. */
			FVector At(float T) const
			{
				for (int i = 0; i + 1 < Count; ++i)
				{
					const FTrailSample& A = Newest(i + 1);
					const FTrailSample& B = Newest(i);
					if (T >= A.T)
					{
						const float K = B.T > A.T ? FMath::Clamp((T - A.T) / (B.T - A.T), 0.f, 1.f) : 1.f;
						return A.P + (B.P - A.P) * K;
					}
				}
				return Newest(Count - 1).P;
			}

			/** A blow landed now: the last TrailSpanSeconds of the path become
			    the trail, a burning punch's of fire. False -- and nothing drawn --
			    with under two samples or a limb that has not moved. */
			bool Capture(bool bBurning = false)
			{
				if (Count < 2)
				{
					return false;
				}
				const float Now = Newest(0).T;
				for (int i = 0; i < TrailPoints; ++i)
				{
					Points[i] = At(Now - TrailSpanSeconds * static_cast<float>(i) / static_cast<float>(TrailPoints - 1));
				}
				if ((Points[0] - Points[TrailPoints - 1]).Size() < 1.0)
				{
					return false;
				}
				Age = 0.f;
				bFire = bBurning;
				return true;
			}

			void Tick(float RealSeconds)
			{
				if (Age < 0.f)
				{
					return;
				}
				Age += RealSeconds;
				if (Age >= TrailSeconds)
				{
					Age = -1.f;
				}
			}
		};
	}
}

/**
 * The HUD's shapes. Everything is laid out on a 1920 x 1080 page and
 * scaled by the screen's height, inside the TV title-safe area (the
 * outermost 5 % is left empty), with type big enough to read from a couch
 * -- CLAUDE.md's "the HUD is read at a distance".
 *
 * The look, since 2026-10-03 (the System's style): every part is a window
 * -- a plum panel cut at two corners, a glowing edge, a heading strip,
 * cream corner marks -- STATUS, COMBO and WARNING; see "the layout" below.
 * Since 2026-12-23 they are a frame round the two men, not a page over
 * them: about half as big, solid, so a heading reads over a day's sky, and
 * a boss's on one line under the men's feet. From 2026-09-28 it was a dark
 * seinen's page (an ink-wash sweep, leaning blood slashes, a blood splat);
 * from 2026-09-26 a dark fantasy's (translucent plates in a bronze
 * keyline); before that a manga page's.
 *
 * The whole picture is one pure function, Build(): it emits every triangle
 * (with a colour per vertex) and every text item, and SaudHUD.cpp only
 * rasterises that list. So the harness checks what is DRAWN -- every
 * vertex inside title-safe, the groups apart, the contrast, the capacity --
 * and Tools/look/hud_preview.py draws it without an engine
 * (Tools/harness/hud_dump.cpp prints it).
 */
namespace SaudHud
{
	constexpr float PageW = 1920.f;
	constexpr float PageH = 1080.f;
	/** The font size, in points at 96 dpi, whose line is LineHeight pixels
	    tall: the em a whole number of pixels. LinePer100 is the face's own
	    line height at a 100 px em (75 points). Text is rastered at this size
	    and drawn 1:1, never stretched up from a small one (2026-12-22). */
	inline float FontPoints(float LineHeight, float LinePer100)
	{
		const float Em = LineHeight * 100.f / (LinePer100 > 1.f ? LinePer100 : 1.f);
		const int Whole = static_cast<int>(Em + 0.5f);
		return 0.75f * static_cast<float>(Whole > 1 ? Whole : 1);
	}
	constexpr float Safe = 0.05f;               // title-safe margin, each side
	constexpr float Ink = 3.f;                  // a bar's ink keyline, page px (2 until 2026-09-28, 5 until 2026-09-26)
	/** Bars lean this share of their height: 0, square, since the System
	    (2026-10-03; 0.55 for the dark seinen's slashes, 0.45 before). */
	constexpr float Lean = 0.f;
	constexpr float TextStroke = 3.f;           // the plum edge round every letter, page px: 2 screen px at 720 lines

	/** The combo count at rest, as a share of ComboText; it punches up from
	    here. The HUD rasters it at this size and scales only the punch. */
	constexpr float ComboRest = 0.8f;
	constexpr float ComboText = 96.f;           // page px: the count is about 48 high at rest, read from three metres
	constexpr float BossNameText = 40.f;        // on the bar's own line, over its heading (52 on a line of its own)
	constexpr float TitleText = 30.f;           // a window's heading and every word beside one: his name, READY, MP, a count
	/** Nothing the player must read is smaller than this share of the
	    screen's height: about 30 px at 1080, legible at three metres. */
	constexpr float MinTextShare = 1.f / 36.f;

	constexpr int RageBlocks = 5;

	struct FPoint { float X = 0.f, Y = 0.f; };
	struct FRect { float X = 0.f, Y = 0.f, W = 0.f, H = 0.f; };

	/** A colour in LINEAR light, and its alpha. */
	struct FRgba { float R = 0.f, G = 0.f, B = 0.f, A = 1.f; };

	/** The HUD's palette, linear: SODIUM AFTERGLOW (2026-11-19, "remove all
	    current colors, use new colors"), a dark Gulf dusk -- aubergine plum
	    under everything, a hot cerise for the System, cream lettering, the
	    bars each their own colour. The slots keep the names they had (Ash,
	    Gold, Shadow, Ice, ...); what a name draws is in its line below.

	    Where the numbers come from: each is its slot's value in LOOK in
	    Tools/look/anime_look.py (its PALETTE lists every slot), which fails
	    if one differs from the number below by 1e-6. Ink, Bone, Blood and
	    Ember are the look's own INK, BONE, BLOOD and EMBER, so the HUD, the
	    impact frame and the speed lines are one blood and one ink; the rest
	    are its HUD_* values, the palette's hexes decoded to linear. The
	    hex at the end of a line is that line's own number encoded to sRGB: it
	    follows the number, not the palette, so a number retuned in the look
	    is retuned on its line here, hex and all.

	    With the numbers as they stand (2026-11-19) every bar is at least 3:1
	    against the trough it sits in (WCAG 2.1 1.4.11, checked in the harness
	    from these numbers): health 3.84, stamina 13.19, rage 6.94; the cream
	    trail 3.48 against the health; cream lettering 17.05 against its ink
	    stroke.

	    Shadow (HAWK FIST's pink) and the System's cerise are two pinks of
	    the approved palette, the same hue: the one talent that was not his is
	    told from the System's windows by lightness, not by hue (accepted
	    2026-11-19; SaudSystem.h, ETint).

	    Since 2026-10-03 ("update colors schema at game": the game reads its
	    colours from the data) these are the DEFAULTS, and what is drawn is
	    the live palette: the game fills it from Content/Data/
	    DT_LookColors.csv (Look_Ink ... Look_Health, written by anime_look.py
	    from its LOOK and checked against these) when the tables load
	    (USaudConfigSubsystem), and Colour::Ink and the rest name the live
	    values, so every line that draws with them draws the data's. */
	namespace Defaults
	{
		constexpr FRgba Ink{0.0026f, 0.0016f, 0.0033f, 1.f};     // #09050B: aubergine black (the look's)
		constexpr FRgba Bone{0.5923f, 0.5127f, 0.4169f, 1.f};    // #CABEAD, a parry's tone: warm cream (the look's)
		constexpr FRgba Blood{0.4564f, 0.0070f, 0.0273f, 1.f};   // #B4142E, the wound: in the trough of a health in danger (2.33:1 on it: no bar is drawn in it)
		constexpr FRgba Ember{0.7094f, 0.1860f, 0.0725f, 1.f};   // #DB774C, a burning punch's tone: salmon (the look's)
		constexpr FRgba Trough{0.0273f, 0.0110f, 0.0356f, 1.f};  // #2E1B35, every bar's trough: deep plum
		constexpr FRgba Ash{0.5089f, 0.9301f, 0.6939f, 1.f};     // #BDF7D9, stamina: pale mint
		constexpr FRgba Gold{1.0f, 0.2747f, 0.0103f, 1.f};       // #FF8F1A, rage: amber orange
		// the System (2026-10-03, its style, none of its names): see Build
		constexpr FRgba System{1.0f, 0.0273f, 0.2874f, 1.f};     // #FF2E92, the windows' edge and headings: hot cerise
		constexpr FRgba Panel{0.0110f, 0.0052f, 0.0144f, 1.f};   // #1B1020, the windows: deep plum
		constexpr FRgba Shadow{1.0f, 0.2307f, 0.5271f, 1.f};     // #FF84C0, his power: rose pink
		constexpr FRgba Danger{1.0f, 0.0704f, 0.0369f, 1.f};     // #FF4B36, low health, a boss's warning, a denied buy: vermilion
		constexpr FRgba Ice{0.9216f, 0.8228f, 0.7084f, 1.f};     // #F6EADB, the System's lettering: cream
		// the health bar's own red (2026-11-19: a 13th slot; the palette has it apart from Danger,
		// and Ice on Danger is 2.81:1, under the trail's 3:1)
		constexpr FRgba Health{0.7913f, 0.0467f, 0.0369f, 1.f};  // #E63D36, every health bar: red
		// the comic HUD's two (bComicStyle): his health bar and his portrait's edge
		constexpr FRgba Lime{0.2747f, 0.6724f, 0.0331f, 1.f};    // #8FD633
		constexpr FRgba Cyan{0.0284f, 0.5457f, 0.8070f, 1.f};    // #2FC3E8
	}

	struct FPalette
	{
		FRgba Ink = Defaults::Ink, Bone = Defaults::Bone, Blood = Defaults::Blood, Ember = Defaults::Ember;
		FRgba Trough = Defaults::Trough, Ash = Defaults::Ash, Gold = Defaults::Gold;
		FRgba System = Defaults::System, Panel = Defaults::Panel, Shadow = Defaults::Shadow;
		FRgba Danger = Defaults::Danger, Ice = Defaults::Ice, Health = Defaults::Health;
		FRgba Lime = Defaults::Lime, Cyan = Defaults::Cyan;
	};

	/** The one palette everything draws with. */
	inline FPalette& LivePalette()
	{
		static FPalette P;
		return P;
	}

	/** One colour of the palette: its name in the data (Look_<Name>) and where
	    it lives in FPalette. */
	struct FPaletteSlot { const char* Name; FRgba FPalette::* Member; };
	/** The table: every colour of the palette, once. PaletteSlotCount is its
	    length -- what the game's "Palette: n of N colours" line reports as N
	    (USaudConfigSubsystem::ApplyPalette) -- so a colour added here is
	    counted, with no second number to keep. */
	inline constexpr FPaletteSlot PaletteSlots[] = {
		{"Ink", &FPalette::Ink}, {"Bone", &FPalette::Bone}, {"Blood", &FPalette::Blood}, {"Ember", &FPalette::Ember},
		{"Trough", &FPalette::Trough}, {"Ash", &FPalette::Ash}, {"Gold", &FPalette::Gold},
		{"System", &FPalette::System}, {"Panel", &FPalette::Panel}, {"Shadow", &FPalette::Shadow},
		{"Danger", &FPalette::Danger}, {"Ice", &FPalette::Ice}, {"Health", &FPalette::Health},
		{"Lime", &FPalette::Lime}, {"Cyan", &FPalette::Cyan},
	};
	inline constexpr int PaletteSlotCount = static_cast<int>(sizeof(PaletteSlots) / sizeof(PaletteSlots[0]));

	/** The live palette's colours by their names in the data (Look_<Name>);
	    nullptr for a name it does not have. */
	inline FRgba* PaletteSlot(const char* Name)
	{
		for (const FPaletteSlot& S : PaletteSlots)
		{
			const char* A = S.Name;
			const char* B = Name;
			while (*A && *A == *B) { ++A; ++B; }
			if (*A == 0 && *B == 0) return &(LivePalette().*S.Member);
		}
		return nullptr;
	}

	/** An sRGB-encoded component (the data's R, G, B) to linear. */
	inline float SrgbToLinear(float C)
	{
		return C <= 0.04045f ? C / 12.92f : std::pow((C + 0.055f) / 1.055f, 2.4f);
	}

	/** Every colour by name, as before: the live palette's. */
	namespace Colour
	{
		inline const FRgba& Ink = LivePalette().Ink;
		inline const FRgba& Bone = LivePalette().Bone;
		inline const FRgba& Blood = LivePalette().Blood;
		inline const FRgba& Ember = LivePalette().Ember;
		inline const FRgba& Trough = LivePalette().Trough;
		inline const FRgba& Ash = LivePalette().Ash;
		inline const FRgba& Gold = LivePalette().Gold;
		inline const FRgba& System = LivePalette().System;
		inline const FRgba& Panel = LivePalette().Panel;
		inline const FRgba& Shadow = LivePalette().Shadow;
		inline const FRgba& Danger = LivePalette().Danger;
		inline const FRgba& Ice = LivePalette().Ice;
		inline const FRgba& Health = LivePalette().Health;
		inline const FRgba& Lime = LivePalette().Lime;
		inline const FRgba& Cyan = LivePalette().Cyan;
	}

	/** The page laid onto a screen: scale by height, centred across. */
	struct FPage
	{
		float Scale = 1.f;
		float ScreenW = PageW, ScreenH = PageH;

		static FPage For(float InW, float InH)
		{
			FPage P;
			P.ScreenW = InW;
			P.ScreenH = InH;
			P.Scale = InH / PageH;
			return P;
		}
		float Px(float PageUnits) const { return PageUnits * Scale; }
		/** The safe area in screen pixels, which is what the layout hangs
		    off: wider screens push the corners out, the height is fixed. */
		float Left() const { return ScreenW * Safe; }
		float Right() const { return ScreenW * (1.f - Safe); }
		float Top() const { return ScreenH * Safe; }
		float Bottom() const { return ScreenH * (1.f - Safe); }
	};

	// ------------------------------------------------------------ the layout
	// The System (2026-10-03, "make all game same solo leveling all
	// design", settled as its style and none of its names): every part of
	// the HUD is a window -- a deep plum panel cut at two corners, a
	// glowing cerise edge, a heading strip -- the way a game's own system
	// would talk to the man playing it. Page px, from the safe corner they
	// hang off.
	constexpr float PanelAlpha = 1.f;                   // solid: a heading is 5.3:1 on plum, and under 4.5 with 2 % of a white sky through it
	constexpr float CutPx = 16.f;                       // the panel's two cut corners
	constexpr float EdgePx = 2.f;                       // its glowing edge
	constexpr float GlowPx = 10.f;                      // ...and the glow fading out from it
	constexpr float GlowAlpha = 0.45f;
	constexpr float HeadH = 40.f;                       // the heading strip
	constexpr float BracketPx = 26.f, BracketW = 3.f;   // the corner marks outside the uncut corners
	constexpr float PadPx = 22.f;
	/** Every window stands this far in from the safe lines, so its glow and
	    corner marks end on them, not past them. */
	constexpr float WindowInset = EdgePx + GlowPx;

	// STATUS, top left. Down it, in the order he needs them: health, the one
	// thick bar; stamina, a thin line; then rage's five cells and, once he
	// carries HAWK FIST, a pip for each burning punch. About 7 page px of bare
	// plum between any two bars' frames.
	constexpr float PlayerW = 500.f, PlayerH = 137.f;   // its glow ends a page px above the fight's box, which starts at 216 of the 1080
	constexpr float DividerAt = 152.f;                  // a hairline parts STATUS, 115 wide, from his name
	constexpr float NameFrom = 168.f;
	constexpr float HealthDown = 50.f, HealthH = 28.f;
	constexpr float StaminaDown = 89.f, StaminaH = 8.f;
	constexpr float StaminaAlpha = 0.6f;                // Ash is the lightest colour here: at full strength this thin line outshone his health
	constexpr float CellsDown = 107.f, CellsH = 22.f;   // rage at the left, MP at the right: one line, one height
	constexpr float RageCellW = 26.f, RageGap = 12.f;   // 8 clear between two cells' frames: five cells at a glance
	constexpr float ManaFrom = 194.f;                   // "MP", in from the first cell: a place of its own
	constexpr float ManaWordW = 56.f;                   // ...and its gap, before the first pip
	constexpr float PipMaxW = 28.f, PipGap = 9.f;       // a pip a burning punch: they share the room to the bars' end, this wide at most
	constexpr float PipFourGap = 6.f;                   // that much more after the fourth: an eye takes in four, not eight
	constexpr int MaxPips = 8;                          // the top level's 116 MP, at 14 a punch
	constexpr float ReadyCut = 8.f;                     // the full rage's block: its two cut corners
	constexpr float ReadyDim = 0.75f;                   // ...and its weight while health is in danger, so health is still found first
	/** The repair kits he carries, at the right of STATUS's heading: a cross
	    this wide, its bars this thick, the count KitTextGap right of it. */
	constexpr float KitCross = 24.f, KitBar = 8.f, KitTextGap = 14.f;

	// COMBO, against the right safe line: two digits with room to spare at
	// their punch.
	constexpr float ComboW = 172.f, ComboH = 148.f;
	constexpr float ComboDown = 178.f;                  // its top, down from STATUS's: under the band the System speaks in
	constexpr float ComboThree = 0.73f;                 // three digits are drawn this much smaller, to stay inside

	// WARNING: a boss, along the bottom safe line. One line tall, his heading
	// in a tab at its left: his shoes come down to 953 of the 1080 lines one
	// on one (SaudCamera.h), and its glow starts at 954.
	constexpr float BossW = 1080.f, BossH = 48.f;
	constexpr float BossTabW = 188.f;                   // WARNING is 144 wide, PadPx each side
	constexpr float BossNameFrom = 206.f;               // his name, just right of the tab
	constexpr float BossBarFrom = 472.f, BossBarH = 32.f;   // clear of the longest name, SILVERBACK, 245 wide
	constexpr float BannerRevealSeconds = 0.40f;        // the window wipes open when he is first seen...
	constexpr float BannerCutInSeconds = 0.20f;         // ...and his name and its heading cut in here
	constexpr float EnemyBarW = 124.f, EnemyBarH = 10.f;   // over a street man
	constexpr float EnemyInk = 1.5f;                    // its frame, page px
	/** A strike or a dash refused for want of stamina: the thin line swells
	    and its trough turns danger's colour, held, then fading back. */
	constexpr float DeniedSeconds = 0.40f, DeniedHold = 0.15f;
	constexpr float DeniedSwell = 3.f;                  // page px above and below the line
	/** The ring round a man winding up a heavy strike: the browser's charge
	    telegraph (index.html, f.tele: radius 52, centre 60 up from the feet,
	    of a 148 px figure that is 180 cm; a 3 px line on 720, pulsing as
	    sin(anim * 30)), drawn brighter to read over a 3D picture. */
	constexpr float WarnRadiusCm = 52.f * 180.f / 148.f;   // on a man Saud's size
	constexpr float WarnCentreCm = 60.f * 180.f / 148.f;   // above his feet
	constexpr float WarnLinePx = 4.5f;                  // page px
	constexpr float WarnAlpha = 0.85f;                  // at the top of the pulse
	constexpr float WarnPulseHz = 30.f / 6.2831853f;
	constexpr int WarnSegments = 32;
	/** At or under this share of health the player's window is edged in
	    danger and pulses (the blood drips until the System). */
	constexpr float DangerBelow = 0.30f;
	constexpr float DangerPulseHz = 1.6f;
	/** ...and what is gone of his health takes this much of Blood, a dark
	    red: with a sliver left, stamina and rage outshone the bar just when
	    he needs it. Past 0.2 the sliver is under 3:1 on it. */
	constexpr float DangerTrough = 0.16f;
	/** The full rage's frame beats this fast. */
	constexpr float RagePulseHz = 1.4f;
	// shared with the menus (Combat/SaudMenu.h) until they take the System too
	constexpr float HeadAlpha = 0.18f;                  // their strip's tint of the edge's colour (this HUD's is solid plum, see Window)
	constexpr float TearPx = 7.f;
	constexpr float PitchPx = 14.f;
	constexpr float SlashLean = 1.0f;
	constexpr float SlashAlpha = 0.92f;

	struct FLayout
	{
		FRect Player;
		FPoint PlayerTitle, Name;
		FPoint Kits;                                    // the carried repair kits: the cross's centre
		FRect Health, Stamina;
		FRect Rage[RageBlocks];
		FRect Pips;                                     // the room for MP's pips, after its word
		FRect Combo;
		FPoint ComboTitle, Count;                       // the count's is its middle: it punches about it
		FRect Boss;
		FPoint BossTitle, BossName;
		FRect BossBar;
		float EnemyBarW = 0.f, EnemyBarH = 0.f;
	};

	inline FLayout Lay(const FPage& P)
	{
		FLayout L;
		const float X = P.Left() + P.Px(WindowInset), Y = P.Top() + P.Px(WindowInset);
		const float Pad = P.Px(PadPx), Inner = P.Px(PlayerW) - 2.f * Pad;
		const float InHead = 0.5f * P.Px(HeadH - TitleText);        // a heading's words, down from its strip's top
		L.Player = {X, Y, P.Px(PlayerW), P.Px(PlayerH)};
		L.PlayerTitle = {X + Pad, Y + InHead};
		L.Name = {X + P.Px(NameFrom), Y + InHead};
		L.Kits = {X + P.Px(PlayerW) - Pad - P.Px(KitTextGap + KitCross), Y + 0.5f * P.Px(HeadH)};
		L.Health = {X + Pad, Y + P.Px(HealthDown), Inner, P.Px(HealthH)};
		L.Stamina = {X + Pad, Y + P.Px(StaminaDown), Inner, P.Px(StaminaH)};
		for (int i = 0; i < RageBlocks; ++i)
		{
			L.Rage[i] = {X + Pad + P.Px((RageCellW + RageGap) * static_cast<float>(i)), Y + P.Px(CellsDown), P.Px(RageCellW), P.Px(CellsH)};
		}
		const float First = L.Rage[0].X + P.Px(ManaFrom + ManaWordW);
		L.Pips = {First, L.Rage[0].Y, L.Health.X + L.Health.W - First, P.Px(CellsH)};
		L.Combo = {P.Right() - P.Px(WindowInset + ComboW), Y + P.Px(ComboDown), P.Px(ComboW), P.Px(ComboH)};
		const float CX = L.Combo.X + 0.5f * L.Combo.W;
		L.ComboTitle = {CX, L.Combo.Y + InHead};
		L.Count = {CX, L.Combo.Y + 0.5f * P.Px(HeadH + ComboH)};
		L.Boss = {0.5f * P.ScreenW - 0.5f * P.Px(BossW), P.Bottom() - P.Px(WindowInset + BossH), P.Px(BossW), P.Px(BossH)};
		const float Line = L.Boss.Y + 0.5f * L.Boss.H;               // everything in it stands on one line
		L.BossTitle = {L.Boss.X + Pad, Line - 0.5f * P.Px(TitleText)};
		L.BossName = {L.Boss.X + P.Px(BossNameFrom), Line - 0.5f * P.Px(BossNameText)};
		L.BossBar = {L.Boss.X + P.Px(BossBarFrom), Line - 0.5f * P.Px(BossBarH), P.Px(BossW - BossBarFrom) - Pad, P.Px(BossBarH)};
		L.EnemyBarW = P.Px(EnemyBarW);
		L.EnemyBarH = P.Px(EnemyBarH);
		return L;
	}

	/** How many whole burning punches a share of his MP is: the ones he can
	    throw (SaudFire::Lit), so no pip promises a punch that would be cold. */
	inline int Punches(float Mana, float ManaPunch)
	{
		const int N = ManaPunch > 0.f ? static_cast<int>(Mana / ManaPunch + 1e-4f) : 0;   // the hair over is float's own
		return N < MaxPips ? N : MaxPips;
	}

	/** A pip's width, page px, when he can hold Most: they share the room
	    from the word to the bars' end, and are never wider than PipMaxW. */
	inline float PipWide(int Most)
	{
		const float Room = PlayerW - 2.f * PadPx - ManaFrom - ManaWordW;
		const int N = Most > 0 ? Most : 1;
		const float W = (Room - PipGap * static_cast<float>(N - 1) - PipFourGap * static_cast<float>((N - 1) / 4)) / static_cast<float>(N);
		return W < PipMaxW ? W : PipMaxW;
	}

	/** Where pip i of Most starts, page px right of the first. */
	inline float PipAt(int Most, int i)
	{
		return (PipWide(Most) + PipGap) * static_cast<float>(i) + PipFourGap * static_cast<float>(i / 4);
	}

	/** Pip i of the Most he can hold: on rage's line, as high as its cells. */
	inline FRect PipRect(const FPage& P, const FLayout& L, int Most, int i)
	{
		return {L.Pips.X + P.Px(PipAt(Most, i)), L.Pips.Y, P.Px(PipWide(Most)), L.Pips.H};
	}

	inline void LeanQuad(const FRect& R, float Fill, float LeanShare, FPoint Out[4])
	{
		const float F = FMath::Clamp(Fill, 0.f, 1.f);
		const float S = R.H * LeanShare;
		const float W = (R.W - S) * F;
		Out[0] = {R.X, R.Y + R.H};
		Out[1] = {R.X + S, R.Y};
		Out[2] = {R.X + S + W, R.Y};
		Out[3] = {R.X + W, R.Y + R.H};
	}

	/** A bar's filled part, at the bars' Lean. Fill 0 is a line, not
	    nothing, so a caller can always ask for it (Build draws none). */
	inline void BarQuad(const FRect& R, float Fill, FPoint Out[4])
	{
		LeanQuad(R, Fill, Lean, Out);
	}

	/** The cream trail (the Ice slot since 2026-10-03; bone before) behind a
	    bar that has just been cut: it holds where the bar was for a beat,
	    then drains down to it. A bar that rises (a heal) is followed at once. */
	struct FGhost
	{
		static constexpr float HoldSeconds = 0.45f;
		static constexpr float DrainPerSecond = 0.65f;   // of the whole bar

		float Value = 1.f;
		float Hold = 0.f;
		float Last = 1.f;

		void Tick(float Target, float Dt)
		{
			if (Target < Last)
			{
				Hold = HoldSeconds;              // a new cut restarts the beat
			}
			Last = Target;
			if (Target >= Value)
			{
				Value = Target;
				Hold = 0.f;
				return;
			}
			if (Hold > 0.f)
			{
				Hold = FMath::Max(0.f, Hold - Dt);
				return;
			}
			Value = FMath::Max(Target, Value - DrainPerSecond * Dt);
		}
	};

	/** How full each of the rage meter's cuts is. */
	inline float RageBlock(float RageFraction, int Index)
	{
		return FMath::Clamp(FMath::Clamp(RageFraction, 0.f, 1.f) * RageBlocks - static_cast<float>(Index), 0.f, 1.f);
	}

	/** The combo number's punch when it goes up: 1.35 at once, back to 1
	    with a 0.12 s time constant. */
	inline float ComboPunch(float SinceHit)
	{
		return 1.f + 0.35f * FMath::Exp(-FMath::Max(0.f, SinceHit) / 0.12f);
	}

	/** A street man's bar is over his head only for a while after he is
	    hit; a boss has the banner instead. */
	constexpr float EnemyBarSeconds = 2.5f;

	// ---------------------------------------------------------------- hashes
	/** floor() and the speed lines' own hash, frac(sin(i * 12.9898 + seed *
	    78.233) * 43758.5453): the torn edges and the splat are the same kind
	    of random as the lines. Only the HUD's own shapes use them, and the
	    preview draws what the C++ emits, so no second copy has to agree. */
	inline float FloorF(float V)
	{
		const float T = static_cast<float>(static_cast<int>(V));
		return T > V ? T - 1.f : T;
	}
	inline float HudHash(float I, float Seed)
	{
		const float S = FMath::Sin(I * 12.9898f + Seed * 78.233f) * 43758.5453f;
		return S - FloorF(S);
	}

	// ----------------------------------------------------------- the list
	enum class EHudGroup : unsigned char { Player, Combo, Boss, Street };
	/** What a triangle is part of: the harness finds each rule's shapes by
	    it (the backing for coverage, the rim, the drips, the fill). */
	enum class EHudPart : unsigned char
	{
		Panel, Glow, Edge, Head, Bracket, Keyline, Trough, Trail, Fill, Kit,
		Cell,           // STATUS's own cell: the hairline that closes it, and its fill in danger
		Warn,           // the ring round a man winding up a heavy strike
		Art             // the comic HUD's drawing: the portrait, the badge, the dots
	};
	/** Which string a text item is: SaudHUD.cpp has the strings (the name,
	    the count, the boss's DisplayName, a window's heading by ETitle, READY
	    and MP, the browser game's own words); none is invented here. */
	enum class EHudText : unsigned char { Name, Count, BossName, Title, Kits, Ready, Mana };
	/** A window's heading, by Value of an EHudText::Title. */
	enum class ETitle : unsigned char { Status, Combo, Warning };

	struct FHudVert { FPoint P; FRgba C; };
	struct FHudTri { FHudVert V[3]; EHudGroup Group = EHudGroup::Player; EHudPart Part = EHudPart::Panel; };
	struct FHudText
	{
		EHudText Slot = EHudText::Name;
		int Value = 0;               // the count, for EHudText::Count
		FPoint At;                   // top left, or top centre when bCentre
		float Height = 0.f;          // screen px
		FRgba Colour;
		float Stroke = 0.f;          // the plum edge round it, screen px
		bool bCentre = false;
		EHudGroup Group = EHudGroup::Player;
		int TrisBefore = 0;          // drawn after this many triangles: order is kept
	};

	constexpr int MaxTris = 1024;
	constexpr int MaxTexts = 10;
	constexpr int MaxStreetBars = 12;
	constexpr int MaxWarnRings = 4;     // at most two enemies strike at once

	/** Fixed capacity, no allocation. A shape that does not fit is dropped
	    and bOverflow says so; the harness holds the worst case well under. */
	struct FDrawList
	{
		FHudTri Tris[MaxTris];
		int NumTris = 0;
		FHudText Texts[MaxTexts];
		int NumTexts = 0;
		bool bOverflow = false;

		void Reset() { NumTris = 0; NumTexts = 0; bOverflow = false; }

		void Tri(const FPoint& A, const FRgba& CA, const FPoint& B, const FRgba& CB, const FPoint& C,
		         const FRgba& CC, EHudGroup G, EHudPart Pt)
		{
			if (NumTris >= MaxTris)
			{
				bOverflow = true;
				return;
			}
			FHudTri& T = Tris[NumTris++];
			T.V[0] = {A, CA};
			T.V[1] = {B, CB};
			T.V[2] = {C, CC};
			T.Group = G;
			T.Part = Pt;
		}
		/** A quad as two triangles, corners in order round it. */
		void Quad(const FPoint Q[4], const FRgba C[4], EHudGroup G, EHudPart Pt)
		{
			Tri(Q[0], C[0], Q[1], C[1], Q[2], C[2], G, Pt);
			Tri(Q[0], C[0], Q[2], C[2], Q[3], C[3], G, Pt);
		}
		void Quad(const FPoint Q[4], const FRgba& C, EHudGroup G, EHudPart Pt)
		{
			const FRgba Cs[4] = {C, C, C, C};
			Quad(Q, Cs, G, Pt);
		}
		/** A polygon star-shaped about Centre, as a fan from it. */
		void Fan(const FPoint& Centre, const FPoint* Ring, int N, const FRgba& C, EHudGroup G, EHudPart Pt)
		{
			for (int i = 0; i < N; ++i)
			{
				Tri(Centre, C, Ring[i], C, Ring[(i + 1) % N], C, G, Pt);
			}
		}
		void Text(EHudText Slot, int Value, const FPoint& At, float Height, const FRgba& C, float Stroke,
		          bool bCentre, EHudGroup G)
		{
			if (NumTexts >= MaxTexts)
			{
				bOverflow = true;
				return;
			}
			FHudText& T = Texts[NumTexts++];
			T.Slot = Slot;
			T.Value = Value;
			T.At = At;
			T.Height = Height;
			T.Colour = C;
			T.Stroke = Stroke;
			T.bCentre = bCentre;
			T.Group = G;
			T.TrisBefore = NumTris;
		}
	};

	/** Everything the HUD shows, as plain data: SaudHUD.cpp gathers it from
	    the game each frame, the harness and hud_dump make it up. */
	struct FStreetBar { float X = 0.f, Y = 0.f, Fill = 1.f, Ghost = 1.f; };   // X, Y: screen px over his head
	struct FWarnRing { float X = 0.f, Y = 0.f, R = 0.f; };                    // screen px: a man winding up a heavy strike
	struct FHudState
	{
		bool bPlayer = true;
		float Health = 1.f, Ghost = 1.f, Stamina = 1.f, Rage = 0.f;
		bool bRageReady = false;
		int Kits = 0;                      // repair kits carried; none draws nothing
		bool bHawk = false;                // he carries HAWK FIST: only then does MP mean anything
		float Mana = 1.f;                  // MP, a share of the most he can hold
		float ManaPunch = 0.35f;           // what one burning punch costs, the same share (SaudFire::ManaCost / his max MP)
		int Combo = 0;
		float SinceCombo = 1000.f;         // seconds since the count last went up
		bool bBoss = false;
		float BossHealth = 1.f, BossGhost = 1.f;
		bool bBossEnraged = false;
		float BossSince = 1000.f;          // seconds since he was first seen: the banner's reveal
		FStreetBar Street[MaxStreetBars];
		int NumStreet = 0;
		FWarnRing Warn[MaxWarnRings];
		int NumWarn = 0;
		float SinceDenied = 1000.f;        // seconds since a strike or a dash was refused for want of stamina
		float Clock = 0.f;                 // real seconds: the pulses
		bool bComic = SaudAnime::bComicStyle;   // which HUD: the comic's panels, or the System's windows
	};

	inline FRgba WithAlpha(FRgba C, float A)
	{
		C.A = A;
		return C;
	}
	inline FRgba LerpColour(const FRgba& A, const FRgba& B, float T)
	{
		return {FMath::Lerp(A.R, B.R, T), FMath::Lerp(A.G, B.G, T), FMath::Lerp(A.B, B.B, T), FMath::Lerp(A.A, B.A, T)};
	}
	/** The System's colour for a LINE of lettering (a status, a reward, a
	    section), as opposed to a heading: the cerise lifted LineLift of the
	    way to cream. The cerise itself is 5.83:1 on ink (5.3 on its plum edge) -- enough
	    for a heading (4.5:1), not for a line (7:1); lifted it is 8.08:1. Its
	    shapes (an edge, a bar's fill) stay the cerise itself. */
	constexpr float LineLift = 0.20f;
	inline FRgba LineColour()
	{
		return LerpColour(LivePalette().System, LivePalette().Ice, LineLift);
	}
	inline FRect Grow(const FRect& R, float B)
	{
		return {R.X - B, R.Y - B, R.W + 2.f * B, R.H + 2.f * B};
	}

	/** A polygon grown outward by D along its corners' bisectors (a mitred
	    offset; the mitre held to five times D, where the splat's sharpest
	    tip needs 4.5), for a ring given in screen winding order round a
	    centre. */
	inline void GrowRing(const FPoint* In, int N, float D, FPoint* Out)
	{
		for (int i = 0; i < N; ++i)
		{
			const FPoint& A = In[(i + N - 1) % N];
			const FPoint& B = In[i];
			const FPoint& C = In[(i + 1) % N];
			// outward normals of the edges A->B and B->C: with Y down and
			// the ring turning clockwise on the screen, (dy, -dx)
			float Ax = B.Y - A.Y, Ay = -(B.X - A.X);
			float Cx = C.Y - B.Y, Cy = -(C.X - B.X);
			const float La = FMath::Max(FMath::Sqrt(Ax * Ax + Ay * Ay), 1e-6f);
			const float Lc = FMath::Max(FMath::Sqrt(Cx * Cx + Cy * Cy), 1e-6f);
			Ax /= La; Ay /= La; Cx /= Lc; Cy /= Lc;
			float Mx = Ax + Cx, My = Ay + Cy;
			const float Lm = FMath::Max(FMath::Sqrt(Mx * Mx + My * My), 1e-6f);
			Mx /= Lm; My /= Lm;
			const float Cos = FMath::Max(Mx * Ax + My * Ay, 0.2f);   // the mitre: D / cos(half the turn)
			Out[i] = {B.X + Mx * D / Cos, B.Y + My * D / Cos};
		}
	}

	/** A window's outline: the rectangle with its top-left and bottom-right
	    corners cut by Cut, six points turning clockwise on the screen. Clip,
	    when under R.W, is where a window wiping open has got to. */
	inline int WindowRing(const FRect& R, float Cut, FPoint Out[6])
	{
		const float C = FMath::Min(Cut, 0.5f * FMath::Min(R.W, R.H));
		Out[0] = {R.X + C, R.Y};
		Out[1] = {R.X + R.W, R.Y};
		Out[2] = {R.X + R.W, R.Y + R.H - C};
		Out[3] = {R.X + R.W - C, R.Y + R.H};
		Out[4] = {R.X, R.Y + R.H};
		Out[5] = {R.X, R.Y + C};
		return 6;
	}

	/** The band between two rings of N points (Outer round Inner), each
	    side its own colour: an edge, or a glow fading out. */
	inline void Band(FDrawList& Out, const FPoint* Inner, const FPoint* Outer, int N, const FRgba& In, const FRgba& Ou,
	                 EHudGroup G, EHudPart Pt)
	{
		for (int i = 0; i < N; ++i)
		{
			const int j = (i + 1) % N;
			const FPoint Q[4] = {Outer[i], Outer[j], Inner[j], Inner[i]};
			const FRgba C[4] = {Ou, Ou, In, In};
			Out.Quad(Q, C, G, Pt);
		}
	}

	/** A System window: the glow fading out from its edge, the plum panel,
	    its heading's strip, the edge, and the two corner marks outside its
	    uncut corners. Edge is the System's cerise, or danger. Glow scales the
	    glow (a pulse). The strip runs along the top; in a window one line
	    tall it is a tab TabW wide at the left instead.
	    The panel is solid and the strip untinted (2026-12-23): a heading is
	    lettered in the edge's own colour, 5.3:1 on the bare plum and under
	    4.5 on anything lighter. See-through and tinted, as it was, it left
	    the letters 1.1:1 over a day's sky. */
	inline void Window(FDrawList& Out, const FPage& P, const FRect& R, const FRgba& Edge, float Glow, EHudGroup G, float TabW = 0.f)
	{
		if (R.W <= 2.f * P.Px(CutPx) + 2.f || R.H <= P.Px(HeadH) + 2.f)
		{
			return;
		}
		FPoint Ring[6], EdgeOut[6], GlowOut[6];
		WindowRing(R, P.Px(CutPx), Ring);
		const float E = FMath::Max(1.f, P.Px(EdgePx));
		GrowRing(Ring, 6, E, EdgeOut);
		GrowRing(Ring, 6, E + P.Px(GlowPx), GlowOut);
		Band(Out, EdgeOut, GlowOut, 6, WithAlpha(Edge, GlowAlpha * Glow), WithAlpha(Edge, 0.f), G, EHudPart::Glow);
		const FPoint Centre = {R.X + 0.5f * R.W, R.Y + 0.5f * R.H};
		Out.Fan(Centre, Ring, 6, WithAlpha(Colour::Panel, PanelAlpha), G, EHudPart::Panel);
		// a hairline parts the heading from the rest: under a strip, right of
		// a tab (once a window still wiping open is past it)
		const bool bTab = TabW > 0.f;
		const float Line = FMath::Max(1.f, P.Px(1.5f));
		const FRect H = bTab ? FRect{R.X + P.Px(TabW), R.Y, Line, R.H} : FRect{R.X, R.Y + P.Px(HeadH), R.W, Line};
		if (!bTab || R.W > P.Px(TabW + CutPx) + Line)
		{
			FPoint Q[4];
			LeanQuad(H, 1.f, 0.f, Q);
			Out.Quad(Q, WithAlpha(Edge, 0.7f), G, EHudPart::Head);
		}
		Band(Out, Ring, EdgeOut, 6, Edge, Edge, G, EHudPart::Edge);
		// the corner marks: an L outside the top-right and bottom-left corners
		const float B = P.Px(BracketPx), W = FMath::Max(1.f, P.Px(BracketW)), O = E + P.Px(3.f);
		const FRgba Ice = WithAlpha(Colour::Ice, 0.9f);
		const float Rx = R.X + R.W + O, Ty = R.Y - O, Lx = R.X - O, By = R.Y + R.H + O;
		const FPoint TR1[4] = {{Rx - B, Ty - W}, {Rx + W, Ty - W}, {Rx + W, Ty}, {Rx - B, Ty}};
		const FPoint TR2[4] = {{Rx, Ty}, {Rx + W, Ty}, {Rx + W, Ty + B}, {Rx, Ty + B}};
		const FPoint BL1[4] = {{Lx - W, By}, {Lx + B, By}, {Lx + B, By + W}, {Lx - W, By + W}};
		const FPoint BL2[4] = {{Lx - W, By - B}, {Lx, By - B}, {Lx, By}, {Lx - W, By}};
		Out.Quad(TR1, Ice, G, EHudPart::Bracket);
		Out.Quad(TR2, Ice, G, EHudPart::Bracket);
		Out.Quad(BL1, Ice, G, EHudPart::Bracket);
		Out.Quad(BL2, Ice, G, EHudPart::Bracket);
	}

	/** A System bar: a frame KeyPx round it, the dark trough (Empty), the
	    cream trail where the bar was (Ghost), then the fill.
	    ClipW, when under R.W, cuts the whole bar off there -- clipped,
	    never squeezed, so it never shows more health than there is. */
	inline void SysBar(FDrawList& Out, const FRect& R, float Fill, float Ghost, const FRgba& C, const FRgba& Frame,
	                   float KeyPx, float ClipW, EHudGroup G, const FRgba& Empty = Colour::Trough)
	{
		const float W = FMath::Min(R.W, ClipW);
		if (W <= 1.f)
		{
			return;
		}
		const float Span = R.W / W;
		const FRect V = {R.X, R.Y, W, R.H};
		FPoint Q[4];
		LeanQuad(Grow(V, KeyPx), 1.f, 0.f, Q);
		Out.Quad(Q, Frame, G, EHudPart::Keyline);
		BarQuad(V, 1.f, Q);
		Out.Quad(Q, Empty, G, EHudPart::Trough);
		const float F = FMath::Clamp(Fill, 0.f, 1.f) * Span;
		const float Gh = FMath::Clamp(Ghost, 0.f, 1.f) * Span;
		const float MinShare = 0.5f / FMath::Max(W, 1.f);   // under half a pixel is not drawn
		if (Gh > F + MinShare)
		{
			BarQuad(V, FMath::Min(Gh, 1.f), Q);
			Out.Quad(Q, WithAlpha(Colour::Ice, 0.9f), G, EHudPart::Trail);
		}
		if (F > MinShare)
		{
			BarQuad(V, FMath::Min(F, 1.f), Q);
			Out.Quad(Q, C, G, EHudPart::Fill);
		}
	}

	/** How bright a pulse is at Clock, 0..1, at Hz. */
	inline float Pulse(float Clock, float Hz)
	{
		return 0.5f + 0.5f * FMath::Sin(Clock * Hz * 6.2831853f);
	}

	/** The repair kits he carries: a cream cross and their count. */
	inline void DrawKits(FDrawList& Out, const FPage& P, const FPoint& K, int Kits)
	{
		const EHudGroup G = EHudGroup::Player;
		const float H = 0.5f * P.Px(KitCross), B = 0.5f * P.Px(KitBar);
		const FPoint Tall[4] = {{K.X - B, K.Y - H}, {K.X + B, K.Y - H}, {K.X + B, K.Y + H}, {K.X - B, K.Y + H}};
		const FPoint West[4] = {{K.X - H, K.Y - B}, {K.X - B, K.Y - B}, {K.X - B, K.Y + B}, {K.X - H, K.Y + B}};
		const FPoint East[4] = {{K.X + B, K.Y - B}, {K.X + H, K.Y - B}, {K.X + H, K.Y + B}, {K.X + B, K.Y + B}};
		Out.Quad(Tall, Colour::Ice, G, EHudPart::Kit);
		Out.Quad(West, Colour::Ice, G, EHudPart::Kit);
		Out.Quad(East, Colour::Ice, G, EHudPart::Kit);
		Out.Text(EHudText::Kits, Kits, {K.X + H + P.Px(KitTextGap) - B, K.Y - 0.5f * P.Px(TitleText)}, P.Px(TitleText),
		         Colour::Ice, P.Px(TextStroke), false, G);
	}

	/** His rage: five cells in its own colour (Gold, amber). Full, the
	    finisher is there to be thrown, and in the cells' place stands one
	    solid block that says READY in dark letters: a still picture tells it
	    from nearly full. It beats toward the plum, never toward a pale one.
	    While his health is in danger the block is dimmed, so health is still
	    found first. */
	inline void DrawRage(FDrawList& Out, const FPage& P, const FLayout& L, const FHudState& S, float Key, bool bDanger)
	{
		const EHudGroup G = EHudGroup::Player;
		if (!S.bRageReady)
		{
			for (int i = 0; i < RageBlocks; ++i)
			{
				SysBar(Out, L.Rage[i], RageBlock(S.Rage, i), 0.f, Colour::Gold, WithAlpha(Colour::Gold, 0.9f), Key, L.Rage[i].W, G);
			}
			return;
		}
		const FRect& Last = L.Rage[RageBlocks - 1];
		// a page px over the cells above and below: room for the word, and still
		// under a third of his health
		const FRect Block = {L.Rage[0].X, Last.Y - 0.5f * Key, Last.X + Last.W - L.Rage[0].X, Last.H + Key};
		const FRgba C = LerpColour(Colour::Gold, Colour::Panel, 0.2f * Pulse(S.Clock, RagePulseHz));
		const FPoint Mid = {Block.X + 0.5f * Block.W, Block.Y + 0.5f * Block.H};
		FPoint Ring[6];
		WindowRing(Block, P.Px(ReadyCut), Ring);
		Out.Fan(Mid, Ring, 6, WithAlpha(C, bDanger ? ReadyDim : 1.f), G, EHudPart::Fill);
		Out.Text(EHudText::Ready, 0, {Mid.X, Mid.Y - 0.5f * P.Px(TitleText)}, P.Px(TitleText), Colour::Ink, 0.f, true, G);
	}

	/** His MP, as burning punches: a pip for each he can hold, bright when
	    he has the MP for it, the one filling up dim until it is whole. */
	inline void DrawMana(FDrawList& Out, const FPage& P, const FLayout& L, const FHudState& S, float Key)
	{
		const EHudGroup G = EHudGroup::Player;
		const int Most = Punches(1.f, S.ManaPunch), Has = Punches(S.Mana, S.ManaPunch);
		Out.Text(EHudText::Mana, 0, {L.Pips.X - P.Px(ManaWordW), L.Pips.Y + 0.5f * (L.Pips.H - P.Px(TitleText))}, P.Px(TitleText),
		         Colour::Ice, P.Px(TextStroke), false, G);
		for (int i = 0; i < Most; ++i)
		{
			const float Fill = S.Mana / S.ManaPunch - static_cast<float>(i);
			const float A = i < Has ? 1.f : 0.4f;
			const FRect R = PipRect(P, L, Most, i);
			SysBar(Out, R, Fill, 0.f, WithAlpha(Colour::Shadow, A), WithAlpha(Colour::Shadow, 0.9f * A), Key, R.W, G);
		}
	}

	/** STATUS: his health first and biggest, then stamina, rage and MP. */
	inline void DrawStatus(FDrawList& Out, const FPage& P, const FLayout& L, const FHudState& S, float Key)
	{
		const EHudGroup G = EHudGroup::Player;
		const float T = P.Px(TitleText), Stroke = P.Px(TextStroke);
		// at DangerBelow or under, the window is edged in danger and pulses,
		// its heading's cell is solid danger, and his health's trough reddens
		const bool bDanger = S.Health <= DangerBelow;
		const float Glow = bDanger ? 0.55f + 0.45f * Pulse(S.Clock, DangerPulseHz) : 1.f;
		const FRgba Edge = bDanger ? Colour::Danger : Colour::System;
		const FRgba Gone = bDanger ? LerpColour(Colour::Trough, Colour::Blood, DangerTrough) : Colour::Trough;
		Window(Out, P, L.Player, Edge, Glow, G);
		// STATUS in a cell of its own, a hairline from his name. In danger the
		// cell is solid and the word dark: the loudest sign of it, and not the
		// whole width, or it would read as a second health bar.
		const FRect& R = L.Player;
		const float Cell = P.Px(DividerAt), Head = P.Px(HeadH), C = P.Px(CutPx), Hair = FMath::Max(1.f, P.Px(1.5f));
		if (bDanger)
		{
			const FPoint Q[5] = {{R.X + C, R.Y}, {R.X + Cell, R.Y}, {R.X + Cell, R.Y + Head}, {R.X, R.Y + Head}, {R.X, R.Y + C}};
			Out.Fan({R.X + 0.5f * Cell, R.Y + 0.5f * Head}, Q, 5, Colour::Danger, G, EHudPart::Cell);
		}
		FPoint Rule[4];
		LeanQuad({R.X + Cell, R.Y, Hair, Head}, 1.f, 0.f, Rule);
		Out.Quad(Rule, WithAlpha(Edge, 0.7f), G, EHudPart::Cell);
		Out.Text(EHudText::Title, static_cast<int>(ETitle::Status), L.PlayerTitle, T, bDanger ? Colour::Ink : Edge,
		         bDanger ? 0.f : Stroke, false, G);
		Out.Text(EHudText::Name, 0, L.Name, T, Colour::Ice, Stroke, false, G);
		if (S.Kits > 0)
		{
			DrawKits(Out, P, L.Kits, S.Kits);
		}
		SysBar(Out, L.Health, S.Health, S.Ghost, Colour::Health, WithAlpha(Colour::Ice, 0.9f), Key, L.Health.W, G, Gone);
		// A press refused for want of stamina: the line swells, its trough and
		// edge turn danger's colour, then it settles.
		const float Denied = 1.f - FMath::Clamp((S.SinceDenied - DeniedHold) / (DeniedSeconds - DeniedHold), 0.f, 1.f);
		const float Swell = P.Px(DeniedSwell) * Denied;
		const FRect Line = {L.Stamina.X, L.Stamina.Y - Swell, L.Stamina.W, L.Stamina.H + 2.f * Swell};
		const FRgba Ash = WithAlpha(Colour::Ash, StaminaAlpha);
		SysBar(Out, Line, S.Stamina, 0.f, Ash, LerpColour(Ash, Colour::Danger, Denied), Key, Line.W, G,
		       LerpColour(Colour::Trough, Colour::Danger, Denied));
		DrawRage(Out, P, L, S, Key, bDanger);
		if (S.bHawk)
		{
			DrawMana(Out, P, L, S, Key);
		}
	}

	/** COMBO: the count alone, growing about its middle as it punches. */
	inline void DrawCombo(FDrawList& Out, const FPage& P, const FLayout& L, const FHudState& S)
	{
		const EHudGroup G = EHudGroup::Combo;
		const float Punch = ComboPunch(S.SinceCombo), Stroke = P.Px(TextStroke);
		const int Count = S.Combo < 999 ? S.Combo : 999;
		const float H = P.Px(ComboText) * ComboRest * Punch * (Count > 99 ? ComboThree : 1.f);
		Window(Out, P, L.Combo, Colour::System, 0.8f + 0.2f * Punch, G);
		Out.Text(EHudText::Title, static_cast<int>(ETitle::Combo), L.ComboTitle, P.Px(TitleText), Colour::System, Stroke, true, G);
		Out.Text(EHudText::Count, Count, {L.Count.X, L.Count.Y - 0.5f * H}, H, Colour::Ice, Stroke, true, G);
	}

	/** A boss's WARNING: his heading's tab, his name, his health, on one line. */
	inline void DrawWarning(FDrawList& Out, const FPage& P, const FLayout& L, const FHudState& S, float Key)
	{
		const EHudGroup G = EHudGroup::Boss;
		// the window wipes open (ease-out cubic) when he is first seen
		const float T = FMath::Clamp(S.BossSince / BannerRevealSeconds, 0.f, 1.f);
		const float Shown = L.Boss.W * (1.f - (1.f - T) * (1.f - T) * (1.f - T));
		const float Glow = S.bBossEnraged ? 0.55f + 0.45f * Pulse(S.Clock, DangerPulseHz) : 1.f, Stroke = P.Px(TextStroke);
		Window(Out, P, {L.Boss.X, L.Boss.Y, Shown, L.Boss.H}, Colour::Danger, Glow, G, BossTabW);
		if (S.BossSince >= BannerCutInSeconds)
		{
			Out.Text(EHudText::Title, static_cast<int>(ETitle::Warning), L.BossTitle, P.Px(TitleText), Colour::Danger, Stroke, false, G);
			Out.Text(EHudText::BossName, 0, L.BossName, P.Px(BossNameText), Colour::Ice, Stroke, false, G);
		}
		SysBar(Out, L.BossBar, S.BossHealth, S.BossGhost, Colour::Health, WithAlpha(Colour::Ice, 0.9f), Key,
		       Shown - (L.BossBar.X - L.Boss.X) - P.Px(PadPx), G);
	}

	/** The ring round a man winding up a heavy strike: danger's colour,
	    pulsing. It follows the man, so it may stand anywhere on the screen. */
	inline void DrawWarnRing(FDrawList& Out, const FPage& P, const FWarnRing& W, float Clock)
	{
		const float T = P.Px(WarnLinePx);
		if (W.R <= T)
		{
			return;
		}
		const FRgba C = WithAlpha(Colour::Danger, WarnAlpha * (0.6f + 0.4f * Pulse(Clock, WarnPulseHz)));
		const float Step = 6.2831853f / static_cast<float>(WarnSegments);
		for (int i = 0; i < WarnSegments; ++i)
		{
			const float C0 = FMath::Cos(Step * static_cast<float>(i)), S0 = FMath::Sin(Step * static_cast<float>(i));
			const float C1 = FMath::Cos(Step * static_cast<float>(i + 1)), S1 = FMath::Sin(Step * static_cast<float>(i + 1));
			const FPoint Q[4] = {{W.X + W.R * C0, W.Y + W.R * S0}, {W.X + W.R * C1, W.Y + W.R * S1},
			                     {W.X + (W.R - T) * C1, W.Y + (W.R - T) * S1}, {W.X + (W.R - T) * C0, W.Y + (W.R - T) * S0}};
			Out.Quad(Q, C, EHudGroup::Street, EHudPart::Warn);
		}
	}

	// ------------------------------------------------------------ the comic HUD
	// bComicStyle (asked 2027-01-01 with pictures of a cel-shaded comic
	// fighter, "same this"): the HUD drawn the way such a comic draws one --
	// black jagged plates, a cream strip printed with dots, a long slanted
	// health bar cut in segments and a small leaning portrait -- in our own
	// shapes, with our own Saud in the frame and a hawk (HAWK FIST) on the
	// badge: nobody's character or art. All of his stands inside the box the
	// System's STATUS window had (PlayerW and PlayerH with their insets), so
	// nothing the System shows has to move.

	/** Saud, for his portrait, as the game builds him: skin, hair and top
	    (hero/roster.py's UNREAL_SHOWS over assets/saud.js; anime_look.py holds
	    these to both), and the flag on his chest. Linear. */
	namespace Bust
	{
		constexpr FRgba Skin{0.5089f, 0.2874f, 0.1878f, 1.f};       // #bd9278
		constexpr FRgba Shade{0.3231f, 0.1590f, 0.0976f, 1.f};      // #9a6f58
		constexpr FRgba Hair{0.0130f, 0.0075f, 0.0048f, 1.f};       // #1e150f
		constexpr FRgba Top{0.8714f, 0.8070f, 0.7305f, 1.f};        // #f0e8de
		constexpr FRgba Lip{0.2542f, 0.0908f, 0.0612f, 1.f};        // #8a5546
		constexpr FRgba Green{0.0000f, 0.1946f, 0.0467f, 1.f};      // the flag's
		constexpr FRgba Red{0.6172f, 0.0056f, 0.0194f, 1.f};
	}

	/** A leaning bar: its top left, top right and bottom left, page px from an
	    origin. At(U, V) is U of the way along it and V of the way down. */
	struct FSlant
	{
		FPoint TL, TR, BL;
		constexpr FPoint At(float U, float V) const
		{
			return {TL.X + (TR.X - TL.X) * U + (BL.X - TL.X) * V, TL.Y + (TR.Y - TL.Y) * U + (BL.Y - TL.Y) * V};
		}
		/** The part of it from U0 to U1 and V0 to V1, turning clockwise. */
		void Cut(float U0, float U1, float V0, float V1, FPoint Out[4]) const
		{
			Out[0] = At(U0, V0);
			Out[1] = At(U1, V0);
			Out[2] = At(U1, V1);
			Out[3] = At(U0, V1);
		}
		FRect Box() const
		{
			const FPoint BR = At(1.f, 1.f);
			const float X0 = FMath::Min(TL.X, BL.X), X1 = FMath::Max(TR.X, BR.X);
			const float Y0 = FMath::Min(TL.Y, TR.Y), Y1 = FMath::Max(BL.Y, BR.Y);
			return {X0, Y0, X1 - X0, Y1 - Y0};
		}
	};

	/** The comic's places, page px: Saud's from the safe corner, the boss's
	    from the top left of the box his WARNING window had. */
	namespace Comic
	{
		constexpr FSlant Health{{152.f, 60.f}, {506.f, 50.f}, {141.f, 92.f}};
		constexpr FSlant Stamina{{164.f, 103.f}, {420.f, 96.f}, {161.f, 112.f}};
		constexpr FSlant Ready{{156.f, 119.f}, {292.f, 119.f}, {149.f, 144.f}};
		constexpr FSlant BossBar{{478.f, 8.f}, {1052.f, 8.f}, {470.f, 40.f}};
		constexpr int Segments = 8;                 // cuts along each health bar
		constexpr float RageX = 150.f, RageStep = 28.f, RageW = 22.f, RageSkew = 6.f;
		constexpr float RowY = 120.f, RowH = 23.f;  // rage and MP, on one line
		constexpr float ManaX = 300.f, PipX = 352.f, PipRoom = 154.f, PipW = 24.f, PipGap = 5.f, PipSkew = 5.f;
		constexpr float NameX = 170.f, NameY = 16.f;
		constexpr float KitsX = 378.f, KitsY = 29.f;
		constexpr float SpikeReach[9] = {1.f, 0.84f, 0.97f, 0.8f, 1.f, 0.86f, 0.94f, 0.82f, 0.96f};
	}

	inline FSlant ComicRage(int i)
	{
		const float X = Comic::RageX + Comic::RageStep * static_cast<float>(i);
		return {{X + Comic::RageSkew, Comic::RowY}, {X + Comic::RageW + Comic::RageSkew, Comic::RowY},
		        {X, Comic::RowY + Comic::RowH}};
	}

	/** A pip's width, page px, when he can hold Most. */
	inline float ComicPipWide(int Most)
	{
		const int N = Most > 0 ? Most : 1;
		const float W = (Comic::PipRoom - Comic::PipGap * static_cast<float>(N - 1)
		                 - PipFourGap * static_cast<float>((N - 1) / 4)) / static_cast<float>(N);
		return W < Comic::PipW ? W : Comic::PipW;
	}

	inline FSlant ComicPip(int Most, int i)
	{
		const float W = ComicPipWide(Most);
		const float X = Comic::PipX + (W + Comic::PipGap) * static_cast<float>(i) + PipFourGap * static_cast<float>(i / 4);
		return {{X + Comic::PipSkew, Comic::RowY}, {X + W + Comic::PipSkew, Comic::RowY}, {X, Comic::RowY + Comic::RowH}};
	}

	inline FPoint OnPage(const FPage& P, const FPoint& O, const FPoint& At)
	{
		return {O.X + P.Px(At.X), O.Y + P.Px(At.Y)};
	}

	/** Where the comic's things are: the count, the boss's line and the street
	    bars stand where the System's did (Lay). */
	inline FLayout LayComic(const FPage& P)
	{
		FLayout L = Lay(P);
		const FPoint O = {P.Left(), P.Top()}, B = {L.Boss.X, L.Boss.Y};
		auto Box = [&P](const FSlant& S, const FPoint& From)
		{
			const FRect R = S.Box();
			const FPoint At = OnPage(P, From, {R.X, R.Y});
			return FRect{At.X, At.Y, P.Px(R.W), P.Px(R.H)};
		};
		L.Player = {O.X, O.Y, P.Px(PlayerW + 2.f * WindowInset), P.Px(PlayerH + 2.f * WindowInset)};
		L.Name = OnPage(P, O, {Comic::NameX, Comic::NameY});
		L.Kits = OnPage(P, O, {Comic::KitsX, Comic::KitsY});
		L.Health = Box(Comic::Health, O);
		L.Stamina = Box(Comic::Stamina, O);
		for (int i = 0; i < RageBlocks; ++i) L.Rage[i] = Box(ComicRage(i), O);
		const FPoint Pip = OnPage(P, O, {Comic::PipX, Comic::RowY});
		L.Pips = {Pip.X, Pip.Y, P.Px(Comic::PipRoom), P.Px(Comic::RowH)};
		L.BossBar = Box(Comic::BossBar, B);
		return L;
	}

	/** A shape of page points from O, filled about their middle: every one
	    given is star-shaped about it and turns clockwise. Grow (page px)
	    swells it, for an outline drawn under it; ClipW (page px) cuts it off
	    that far right of O, for a plate wiping open. */
	inline void Shape(FDrawList& Out, const FPage& P, const FPoint& O, const FPoint* Pts, int N, const FRgba& C,
	                  EHudGroup G, EHudPart Pt, float Grow = 0.f, float ClipW = 1e9f)
	{
		constexpr int Most = 32;
		if (N < 3 || N > Most)
		{
			return;
		}
		FPoint S[Most], T[2 * Most];
		for (int i = 0; i < N; ++i) S[i] = OnPage(P, O, Pts[i]);
		if (Grow > 0.f)
		{
			FPoint Big[Most];
			GrowRing(S, N, P.Px(Grow), Big);
			for (int i = 0; i < N; ++i) S[i] = Big[i];
		}
		const float Right = O.X + P.Px(ClipW);
		int M = 0;
		for (int i = 0; i < N; ++i)
		{
			const FPoint& A = S[i];
			const FPoint& B = S[(i + 1) % N];
			if (A.X <= Right) T[M++] = A;
			if ((A.X <= Right) != (B.X <= Right))
			{
				T[M++] = {Right, A.Y + (B.Y - A.Y) * (Right - A.X) / (B.X - A.X)};
			}
		}
		if (M < 3)
		{
			return;
		}
		auto Tri = [&](const FPoint& A, const FPoint& B, const FPoint& D)
		{
			// a sliver of nothing (a wipe just past a corner) is not drawn
			if (FMath::Abs((B.X - A.X) * (D.Y - A.Y) - (B.Y - A.Y) * (D.X - A.X)) > 1e-3f)
			{
				Out.Tri(A, C, B, C, D, C, G, Pt);
			}
		};
		if (M <= 4)
		{
			for (int i = 2; i < M; ++i) Tri(T[0], T[i - 1], T[i]);
			return;
		}
		FPoint Mid{0.f, 0.f};
		for (int i = 0; i < M; ++i)
		{
			Mid.X += T[i].X / static_cast<float>(M);
			Mid.Y += T[i].Y / static_cast<float>(M);
		}
		for (int i = 0; i < M; ++i) Tri(Mid, T[i], T[(i + 1) % M]);
	}

	/** A comic's burst round C: Spikes points out to (Rx, Ry) times each one's
	    own Reach, and back between them to Inner of it. Clockwise. */
	inline int Burst(const FPoint& C, float Rx, float Ry, float Inner, const float* Reach, int Spikes, float Turn,
	                 FPoint* Out)
	{
		for (int i = 0; i < Spikes; ++i)
		{
			const float A = Turn + 6.2831853f * static_cast<float>(i) / static_cast<float>(Spikes);
			const float B = A + 3.1415927f / static_cast<float>(Spikes);
			Out[2 * i] = {C.X + Rx * Reach[i] * FMath::Cos(A), C.Y + Ry * Reach[i] * FMath::Sin(A)};
			Out[2 * i + 1] = {C.X + Rx * Inner * FMath::Cos(B), C.Y + Ry * Inner * FMath::Sin(B)};
		}
		return 2 * Spikes;
	}

	/** A comic health bar: a cream line and a black one round it, the trough,
	    the trail where it was (Ghost), the flat fill (matte since
	    2027-01-01, "remove gloss visual": it had a glint along its top),
	    and the black cuts that part it into segments. */
	inline void SlantBar(FDrawList& Out, const FPage& P, const FPoint& O, const FSlant& S, float Fill, float Ghost,
	                     const FRgba& C, const FRgba& Trail, const FRgba& Empty, EHudGroup G, float ClipW = 1e9f)
	{
		FPoint Q[4];
		S.Cut(0.f, 1.f, 0.f, 1.f, Q);
		Shape(Out, P, O, Q, 4, Colour::Ice, G, EHudPart::Keyline, 5.f, ClipW);
		Shape(Out, P, O, Q, 4, Colour::Ink, G, EHudPart::Keyline, 3.f, ClipW);
		Shape(Out, P, O, Q, 4, Empty, G, EHudPart::Trough, 0.f, ClipW);
		const float F = FMath::Clamp(Fill, 0.f, 1.f), Gh = FMath::Clamp(Ghost, 0.f, 1.f);
		const float Min = 0.5f / FMath::Max(P.Px(S.TR.X - S.TL.X), 1.f);   // under half a pixel is not drawn
		if (Gh > F + Min)
		{
			S.Cut(0.f, Gh, 0.f, 1.f, Q);
			Shape(Out, P, O, Q, 4, Trail, G, EHudPart::Trail, 0.f, ClipW);
		}
		if (F > Min)
		{
			S.Cut(0.f, F, 0.f, 1.f, Q);
			Shape(Out, P, O, Q, 4, C, G, EHudPart::Fill, 0.f, ClipW);
		}
		const float Half = 1.5f / (S.TR.X - S.TL.X);
		for (int i = 1; i < Comic::Segments; ++i)
		{
			const float U = static_cast<float>(i) / static_cast<float>(Comic::Segments);
			S.Cut(U - Half, U + Half, 0.f, 1.f, Q);
			Shape(Out, P, O, Q, 4, Colour::Ink, G, EHudPart::Cell, 0.f, ClipW);
		}
	}

	/** A small comic gauge (stamina, a rage block, an MP pip): a black edge,
	    the trough, the fill. */
	inline void SlantGauge(FDrawList& Out, const FPage& P, const FPoint& O, const FSlant& S, float Fill,
	                       const FRgba& C, const FRgba& Frame, const FRgba& Empty, EHudGroup G)
	{
		FPoint Q[4];
		S.Cut(0.f, 1.f, 0.f, 1.f, Q);
		Shape(Out, P, O, Q, 4, Frame, G, EHudPart::Keyline, 2.5f);
		Shape(Out, P, O, Q, 4, Empty, G, EHudPart::Trough);
		const float F = FMath::Clamp(Fill, 0.f, 1.f);
		if (F > 0.5f / FMath::Max(P.Px(S.TR.X - S.TL.X), 1.f))
		{
			S.Cut(0.f, F, 0.f, 1.f, Q);
			Shape(Out, P, O, Q, 4, C, G, EHudPart::Fill);
		}
	}

	/** Saud in his leaning frame: his quiff, faded sides, heavy brows, cream
	    top and the flag on it. */
	inline void ComicPortrait(FDrawList& Out, const FPage& P, const FPoint& O)
	{
		const EHudGroup G = EHudGroup::Player;
		auto Poly = [&](const FPoint* Pts, int N, const FRgba& C) { Shape(Out, P, O, Pts, N, C, G, EHudPart::Art); };
		const FPoint Frame[4] = {{30.f, 40.f}, {141.f, 40.f}, {119.f, 156.f}, {8.f, 156.f}};
		const FPoint Inside[4] = {{36.f, 46.f}, {133.f, 46.f}, {115.f, 150.f}, {18.f, 150.f}};
		Shape(Out, P, O, Frame, 4, Colour::Ink, G, EHudPart::Art, 3.f);
		Poly(Frame, 4, Colour::Cyan);
		Poly(Inside, 4, LerpColour(Colour::Cyan, Colour::Ink, 0.72f));

		const FPoint Neck[4] = {{66.f, 104.f}, {86.f, 104.f}, {89.f, 128.f}, {63.f, 128.f}};
		const FPoint Shoulders[8] = {{22.f, 150.f}, {26.f, 138.f}, {42.f, 128.f}, {63.f, 121.f}, {89.f, 121.f},
		                             {108.f, 128.f}, {115.f, 138.f}, {114.f, 150.f}};
		const FPoint TopL[5] = {{44.f, 150.f}, {48.f, 125.f}, {62.f, 120.f}, {76.f, 134.f}, {76.f, 150.f}};
		const FPoint TopR[5] = {{76.f, 134.f}, {90.f, 120.f}, {104.f, 125.f}, {108.f, 150.f}, {76.f, 150.f}};
		Poly(Neck, 4, Bust::Shade);
		Poly(Shoulders, 8, Bust::Skin);
		Poly(TopL, 5, Bust::Top);
		Poly(TopR, 5, Bust::Top);
		const FPoint Green[4] = {{90.f, 137.f}, {104.f, 137.f}, {104.f, 139.7f}, {90.f, 139.7f}};
		const FPoint White[4] = {{90.f, 139.7f}, {104.f, 139.7f}, {104.f, 142.3f}, {90.f, 142.3f}};
		const FPoint Red[4] = {{90.f, 142.3f}, {104.f, 142.3f}, {104.f, 145.f}, {90.f, 145.f}};
		const FPoint Hoist[4] = {{90.f, 137.f}, {95.f, 139.7f}, {95.f, 142.3f}, {90.f, 145.f}};
		Poly(Green, 4, Bust::Green);
		Poly(White, 4, Colour::Ice);
		Poly(Red, 4, Bust::Red);
		Poly(Hoist, 4, Colour::Ink);

		const FPoint EarL[4] = {{49.f, 82.f}, {55.f, 80.f}, {57.f, 96.f}, {51.f, 93.f}};
		const FPoint EarR[4] = {{97.f, 80.f}, {103.f, 82.f}, {101.f, 93.f}, {95.f, 96.f}};
		const FPoint Face[8] = {{58.f, 64.f}, {94.f, 64.f}, {99.f, 84.f}, {95.f, 102.f}, {84.f, 114.f},
		                        {68.f, 114.f}, {57.f, 102.f}, {53.f, 84.f}};
		Poly(EarL, 4, Bust::Skin);
		Poly(EarR, 4, Bust::Skin);
		Poly(Face, 8, Bust::Skin);

		const FPoint Crown[8] = {{54.f, 60.f}, {64.f, 52.f}, {80.f, 49.f}, {94.f, 53.f}, {100.f, 62.f},
		                         {94.f, 66.f}, {76.f, 63.f}, {58.f, 66.f}};
		const FPoint TipL[3] = {{53.f, 73.f}, {54.f, 60.f}, {58.f, 66.f}};
		const FPoint TipR[3] = {{100.f, 62.f}, {99.f, 75.f}, {94.f, 66.f}};
		const FPoint SideL[4] = {{53.f, 66.f}, {59.f, 66.f}, {57.f, 85.f}, {53.f, 80.f}};
		const FPoint SideR[4] = {{93.f, 66.f}, {99.f, 66.f}, {99.f, 80.f}, {95.f, 85.f}};
		const FPoint Quiff[6] = {{58.f, 58.f}, {70.f, 45.f}, {93.f, 37.f}, {88.f, 47.f}, {98.f, 55.f}, {76.f, 53.f}};
		const FRgba Fade = LerpColour(Bust::Hair, Bust::Skin, 0.4f);
		Poly(SideL, 4, Fade);
		Poly(SideR, 4, Fade);
		Poly(Crown, 8, Bust::Hair);
		Poly(TipL, 3, Bust::Hair);
		Poly(TipR, 3, Bust::Hair);
		Poly(Quiff, 6, Bust::Hair);

		const FPoint BrowL[4] = {{58.f, 75.f}, {72.f, 78.f}, {72.f, 82.f}, {58.f, 80.f}};
		const FPoint BrowR[4] = {{80.f, 78.f}, {94.f, 75.f}, {94.f, 80.f}, {80.f, 82.f}};
		const FPoint EyeL[4] = {{61.f, 84.f}, {70.f, 85.f}, {69.f, 88.f}, {62.f, 88.f}};
		const FPoint EyeR[4] = {{82.f, 85.f}, {91.f, 84.f}, {90.f, 88.f}, {83.f, 88.f}};
		const FPoint Nose[3] = {{76.f, 86.f}, {81.f, 99.f}, {72.f, 99.f}};
		const FPoint Mouth[4] = {{68.f, 105.f}, {84.f, 103.f}, {82.f, 106.5f}, {70.f, 107.f}};
		Poly(BrowL, 4, Bust::Hair);
		Poly(BrowR, 4, Bust::Hair);
		Poly(EyeL, 4, Colour::Ink);
		Poly(EyeR, 4, Colour::Ink);
		Poly(Nose, 3, Bust::Shade);
		Poly(Mouth, 4, Bust::Lip);
	}

	/** His panel, the comic's: the portrait in a black burst with the hawk on
	    its corner, his name on a dotted strip, his health the long slanted
	    bar, then stamina, and rage and MP on one line. */
	inline void ComicStatus(FDrawList& Out, const FPage& P, const FLayout& L, const FHudState& S)
	{
		const EHudGroup G = EHudGroup::Player;
		const FPoint O = {L.Player.X, L.Player.Y};
		const float T = P.Px(TitleText), Stroke = P.Px(TextStroke);
		const bool bDanger = S.Health <= DangerBelow;
		const float Beat = bDanger ? 0.55f + 0.45f * Pulse(S.Clock, DangerPulseHz) : 1.f;
		const FRgba Edge = bDanger ? WithAlpha(Colour::Danger, Beat) : Colour::Ice;

		// the burst behind the portrait and the jagged plate behind the bars
		FPoint Ring[18];
		const int N = Burst({80.f, 80.f}, 72.f, 72.f, 0.70f, Comic::SpikeReach, 9, -1.9f, Ring);
		Shape(Out, P, O, Ring, N, Edge, G, EHudPart::Edge, 5.f);
		Shape(Out, P, O, Ring, N, Colour::Ink, G, EHudPart::Panel);
		const FPoint Blade[10] = {{132.f, 54.f}, {514.f, 42.f}, {502.f, 88.f}, {514.f, 96.f}, {492.f, 114.f},
		                          {508.f, 150.f}, {394.f, 147.f}, {334.f, 156.f}, {150.f, 153.f}, {138.f, 108.f}};
		Shape(Out, P, O, Blade, 10, Edge, G, EHudPart::Edge, 3.f);
		Shape(Out, P, O, Blade, 10, Colour::Ink, G, EHudPart::Panel);
		ComicPortrait(Out, P, O);

		// the hawk, on the burst's corner
		const FPoint Gem[4] = {{28.f, 8.f}, {48.f, 28.f}, {28.f, 48.f}, {8.f, 28.f}};
		Shape(Out, P, O, Gem, 4, Edge, G, EHudPart::Art, 2.5f);
		Shape(Out, P, O, Gem, 4, Colour::Ink, G, EHudPart::Art);
		const FPoint WingL[3] = {{12.f, 20.f}, {26.f, 26.f}, {23.f, 34.f}};
		const FPoint WingR[3] = {{44.f, 20.f}, {33.f, 34.f}, {30.f, 26.f}};
		const FPoint Body[3] = {{24.f, 24.f}, {32.f, 24.f}, {28.f, 44.f}};
		const FPoint Beak[3] = {{25.f, 24.f}, {28.f, 16.f}, {31.f, 24.f}};
		Shape(Out, P, O, WingL, 3, Colour::Gold, G, EHudPart::Art);
		Shape(Out, P, O, WingR, 3, Colour::Gold, G, EHudPart::Art);
		Shape(Out, P, O, Body, 3, Colour::Gold, G, EHudPart::Art);
		Shape(Out, P, O, Beak, 3, Colour::Gold, G, EHudPart::Art);

		// his name in black on a cream strip, dots thickening to its tail
		const FPoint Strip[8] = {{150.f, 18.f}, {318.f, 8.f}, {336.f, 20.f}, {322.f, 27.f}, {342.f, 34.f},
		                         {320.f, 47.f}, {148.f, 52.f}, {158.f, 35.f}};
		FPoint Drop[8];
		for (int i = 0; i < 8; ++i) Drop[i] = {Strip[i].X + 4.f, Strip[i].Y + 5.f};
		Shape(Out, P, O, Drop, 8, Colour::Ink, G, EHudPart::Panel);
		Shape(Out, P, O, Strip, 8, Colour::Ice, G, EHudPart::Panel);
		for (int c = 0; c < 3; ++c)
		{
			for (int r = 0; r < 3; ++r)
			{
				const float R = 1.5f + 0.9f * static_cast<float>(c);
				const float X = 292.f + 11.f * static_cast<float>(c) + 4.f * static_cast<float>(r % 2);
				const float Y = 20.f + 9.5f * static_cast<float>(r);
				const FPoint Dot[4] = {{X, Y - R}, {X + R, Y}, {X, Y + R}, {X - R, Y}};
				Shape(Out, P, O, Dot, 4, Colour::Ink, G, EHudPart::Art);
			}
		}
		Out.Text(EHudText::Name, 0, L.Name, T, Colour::Ink, 0.f, false, G);
		if (S.Kits > 0)
		{
			const FPoint Tag[4] = {{360.f, 12.f}, {436.f, 12.f}, {428.f, 46.f}, {352.f, 46.f}};
			Shape(Out, P, O, Tag, 4, Edge, G, EHudPart::Edge, 2.f);
			Shape(Out, P, O, Tag, 4, Colour::Ink, G, EHudPart::Panel);
			DrawKits(Out, P, L.Kits, S.Kits);
		}

		// health: lime, a red chunk where it was; hurt badly, red with a cream one
		const FRgba Gone = bDanger ? LerpColour(Colour::Trough, Colour::Blood, DangerTrough) : Colour::Trough;
		SlantBar(Out, P, O, Comic::Health, S.Health, S.Ghost, bDanger ? Colour::Health : Colour::Lime,
		         bDanger ? WithAlpha(Colour::Ice, 0.9f) : Colour::Blood, Gone, G);
		// stamina: a press refused for want of it swells the line and turns it red
		const float Denied = 1.f - FMath::Clamp((S.SinceDenied - DeniedHold) / (DeniedSeconds - DeniedHold), 0.f, 1.f);
		const float Swell = DeniedSwell * Denied;
		FSlant Line = Comic::Stamina;
		Line.TL.Y -= Swell;
		Line.TR.Y -= Swell;
		Line.BL.Y += Swell;
		SlantGauge(Out, P, O, Line, S.Stamina, Colour::Cyan, LerpColour(Colour::Ink, Colour::Danger, Denied),
		           LerpColour(Colour::Trough, Colour::Danger, Denied), G);
		// rage: five slanted blocks; full, one gold block that says READY
		if (!S.bRageReady)
		{
			for (int i = 0; i < RageBlocks; ++i)
			{
				SlantGauge(Out, P, O, ComicRage(i), RageBlock(S.Rage, i), Colour::Gold, Colour::Ink, Colour::Trough, G);
			}
		}
		else
		{
			FPoint Q[4];
			Comic::Ready.Cut(0.f, 1.f, 0.f, 1.f, Q);
			Shape(Out, P, O, Q, 4, Colour::Ink, G, EHudPart::Keyline, 2.5f);
			const FRgba C = LerpColour(Colour::Gold, Colour::Panel, 0.2f * Pulse(S.Clock, RagePulseHz));
			Shape(Out, P, O, Q, 4, WithAlpha(C, bDanger ? ReadyDim : 1.f), G, EHudPart::Fill);
			const FPoint Mid = OnPage(P, O, Comic::Ready.At(0.5f, 0.5f));
			Out.Text(EHudText::Ready, 0, {Mid.X, Mid.Y - 0.5f * T}, T, Colour::Ink, 0.f, true, G);
		}
		// MP, a slanted pip for each burning punch
		if (S.bHawk)
		{
			const int Most = Punches(1.f, S.ManaPunch), Has = Punches(S.Mana, S.ManaPunch);
			const FPoint Word = OnPage(P, O, {Comic::ManaX, Comic::RowY + 0.5f * (Comic::RowH - TitleText)});
			Out.Text(EHudText::Mana, 0, Word, T, Colour::Ice, Stroke, false, G);
			for (int i = 0; i < Most; ++i)
			{
				const float A = i < Has ? 1.f : 0.4f;
				SlantGauge(Out, P, O, ComicPip(Most, i), S.Mana / S.ManaPunch - static_cast<float>(i),
				           WithAlpha(Colour::Shadow, A), Colour::Ink, Colour::Trough, G);
			}
		}
	}

	/** COMBO, the comic's: the count in gold on a black burst, COMBO in black
	    on a slanted cream strip over it. */
	inline void ComicCombo(FDrawList& Out, const FPage& P, const FLayout& L, const FHudState& S)
	{
		const EHudGroup G = EHudGroup::Combo;
		const FPoint O = {L.Combo.X, L.Combo.Y};
		const float Punch = ComboPunch(S.SinceCombo), Stroke = P.Px(TextStroke);
		const int Count = S.Combo < 999 ? S.Combo : 999;
		const float H = P.Px(ComboText) * ComboRest * Punch * (Count > 99 ? ComboThree : 1.f);
		// one jagged black plate, its spikes the comic's burst; the count stands
		// well inside every notch
		const FPoint Jag[16] = {{2.f, 34.f}, {44.f, 38.f}, {88.f, 30.f}, {130.f, 36.f}, {174.f, 28.f}, {164.f, 76.f},
		                        {176.f, 98.f}, {164.f, 114.f}, {176.f, 170.f}, {128.f, 153.f}, {96.f, 176.f},
		                        {68.f, 153.f}, {6.f, 174.f}, {12.f, 126.f}, {-8.f, 104.f}, {10.f, 80.f}};
		Shape(Out, P, O, Jag, 16, Colour::Ice, G, EHudPart::Edge, 4.f);
		Shape(Out, P, O, Jag, 16, Colour::Ink, G, EHudPart::Panel);
		const FPoint Strip[4] = {{18.f, 2.f}, {166.f, -4.f}, {156.f, 36.f}, {8.f, 42.f}};
		const FPoint Drop[4] = {{22.f, 7.f}, {170.f, 1.f}, {160.f, 41.f}, {12.f, 47.f}};
		Shape(Out, P, O, Drop, 4, Colour::Ink, G, EHudPart::Panel);
		Shape(Out, P, O, Strip, 4, Colour::Ice, G, EHudPart::Panel);
		Out.Text(EHudText::Title, static_cast<int>(ETitle::Combo), L.ComboTitle, P.Px(TitleText), Colour::Ink, 0.f, true, G);
		Out.Text(EHudText::Count, Count, {L.Count.X, L.Count.Y - 0.5f * H}, H, Colour::Gold, Stroke, true, G);
	}

	/** A boss, the comic's: a black slanted plate, WARNING in red, his name in
	    black on a cream strip, his health a long slanted bar; it all wipes
	    open when he is first seen. */
	inline void ComicWarning(FDrawList& Out, const FPage& P, const FLayout& L, const FHudState& S)
	{
		const EHudGroup G = EHudGroup::Boss;
		const FPoint O = {L.Boss.X, L.Boss.Y};
		const float T = FMath::Clamp(S.BossSince / BannerRevealSeconds, 0.f, 1.f);
		const float Shown = BossW * (1.f - (1.f - T) * (1.f - T) * (1.f - T));
		const float Beat = S.bBossEnraged ? 0.55f + 0.45f * Pulse(S.Clock, DangerPulseHz) : 1.f;
		const FRgba Edge = S.bBossEnraged ? WithAlpha(Colour::Danger, Beat) : Colour::Ice;
		const FPoint Plate[4] = {{18.f, -1.f}, {1080.f, -1.f}, {1062.f, 49.f}, {0.f, 49.f}};
		Shape(Out, P, O, Plate, 4, Edge, G, EHudPart::Edge, 3.f, Shown);
		Shape(Out, P, O, Plate, 4, Colour::Ink, G, EHudPart::Panel, 0.f, Shown);
		const FPoint Slash[4] = {{180.f, 4.f}, {189.f, 4.f}, {177.f, 44.f}, {168.f, 44.f}};
		Shape(Out, P, O, Slash, 4, Colour::Danger, G, EHudPart::Art, 0.f, Shown);
		const FPoint Strip[4] = {{196.f, 3.f}, {466.f, 3.f}, {456.f, 45.f}, {186.f, 45.f}};
		Shape(Out, P, O, Strip, 4, Colour::Ice, G, EHudPart::Panel, 0.f, Shown);
		if (S.BossSince >= BannerCutInSeconds)
		{
			Out.Text(EHudText::Title, static_cast<int>(ETitle::Warning), L.BossTitle, P.Px(TitleText), Colour::Danger,
			         P.Px(TextStroke), false, G);
			Out.Text(EHudText::BossName, 0, L.BossName, P.Px(BossNameText), Colour::Ink, 0.f, false, G);
		}
		SlantBar(Out, P, O, Comic::BossBar, S.BossHealth, S.BossGhost, Colour::Health, WithAlpha(Colour::Ice, 0.9f),
		         Colour::Trough, G, Shown);
	}

	/** The whole HUD for one frame: warning rings and street bars under
	    everything, then Saud's STATUS window, the COMBO window, a boss's
	    WARNING. Pure: the same state and page give the same list. */
	inline void Build(const FPage& P, const FHudState& S, FDrawList& Out)
	{
		Out.Reset();
		const FLayout L = S.bComic ? LayComic(P) : Lay(P);
		const float Key = FMath::Max(1.f, P.Px(EdgePx));   // whole pixels at 1080, so a frame is as thick on its right as on its left

		const int NumWarn = S.NumWarn < MaxWarnRings ? S.NumWarn : MaxWarnRings;
		for (int i = 0; i < NumWarn; ++i)
		{
			DrawWarnRing(Out, P, S.Warn[i], S.Clock);
		}
		// Over a street man's head, for a while after he is hit.
		const int NumStreet = S.NumStreet < MaxStreetBars ? S.NumStreet : MaxStreetBars;
		for (int i = 0; i < NumStreet; ++i)
		{
			const FStreetBar& B = S.Street[i];
			const FRect R = {B.X - 0.5f * L.EnemyBarW, B.Y, L.EnemyBarW, L.EnemyBarH};
			SysBar(Out, R, B.Fill, B.Ghost, Colour::Health, WithAlpha(S.bComic ? Colour::Ink : Colour::System, 0.9f),
			       FMath::Max(1.f, P.Px(EnemyInk)), R.W, EHudGroup::Street);
		}
		if (S.bPlayer)
		{
			if (S.bComic) ComicStatus(Out, P, L, S);
			else DrawStatus(Out, P, L, S, Key);
		}
		if (S.Combo >= 2)
		{
			if (S.bComic) ComicCombo(Out, P, L, S);
			else DrawCombo(Out, P, L, S);
		}
		if (S.bBoss)
		{
			if (S.bComic) ComicWarning(Out, P, L, S);
			else DrawWarning(Out, P, L, S, Key);
		}
	}

}
