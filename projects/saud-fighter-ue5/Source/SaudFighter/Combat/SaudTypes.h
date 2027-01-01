#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GameplayTagContainer.h"
#include "SaudTypes.generated.h"

class USaudFightStyleData;
class UAnimMontage;
class UStaticMesh;
class UWorld;

/**
 * Shared data for the whole game. Every tunable that lived in the JS build's
 * ATK / TYPES / STAGES tables lives here as a DataTable row, so designers can
 * retune the game from CSV without touching C++.
 */

/** Which upgrade track an attack scales with. */
UENUM(BlueprintType)
enum class EAttackFamily : uint8
{
	Box		UMETA(DisplayName = "Boxing"),
	Kick	UMETA(DisplayName = "Kicking")
};

/** Combat state machine. Mirrors the JS fighter `state` field one-for-one. */
UENUM(BlueprintType)
enum class EFighterState : uint8
{
	Idle,
	Walk,
	Attack,
	Hit,
	Block,
	Dash,
	Down,
	Dead
};

/** Traversal and demolition abilities found in the world, never bought. */
UENUM(BlueprintType)
enum class EAbility : uint8
{
	None		UMETA(Hidden),
	Vault,
	DashLeap,
	PowerKick,
	Haymaker,
	/** Punches carry fire. Spends mana, and only punches -- kicks stay cold.
	    Unlike the other four this one is not a traversal key: it opens the
	    door to the arena rather than a gate inside a stage. */
	HawkFist,
	/** A real jump. Until it is found JumpPower is zero and the button does
	    nothing, which is what makes finding it change every area behind you. */
	Jump,
	/** Pull up onto any ledge, not only the ones VAULT was placed for. The
	    general answer, deliberately later than the specific one. */
	Climb
};

/**
 * The bridge between the two ways the game names a talent.
 *
 * The gameplay layer works in tags, because a tag can be asked "is this any
 * kind of punch" and an enum cannot. The world -- gates, routes, the save --
 * still works in EAbility, because that is what is written to disk and what
 * the data tables carry. Rather than pick one and rewrite everything, the
 * two are kept in step here, in the one function each direction, so a talent
 * added to either is a compile error until it is added to both.
 */
namespace SaudTalents
{
	SAUDFIGHTER_API FGameplayTag TagFor(EAbility Ability);
	SAUDFIGHTER_API EAbility AbilityFor(const FGameplayTag& Tag);
}

/** What a sealed route wants from the player. */
UENUM(BlueprintType)
enum class EGateType : uint8
{
	Stash,		// opens on approach, needs nothing
	Ledge,		// opens on approach, needs Vault
	Gap,		// opens on approach, needs DashLeap
	Shutter,	// three kicks, needs PowerKick
	Wall		// three punches, needs Haymaker
};

UENUM(BlueprintType)
enum class EPickupKind : uint8
{
	Food,		// restores health
	RageOrb		// fills the rage meter
};

/**
 * One strike. Timings are in seconds and run startup -> active -> recovery,
 * exactly as the browser build did: hits only land during the active window.
 */
USTRUCT(BlueprintType)
struct FAttackDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	EAttackFamily Family = EAttackFamily::Box;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float Damage = 7.f;

	/** Wind-up before the hitbox turns on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "0"))
	float Startup = 0.07f;

	/** How long the hitbox stays live. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "0"))
	float Active = 0.06f;

	/** Locked-out time after the hitbox closes — this is what makes whiffing hurt. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "0"))
	float Recovery = 0.13f;

	/** Reach measured forward from the attacker's centre, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float Reach = 110.f;

	/** Half-width of the hitbox along the depth axis, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float DepthTolerance = 55.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	float Knockback = 140.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float StaminaCost = 5.f;

	/** Heavy blows can knock down and cause more hitstop. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	bool bHeavy = false;

	/** Hits every valid target instead of stopping at the first (the finisher). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	bool bMultiHit = false;

	/** Montage to play. Optional — the game is fully playable without animation. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Presentation")
	TSoftObjectPtr<UAnimMontage> Montage;

	float TotalTime() const { return Startup + Active + Recovery; }
};

/** An enemy archetype. */
USTRUCT(BlueprintType)
struct FFighterDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fighter")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fighter")
	FText DisplayNameArabic;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fighter", meta = (ClampMin = "1"))
	float MaxHealth = 46.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fighter")
	float PowerMultiplier = 0.8f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fighter")
	float MoveSpeed = 240.f;

	/** Distance the AI tries to hold before committing to a strike. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI")
	float PreferredRange = 110.f;

	/** Seconds between attack attempts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI")
	float AttackInterval = 1.55f;

	/** 0..1 chance of guarding when the player commits nearby. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI", meta = (ClampMin = "0", ClampMax = "1"))
	float GuardChance = 0.12f;

	/** Strike and retreat rather than staying in the pocket. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI")
	bool bHitAndRun = false;

	/** Bosses resist knockdown and gain a second phase at half health. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fighter")
	bool bIsBoss = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fighter")
	int32 ExperienceValue = 14;

	/** Row names into the attack table. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI")
	TArray<FName> Moves;

	/** How it fights, as opposed to how hard it hits. Without one the fighter
	    falls back to the plain close-and-swing AI, which is what every
	    archetype used to do. Generated per archetype by
	    Tools/levels/build_data_assets.py. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI")
	TSoftObjectPtr<USaudFightStyleData> FightStyle;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Presentation")
	TSoftClassPtr<AActor> PawnClass;

	/** The body he wears, when it is not his pawn class's own: a row from a
	    level's own fighter table (the monkey island's creatures,
	    DT_IslandFighters) names its skeletal mesh here and the director puts
	    it on him before he finishes spawning. Empty: the class's mesh. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Presentation")
	TSoftObjectPtr<class USkeletalMesh> Mesh;
};

/** One locked wave inside a stage. */
USTRUCT(BlueprintType)
struct FWaveDef
{
	GENERATED_BODY()

	/** Distance along the stage that triggers the lock. Negative fires immediately. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave")
	float TriggerDistance = 1200.f;

	/** Rows from the fighter table, one entry per body to spawn. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave")
	TArray<FName> Fighters;

	/** Extra scaling applied on top of the stage tier. -1 uses the stage's tier. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave")
	int32 TierOverride = -1;
};

/** A sealed route placed in a stage. */
USTRUCT(BlueprintType)
struct FGateDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gate")
	float Distance = 2400.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gate")
	EGateType Type = EGateType::Wall;

	/** Granted on opening. None means this gate pays experience instead. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gate")
	EAbility RewardAbility = EAbility::None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gate")
	int32 RewardExperience = 0;
};

USTRUCT(BlueprintType)
struct FStageDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	FText DisplayNameArabic;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage", meta = (MultiLine = true))
	FText Briefing;

	/** Playable length along X, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	float Length = 12000.f;

	/** The stage's place in the table (DT_Stages.json's "Index"), which is
	    what every map builder turns its district with
	    (SaudArena::DistrictPhase). -1 for a row that is not a district --
	    the prologue's -- and the director falls back to the strip's rules. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	int32 Index = -1;

	/** Raises every enemy's health and power in this stage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	int32 Tier = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	bool bIsBossStage = false;

	/** Endless mode: waves are generated instead of authored, and there is no exit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	bool bSurvival = false;

	/** A fight that stands where its director stands -- a level's own, not a
	    district of the ring (the monkey island's clearings and its temple,
	    DT_MonkeyIsland): its waves wake when the player comes within
	    SaudArena::SiteRadius of the director, are fought there, and the row
	    is cleared when they are down. Not exported from the browser; false
	    for every row that is. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	bool bFightAtDirector = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	TArray<FWaveDef> Waves;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	TArray<FGateDef> Gates;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stage")
	TSoftObjectPtr<UWorld> Level;
};

/**
 * The tables below exist because the browser build grew systems the first
 * port did not have -- talents, upgrade tracks, an XP curve, weapons -- and
 * Tools/export/export.mjs now writes all of them. Each one is a straight
 * mirror of an assets/*.js file, so the shape is dictated by that file rather
 * than chosen here.
 */

/** An ability found in the world. Never bought; see FUpgradeDef for those. */
USTRUCT(BlueprintType)
struct FTalentDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Talent")
	EAbility Ability = EAbility::None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Talent")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Talent")
	FText DisplayNameArabic;

	/** The glyph the HUD draws for it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Talent")
	FString Icon;

	/** Mana spent per use. Zero for the traversal talents, which are passive. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Talent", meta = (ClampMin = "0"))
	float ManaCost = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Talent", meta = (MultiLine = true))
	FText Description;
};

/** What a kind of sealed route wants. The placement of one is FGateDef. */
USTRUCT(BlueprintType)
struct FGateKindDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gate")
	EGateType GateType = EGateType::Wall;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gate")
	EAbility RequiredAbility = EAbility::None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gate")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gate")
	FText DisplayNameArabic;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gate")
	FText Hint;

	/** Shutters take kicks and walls take punches: the right family of strike,
	    not just any hit. None means the gate opens on approach. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gate")
	EAttackFamily BreakFamily = EAttackFamily::Box;
};

/** One bought level of one upgrade track. The browser holds this as a cost
    function; a DataTable cannot, so the export samples every level into a
    row and Unreal gets the lookup it wanted anyway. */
USTRUCT(BlueprintType)
struct FUpgradeDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade")
	FName Track;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade")
	FText DisplayNameArabic;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade")
	FText Description;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "1"))
	int32 Level = 1;

	/** Experience for this level alone. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0"))
	int32 Cost = 120;

	/** Everything spent on this track to reach this level. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0"))
	int32 CumulativeCost = 120;
};

/** One rung of the fighter's rank. Sampled from the browser's curve for the
    same reason the upgrade costs are. */
USTRUCT(BlueprintType)
struct FLevelDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Level", meta = (ClampMin = "1"))
	int32 Level = 1;

	/** Total earned experience needed to stand here. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Level", meta = (ClampMin = "0"))
	int32 ExperienceRequired = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Level", meta = (ClampMin = "0"))
	int32 StepFromPrevious = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Level")
	FText Title;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Level")
	float BonusHealth = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Level")
	float BonusMana = 0.f;
};

/** A colour, a row of DT_Colors.csv (the browser's scheme, exported by
    Tools/export/export.mjs) or DT_LookColors.csv (the look's palette, written
    by Tools/look/anime_look.py --colors). The row name is the colour's name
    (Kit_Saud_Band, Look_Blood); R, G, B are the sRGB encoding, 0-1. Read
    since 2026-10-03, by USaudConfigSubsystem. */
USTRUCT(BlueprintType)
struct FColorDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	FString Group;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	FString Key;

	/** As the browser writes it: a hex, or an rgba() for a wash. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	FString Css;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	FString Hex;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	float R = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	float G = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	float B = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	float A = 1.f;
};

/** What a smashed crate can put in your hands. Every one multiplies punches
    and none of them touch kicks, so picking one up is a trade. */
USTRUCT(BlueprintType)
struct FWeaponDef : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	FText DisplayNameArabic;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon", meta = (ClampMin = "1"))
	float DamageMultiplier = 1.9f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	float BonusReach = 62.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	float BonusKnockback = 360.f;

	/** Connecting swings before it gives out. Whiffs cost nothing but time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon", meta = (ClampMin = "1"))
	int32 Uses = 12;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Presentation")
	float Length = 86.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Presentation")
	float Thickness = 10.8f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Presentation")
	TSoftObjectPtr<UStaticMesh> Mesh;
};

/** Difficulty multipliers, chosen on the map screen. */
USTRUCT(BlueprintType)
struct FDifficultyDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty")
	FText DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty")
	float EnemyDamage = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty")
	float EnemyHealth = 1.f;
};

/** Everything one strike needs to know about the blow that landed. */
USTRUCT(BlueprintType)
struct FHitResultData
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Hit")
	float Damage = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Hit")
	bool bBlocked = false;

	UPROPERTY(BlueprintReadOnly, Category = "Hit")
	bool bParried = false;

	UPROPERTY(BlueprintReadOnly, Category = "Hit")
	bool bKnockdown = false;

	/** Where the blow landed: the place on him his striker's limb is drawn to
	    (SaudMark::Contact), in front of his guard when it stopped there. */
	UPROPERTY(BlueprintReadOnly, Category = "Hit")
	FVector ImpactPoint = FVector::ZeroVector;

	/** Which way the blow was going there: a direction in the world, unit;
	    zero when nothing landed (SaudIK::StrikeWay). */
	UPROPERTY(BlueprintReadOnly, Category = "Hit")
	FVector ImpactDir = FVector::ZeroVector;
};

/** Static gameplay constants shared across the module. */
namespace SaudGameplay
{
	/**
	 * The place a locked fight happens in.
	 *
	 * It was a strip — 22 m along X, 8.4 m of depth in Y — because the
	 * playfield was a corridor and the camera never turned. Since 2026-09-16
	 * it is a circle around wherever the wave woke: the same size in every
	 * direction, because any other shape tells the player which way the
	 * level used to run. 11 m of radius is the old strip's width as a
	 * diameter, so the spacing every fight was tuned around is unchanged.
	 */
	constexpr float ArenaRadius = 1100.f;

	/** How far outside it a wave walks in from. */
	constexpr float SpawnRing = 1500.f;

	/** How far in from a district's rim a door or gate stands, so neither
	    sits exactly on the edge SaudArena::DistrictExtent draws. Shared
	    with Tools/fab/lay_out_world.py's EXIT_MARGIN and, since 2026-09-19,
	    Tools/levels/build_levels.py's -- the same number in three places
	    rather than one place two of them cannot include. */
	constexpr float ExitMargin = 200.f;

	/** The game is played on one map since 2026-09-23: AL-HALQA whole, the
	    nine districts on their ring with a road between each, built by
	    Tools/levels/build_world.py. L_Prologue leads into it and nothing
	    leads out of it; the per-stage maps build_levels.py makes are still
	    buildable, for working on one district alone, but the game never
	    opens them. */
	constexpr const TCHAR* WorldLevel = TEXT("L_AlHalqa_World");
	/** Where the game starts (DefaultEngine.ini's GameDefaultMap): a NEW
	    GAME reopens it with ?Start, straight into its fight. */
	constexpr const TCHAR* PrologueLevel = TEXT("L_Prologue");
	/** The monkey island (Tools/levels/build_monkey_island_level.py): a night
	    level, like the first one -- the look draws their skies as night. */
	constexpr const TCHAR* NightIslandLevel = TEXT("L_MonkeyIsland");
	/** Where in a district a player is put back when a save resumes there:
	    the same offset from its director Tools/levels/build_world.py puts
	    the souq's PlayerStart at (SPAWN_RADIUS), clear of every block. */
	constexpr float ResumeOffset = 300.f;
	constexpr float ResumeHeight = 110.f;

	constexpr float StaminaRegenPerSecond = 24.f;
	constexpr float BlockDamageMultiplier = 0.20f;
	/** What a blocked hit costs the man guarding it: stamina, and a share
	    of the blow's knockback. Both builds, the same numbers. */
	constexpr float BlockStaminaCost = 14.f;
	constexpr float BlockPushShare = 0.30f;
	/** IRON ARM, per bought level: the fraction taken off BlockStaminaCost
	    and off BlockPushShare. The browser owns these --
	    saud-fighter/assets/saud.js, perLevel.iron -- and exports them to
	    Content/Data/Player.json (IronArmBlockStamina / IronArmBlockPush);
	    nothing in C++ reads that file yet, so they are repeated here like
	    every other per-level number ApplyUpgrades uses. */
	constexpr float IronArmBlockStaminaPerLevel = 0.12f;
	constexpr float IronArmBlockPushPerLevel = 0.10f;
	constexpr float ParryWindow = 0.20f;
	constexpr float ComboWindow = 0.95f;
	constexpr float ComboResetTime = 1.7f;
	constexpr float RageMax = 100.f;

	/** At most this many enemies may be attacking at once, so crowds stay fair. */
	constexpr int32 MaxSimultaneousAttackers = 2;

	/** How close to an enemy's line to the player a teammate has to stand to
	    be in the way of it: a shoulder's width either side of the line. A
	    fighter whose line is blocked neither swings nor stands there -- he
	    steps off it (SaudBrain::LineBlocked, ClearLineStep). */
	constexpr float CrowdLineWidth = 70.f;
}
