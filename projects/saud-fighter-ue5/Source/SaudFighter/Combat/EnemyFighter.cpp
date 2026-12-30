#include "Combat/EnemyFighter.h"
#include "Combat/SaudArena.h"
#include "Combat/SaudBrain.h"
#include "Game/SaudAudioSubsystem.h"

#include "Combat/SaudCharacter.h"
#include "Combat/FightStyleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "World/WaveDirector.h"
#include "Components/CapsuleComponent.h"

AEnemyFighter::AEnemyFighter()
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessAI = EAutoPossessAI::Disabled;	// the behaviour lives here, not in a controller

	// Made here rather than in Blueprint so every enemy in the game has one
	// whatever it was spawned from. It stays inert until an archetype hands
	// it a style.
	FightStyle = CreateDefaultSubobject<UFightStyleComponent>(TEXT("FightStyle"));
}

void AEnemyFighter::ConfigureFromDefinition(const FFighterDef& Def, int32 Tier,
	float DifficultyHealth, float DifficultyDamage)
{
	const float TierBoost = 1.f + Tier * 0.10f;

	MaxHealth = FMath::Max(1.f, FMath::RoundToFloat(Def.MaxHealth * TierBoost * DifficultyHealth));
	Health = MaxHealth;

	PowerMultiplier  = Def.PowerMultiplier * TierBoost * DifficultyDamage;
	PreferredRange   = Def.PreferredRange;
	AttackInterval   = Def.AttackInterval;
	GuardChance      = Def.GuardChance;
	bHitAndRun       = Def.bHitAndRun;
	bIsBoss          = Def.bIsBoss;
	// MotionSet is his row (AWaveDirector sets it before this).
	bHasPhaseTwo     = Def.bIsBoss && SaudBrain::HasPhaseTwo(TCHAR_TO_ANSI(*MotionSet.ToString()));
	DisplayName      = Def.DisplayName;
	// The browser's isBoss line (index.html:3564, 3688): AL-WAHSH and AL-SAQR
	// only. ZAYOS is a boss in the roster but takes the ordinary knockdown
	// chance in the browser, so he takes it here too.
	bResistsKnockdown = bHasPhaseTwo;
	ExperienceValue  = Def.ExperienceValue;
	Moves            = Def.Moves;

	// The style is what makes this archetype fight like itself rather than
	// like every other archetype. Loaded synchronously because the fighter is
	// about to walk on screen and start deciding things.
	if (FightStyle && !Def.FightStyle.IsNull())
	{
		FightStyle->Style = Def.FightStyle.LoadSynchronous();
	}

	// A body wider than a man's (AL-SAQR's glove) gets a capsule as wide.
	const float Radius = SaudArena::BodyRadius(TCHAR_TO_ANSI(*MotionSet.ToString()));
	if (Radius > 0.f)
	{
		if (UCapsuleComponent* Capsule = GetCapsuleComponent())
		{
			Capsule->SetCapsuleRadius(Radius);
		}
	}

	// Enemies are not stamina limited — that budget is the player's problem.
	MaxStamina = Stamina = 9999.f;

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->MaxWalkSpeed = Def.MoveSpeed;
	}
}

float AEnemyFighter::GetFightingRange() const
{
	return (FightStyle && FightStyle->Style) ? FightStyle->Style->PreferredRange : PreferredRange;
}

void AEnemyFighter::SetArenaCircle(const FVector& InCentre, float InRadius)
{
	ArenaCentre = InCentre;
	ArenaRadius = InRadius;
}

void AEnemyFighter::GatherTargets(TArray<AFighterBase*>& OutTargets) const
{
	if (APawn* Player = UGameplayStatics::GetPlayerPawn(GetWorld(), 0))
	{
		if (AFighterBase* Fighter = Cast<AFighterBase>(Player))
		{
			if (Fighter->IsAlive())
			{
				OutTargets.Add(Fighter);
			}
		}
	}
}

void AEnemyFighter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (bHasPhaseTwo && !bEnraged && Health <= MaxHealth * 0.5f && IsAlive())
	{
		EnterPhaseTwo();
	}

	// One or the other decides, never both: a styled fighter would otherwise
	// be pulled towards its flank spot by the old AI while the style tried to
	// hold its range, and the two would cancel out into a shuffle.
	if (!FightStyle || !FightStyle->IsDriving())
	{
		ASaudCharacter* Player = Cast<ASaudCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
		if (Player && IsAlive() && !IsBusy())
		{
			TickAI(DeltaSeconds, Player);
		}
	}

	SetActorLocation(SaudArena::ClampToCircle(GetActorLocation(), ArenaCentre, ArenaRadius));
}

void AEnemyFighter::EnterPhaseTwo()
{
	bEnraged = true;
	PowerMultiplier *= 1.28f;
	AttackInterval  *= 0.70f;
	InvulnerableRemaining = 0.7f;

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->MaxWalkSpeed *= 1.20f;
	}
	// Phase two earns the finisher, and hurries whichever brain is driving.
	// The row is "Special": there has never been a "Rage" row in the attack
	// table, so the old name resolved to nothing and an enraged boss simply
	// logged a warning every time it tried to throw it.
	Moves.AddUnique(TEXT("Special"));
	if (FightStyle)
	{
		FStyleStrike Finisher;
		Finisher.AttackRow = TEXT("Special");
		Finisher.Bands = { ERangeBand::Mid, ERangeBand::Close };
		Finisher.Weight = 0.8f;
		FightStyle->AddStrike(Finisher);
		FightStyle->Haste = 1.f / 0.70f;
	}
	if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this)) { Audio->Play(TEXT("Boss_Enrage"), this); }
	BP_OnEnraged();
}

void AEnemyFighter::TickAI(float DeltaSeconds, ASaudCharacter* Player)
{
	AttackCooldown  = FMath::Max(0.f, AttackCooldown - DeltaSeconds);
	RetreatRemaining = FMath::Max(0.f, RetreatRemaining - DeltaSeconds);

	GuardRollTimer -= DeltaSeconds;
	if (GuardRollTimer <= 0.f)
	{
		GuardRollTimer = FMath::FRandRange(0.4f, 1.1f);
		GuardRoll = FMath::FRand();
	}

	const FVector Self = GetActorLocation();
	const FVector Target = Player->GetActorLocation();
	const FVector Delta = Target - Self;

	// Fighting, he faces the player; free (past SaudSteer::FreeBeyondCm) he
	// turns toward where he goes at a rate, below, as the styled brain does.
	const bool bSteerFree = IsMovingFree() || GetLocoTurn() != SaudSteer::ETurn::None;
	if (!bSteerFree)
	{
		FaceTowards(Target);
	}

	// Guard when the player commits nearby — this is what makes bouncers a
	// wall. Measured flat and against the facing: this was |X| < 240 and a
	// depth band on Y until 2026-09-24, a corridor's test that made the
	// guard and the range depend on which way the fight happened to lie.
	const float Distance = SaudArena::Flat(Delta);
	bBlocking = (Player->State == EFighterState::Attack)
		&& Distance < 240.f
		&& SaudArena::Covers(Facing, Delta)
		&& GuardRoll < GuardChance;

	const bool bInRange = SaudArena::InHitbox(Self, Facing, Target, PreferredRange * 0.95f, 70.f, 0.f, 0.f);

	if (bInRange && AttackCooldown <= 0.f && Moves.Num() > 0 && Player->State != EFighterState::Down)
	{
		// Only a couple of enemies may swing at once; the rest circle.
		if (AWaveDirector* Director = AWaveDirector::Get(GetWorld()))
		{
			if (!Director->TryClaimAttackToken(this))
			{
				return;
			}
		}

		const FName Move = Moves[FMath::RandRange(0, Moves.Num() - 1)];
		if (StartAttack(Move))
		{
			AttackCooldown = AttackInterval * FMath::FRandRange(0.75f, 1.45f);
			if (bHitAndRun)
			{
				RetreatRemaining = FMath::FRandRange(0.7f, 1.2f);
			}
		}
		return;
	}

	// Hold a spot around the player, at a bearing off the line he is already
	// on. It used to be a side on X, which in a district means the whole wave
	// lines up east and west of him however he turns, and closing from behind
	// could not happen at all.
	const float Range = RetreatRemaining > 0.f ? 660.f : PreferredRange * 0.70f;
	FVector Desired = SaudArena::FlankSpot(Target, Self, CrowdBearing, Range, LaneOffset);

	// Far away, forget the bearing and just close.
	if (SaudArena::Flat(Delta) > 950.f)
	{
		Desired = Target;
	}

	// Push off anyone already standing where this one wants to be. Six
	// fighters picking their spots independently will otherwise pile onto
	// the same ground; on a strip they queued along one axis and it never
	// came up.
	for (TActorIterator<AEnemyFighter> It(GetWorld()); It; ++It)
	{
		AEnemyFighter* Other = *It;
		if (Other == this || !IsValid(Other) || !Other->IsAlive()) { continue; }
		Desired = SaudArena::PushApart(Desired, Other->GetActorLocation(), 140.f);
	}
	Desired = SaudArena::ClampToCircle(FVector(Desired.X, Desired.Y, Self.Z),
	                                    ArenaCentre, ArenaRadius);

	const FVector ToDesired = Desired - Self;

	if (ToDesired.Size2D() > 20.f)
	{
		// One call, not one per axis: two calls are two sweeps and the second
		// starts where the first left off, which doubles a diagonal.
		const FVector Dir = ToDesired.GetSafeNormal2D();
		const float Share = bSteerFree ? SteerFree(Dir, true, DeltaSeconds) : 1.f;
		if (Share > 0.f)
		{
			AddMovementInput(Dir, (bBlocking ? 0.4f : 1.f) * Share);
		}
		State = EFighterState::Walk;
	}
	else if (State == EFighterState::Walk)
	{
		State = EFighterState::Idle;
	}
}

void AEnemyFighter::OnHitLanded(AFighterBase* Victim, const FHitResultData& Hit)
{
	// Whether the swing connected is the difference between pressing the
	// combination and paying for a miss, and only the hit resolution knows.
	// A guard that stopped it is its own answer: the style counts those.
	if (FightStyle)
	{
		if (Hit.bBlocked || Hit.bParried)
		{
			FightStyle->NotifyBlocked();
		}
		else
		{
			FightStyle->NotifyHitLanded();
		}
	}
}

void AEnemyFighter::OnKnockedDown()
{
	// Drop the token immediately so someone else can press the attack.
	if (AWaveDirector* Director = AWaveDirector::Get(GetWorld()))
	{
		Director->ReleaseAttackToken(this);
	}
}

float AEnemyFighter::GetPushScale() const
{
	return (FightStyle && FightStyle->Style) ? FightStyle->Style->PushScale : 1.f;
}
