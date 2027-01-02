#include "Combat/FighterBase.h"
#include "Combat/SaudBrain.h"
#include "Combat/SaudArena.h"
#include "Combat/SaudFeel.h"
#include "Combat/SaudMotionAnimInstance.h"
#include "Combat/SaudMotionComponent.h"
#include "Game/SaudAudioSubsystem.h"
#include "Game/SaudFeelSubsystem.h"

#include "Components/SkeletalMeshComponent.h"
#include "Engine/DataTable.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Gameplay/SaudAbilitySystemComponent.h"
#include "Gameplay/SaudAttributeSet.h"
#include "Gameplay/SaudGameplayTags.h"

AFighterBase::AFighterBase()
{
	PrimaryActorTick.bCanEverTick = true;

	// A beat-'em-up wants snappy, weightless-feeling ground control: no
	// acceleration ramp to fight against, and the character turns instantly.
	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->bOrientRotationToMovement = false;
		Move->bUseControllerDesiredRotation = false;
		Move->MaxAcceleration = 6000.f;
		Move->BrakingDecelerationWalking = 4000.f;
		Move->GroundFriction = 12.f;
		Move->RotationRate = FRotator(0.f, 1080.f, 0.f);
	}
	bUseControllerRotationYaw = false;

	// One component, one attribute set, made here rather than in Blueprint so
	// that every fighter in the game has them whatever it was spawned from.
	AbilitySystem = CreateDefaultSubobject<USaudAbilitySystemComponent>(TEXT("AbilitySystem"));
	Attributes = CreateDefaultSubobject<USaudAttributeSet>(TEXT("Attributes"));

	// The clips, played by state. Made here for the same reason: a fighter
	// spawned from any Blueprint moves the way its state says.
	Motion = CreateDefaultSubobject<USaudMotionComponent>(TEXT("Motion"));
}

void AFighterBase::BeginPlay()
{
	Super::BeginPlay();
	Health = MaxHealth;
	Stamina = MaxStamina;

	// The anime look draws a fighter's ink heavier than the world's, and
	// tells them apart by custom depth (Game/SaudLookSubsystem).
	if (USkeletalMeshComponent* Body = GetMesh())
	{
		Body->SetRenderCustomDepth(true);
		// The mesh poses after this fighter's Tick has turned and moved him
		// this frame (FaceTowards, ClampToCircle), so the body's lag and a held
		// foot are measured against the transform the frame is drawn with.
		Body->AddTickPrerequisiteActor(this);
	}

	if (AbilitySystem)
	{
		AbilitySystem->InitAbilityActorInfo(this, this);
		AbilitySystem->InitialiseFighter();
	}
}

UAbilitySystemComponent* AFighterBase::GetAbilitySystemComponent() const
{
	return AbilitySystem;
}

void AFighterBase::Tick_Climb(float DeltaSeconds)
{
	if (ClimbElapsed < 0.f)
	{
		return;
	}
	ClimbElapsed += DeltaSeconds;
	const float T = FMath::Clamp(ClimbElapsed / FMath::Max(0.01f, ClimbDuration), 0.f, 1.f);

	// Up first, then forward. Going diagonally would read as floating; a climb
	// is a pull followed by a step, and the curve is what sells the weight.
	const float Up = FMath::Clamp(T * 1.6f, 0.f, 1.f);
	const float Fwd = FMath::Clamp((T - 0.35f) / 0.65f, 0.f, 1.f);

	FVector Pos = ClimbFrom;
	Pos.Z = FMath::Lerp(ClimbFrom.Z, ClimbTo.Z, FMath::InterpEaseOut(0.f, 1.f, Up, 2.f));
	Pos.X = FMath::Lerp(ClimbFrom.X, ClimbTo.X, FMath::InterpEaseInOut(0.f, 1.f, Fwd, 2.f));
	Pos.Y = FMath::Lerp(ClimbFrom.Y, ClimbTo.Y, Fwd);
	SetActorLocation(Pos, false);

	if (T >= 1.f)
	{
		ClimbElapsed = -1.f;
	}
}

void AFighterBase::BeginLedgeClimb(const FVector& Ledge, float Duration)
{
	ClimbFrom = GetActorLocation();
	ClimbTo = Ledge;
	ClimbDuration = FMath::Max(0.05f, Duration);
	ClimbElapsed = 0.f;
}

void AFighterBase::EndLedgeClimb(const FVector& Ledge)
{
	ClimbElapsed = -1.f;
	SetActorLocation(Ledge, false);
}

void AFighterBase::FaceNearestOpponent()
{
	TArray<AFighterBase*> Targets;
	GatherOpponents(Targets);

	const FVector Origin = GetActorLocation();
	float Best = TNumericLimits<float>::Max();
	const AFighterBase* Nearest = nullptr;
	for (const AFighterBase* T : Targets)
	{
		if (!IsValid(T) || !T->IsAlive())
		{
			continue;
		}
		// Depth counts double: the fighter two metres away in front is a
		// better guess at the intended target than one beside you in Y.
		const FVector D = T->GetActorLocation() - Origin;
		const float Score = FMath::Abs(D.X) + FMath::Abs(D.Y) * 2.f;
		if (Score < Best)
		{
			Best = Score;
			Nearest = T;
		}
	}
	if (Nearest)
	{
		FaceTowards(Nearest->GetActorLocation());
	}
}

void AFighterBase::GatherOpponents(TArray<AFighterBase*>& OutTargets) const
{
	GatherTargets(OutTargets);
}

AFighterBase* AFighterBase::NearestOpponent(float* OutDistance) const
{
	TArray<AFighterBase*> Targets;
	GatherOpponents(Targets);

	const FVector Origin = GetActorLocation();
	float Best = TNumericLimits<float>::Max();
	AFighterBase* Nearest = nullptr;
	for (AFighterBase* T : Targets)
	{
		if (!IsValid(T) || !T->IsAlive())
		{
			continue;
		}
		// Flat: a fight is on the ground, and no direction is "in front".
		const float D = static_cast<float>(FVector::Dist2D(T->GetActorLocation(), Origin));
		if (D < Best)
		{
			Best = D;
			Nearest = T;
		}
	}
	if (Nearest && OutDistance)
	{
		*OutDistance = Best;
	}
	return Nearest;
}

float AFighterBase::GetRunSpeed() const
{
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	return Move ? Move->MaxWalkSpeed : 0.f;
}

float AFighterBase::SteerFree(const FVector& Wish, bool bPushed, float DeltaSeconds)
{
	SaudSteer::FFreeIn In;
	In.Dt = DeltaSeconds;
	In.FacingYaw = SaudSteer::YawOf(Facing);
	In.Wish = FVector(Wish.X, Wish.Y, 0.f);
	In.bPushed = bPushed;
	In.Speed = static_cast<float>(GetVelocity().Size2D());
	In.RunSpeed = GetRunSpeed();
	const SaudSteer::FFreeOut Out = SaudSteer::StepFree(LocoTurn, In);
	FaceYaw(Out.FacingYaw);
	return Out.MoveShare;
}

void AFighterBase::FaceYaw(float YawDeg)
{
	if (FMath::Abs(SaudSteer::Wrap180(YawDeg - SaudSteer::YawOf(Facing))) < 1e-3f)
	{
		return;
	}
	Facing = SaudSteer::DirOf(YawDeg);
	SetActorRotation(FRotator(0.f, YawDeg, 0.f));
}

void AFighterBase::SpendStamina(float Amount)
{
	if (Attributes)
	{
		Attributes->SetStamina(FMath::Max(0.f, Attributes->GetStamina() - Amount));
	}
	Stamina = FMath::Max(0.f, Stamina - Amount);
}

FVector AFighterBase::GetIntendedMoveDirection() const
{
	// Whatever the body is already doing. The player overrides this with the
	// stick, which is what makes a dash go where the player is pointing
	// rather than where the character happens to be drifting.
	const FVector Vel = GetVelocity();
	const FVector Flat(Vel.X, Vel.Y, 0.f);
	return Flat.IsNearlyZero() ? Facing : Flat.GetSafeNormal();
}

void AFighterBase::ReceiveKnockback(const FVector& Impulse, bool bKnockdown)
{
	if (!IsAlive())
	{
		return;
	}
	LaunchCharacter(Impulse, true, false);
	bSwingFired = true;		// whatever was being thrown is over
	bLastHitHeavy = bKnockdown;
	LastHitAttack = NAME_None;
	bParriedReel = false;
	VictoryRemaining = 0.f;
	GetUpRemaining = 0.f;
	++MotionSerial;

	// The attacker rolled the knockdown already, with the victim's own chance
	// (SaudAttackAbility: a boss who resists takes BossKnockdownChance).
	if (bKnockdown)
	{
		State = EFighterState::Down;
		DownRemaining = 0.85f;
		if (AbilitySystem)
		{
			// The tag is what stops everything else: no ability activates
			// through State.Downed, so being on the floor needs no other code.
			AbilitySystem->AddLooseGameplayTag(SaudTags::State_Downed);
			AbilitySystem->SendCombatEvent(SaudTags::Event_Knockdown, nullptr, 0.f);
		}
		OnKnockedDown();
	}
	else
	{
		State = EFighterState::Hit;
		HitStunRemaining = 0.22f;
		if (AbilitySystem)
		{
			AbilitySystem->AddLooseGameplayTag(SaudTags::State_HitStun);
		}
	}
}

void AFighterBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	TickTimers(DeltaSeconds);
	Tick_Climb(DeltaSeconds);

	// Free or fighting, held through its band (SaudSteer::FreeHeld), from
	// the nearest living opponent, flat; and the turn's clock. A strike, a
	// blow, a fall or a dash takes over from a turn clip.
	float Nearest = TNumericLimits<float>::Max();
	NearestOpponent(&Nearest);
	bMovingFree = SaudSteer::FreeHeld(Nearest, bMovingFree);
	if (IsBusy() || State == EFighterState::Dash)
	{
		SaudSteer::CancelTurn(LocoTurn);
	}
	else
	{
		SaudSteer::TickTurn(LocoTurn, DeltaSeconds);
	}

	// The tags mirror the timers: whatever put one on, running out takes it
	// off, so nothing can be left permanently stunned by a cancelled hit.
	if (AbilitySystem)
	{
		if (HitStunRemaining <= 0.f) { AbilitySystem->RemoveLooseGameplayTag(SaudTags::State_HitStun); }
		if (DownRemaining <= 0.f)    { AbilitySystem->RemoveLooseGameplayTag(SaudTags::State_Downed); }
	}

	if (State == EFighterState::Attack)
	{
		TickAttack(DeltaSeconds);
	}

	// Blocking drains stamina; everything else refills it.
	const float Regen = bBlocking ? -13.f : SaudGameplay::StaminaRegenPerSecond;
	Stamina = FMath::Clamp(Stamina + Regen * DeltaSeconds, 0.f, MaxStamina);

	// The white flash of a clean hit. A material without HitFlash ignores it.
	FlashRemaining = FMath::Max(0.f, FlashRemaining - DeltaSeconds);
	const float Flash = SaudFeel::FlashAmount(FlashRemaining);
	if (Flash != FlashShown)
	{
		FlashShown = Flash;
		if (USkeletalMeshComponent* Body = GetMesh())
		{
			Body->SetScalarParameterValueOnMaterials(TEXT("HitFlash"), Flash);
		}
	}
}

void AFighterBase::TickTimers(float DeltaSeconds)
{
	InvulnerableRemaining = FMath::Max(0.f, InvulnerableRemaining - DeltaSeconds);
	ParryWindowRemaining  = FMath::Max(0.f, ParryWindowRemaining  - DeltaSeconds);
	GetUpRemaining        = FMath::Max(0.f, GetUpRemaining        - DeltaSeconds);
	VictoryRemaining      = FMath::Max(0.f, VictoryRemaining      - DeltaSeconds);
	// His guard's give and his parry show while he stands or walks. Anything
	// else he does -- a strike, a dash, a blow taken -- ends them, so neither
	// is still running when that is over.
	if (State == EFighterState::Idle || State == EFighterState::Walk || State == EFighterState::Block)
	{
		BlockGiveRemaining = FMath::Max(0.f, BlockGiveRemaining - DeltaSeconds);
		ParryShowRemaining = FMath::Max(0.f, ParryShowRemaining - DeltaSeconds);
	}
	else
	{
		BlockGiveRemaining = 0.f;
		ParryShowRemaining = 0.f;
	}

	if (State == EFighterState::Hit)
	{
		HitStunRemaining -= DeltaSeconds;
		if (HitStunRemaining <= 0.f)
		{
			State = EFighterState::Idle;
		}
	}
	else if (State == EFighterState::Down)
	{
		DownRemaining -= DeltaSeconds;
		if (DownRemaining <= 0.f)
		{
			if (Health <= 0.f)
			{
				OnDeath();
			}
			else
			{
				State = EFighterState::Idle;
				InvulnerableRemaining = 0.6f;	// brief mercy on getting up
				GetUpRemaining = SaudFeel::GetUpSeconds;
			}
		}
	}
}

bool AFighterBase::IsBusy() const
{
	return State == EFighterState::Attack
		|| State == EFighterState::Hit
		|| State == EFighterState::Down
		|| State == EFighterState::Dead;
}

const FAttackDef* AFighterBase::FindAttack(FName Row) const
{
	if (!AttackTable || Row.IsNone())
	{
		return nullptr;
	}
	static const FString Context(TEXT("AFighterBase::FindAttack"));
	return AttackTable->FindRow<FAttackDef>(Row, Context, /*bWarnIfMissing*/ false);
}

bool AFighterBase::StartAttack(FName AttackRow)
{
	if (IsBusy() || State == EFighterState::Dash)
	{
		return false;
	}

	const FAttackDef* Attack = FindAttack(AttackRow);
	if (!Attack)
	{
		UE_LOG(LogTemp, Warning, TEXT("[Saud] Unknown attack row '%s'"), *AttackRow.ToString());
		return false;
	}

	if (Stamina < Attack->StaminaCost)
	{
		OnStaminaRefused();
		return false;
	}
	Stamina -= Attack->StaminaCost;

	CurrentAttackRow = AttackRow;
	VictoryRemaining = 0.f;
	CurrentAttack    = Attack;
	AttackElapsed    = 0.f;
	bAttackHitFired  = false;
	bBlocking        = false;
	HitThisSwing.Reset();
	State = EFighterState::Attack;
	++MotionSerial;

	// The swing is heard before it lands; whether it lands is the next sound.
	// The clip is not started here: its swish sits some way into the file,
	// so it is scheduled to begin that much before the first active frame
	// and peaks on it. A lead longer than the startup starts at once and
	// lands late by the difference, which the table is cut to avoid.
	SwingCue = Attack->bHeavy ? TEXT("Whoosh_Heavy") : TEXT("Whoosh_Light");
	USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this);
	SwingAt = FMath::Max(0.f, Attack->Startup - (Audio ? Audio->GetLead(SwingCue) : 0.f));
	bSwingFired = false;
	if (SwingAt <= 0.f)
	{
		FireSwingCue();
	}
	OnAttackStarted(*Attack);
	BP_OnAttackStarted(AttackRow);
	return true;
}

void AFighterBase::FireSwingCue()
{
	if (bSwingFired)
	{
		return;
	}
	bSwingFired = true;
	if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this))
	{
		Audio->Play(SwingCue, this);
	}
}

void AFighterBase::TickAttack(float DeltaSeconds)
{
	if (!CurrentAttack)
	{
		State = EFighterState::Idle;
		return;
	}

	const float Before = AttackElapsed;
	AttackElapsed += DeltaSeconds;
	if (!bSwingFired && AttackElapsed >= SwingAt)
	{
		FireSwingCue();
	}

	const float ActiveStart = CurrentAttack->Startup;
	const float ActiveEnd   = CurrentAttack->Startup + CurrentAttack->Active;

	// On a slow or stuttering frame the clock can step clean over the window;
	// that frame still gets its look, or the blow would never land.
	if (SaudArena::SwingLive(Before, AttackElapsed, ActiveStart, ActiveEnd))
	{
		// Step into the strike, the way a fighter closes distance on a committed blow.
		const float Lunge = CurrentAttack->bHeavy ? 165.f : 120.f;
		AddMovementInput(Facing, Lunge * DeltaSeconds, /*bForce*/ true);

		if (!bAttackHitFired || CurrentAttack->bMultiHit)
		{
			ResolveAttackHits(*CurrentAttack);
			// A parry takes the swing away: the victim's ReceiveHit nulls this
			// attacker's CurrentAttack and puts him in Hit. Nothing left to
			// advance, and the Hit it set must stand.
			if (!CurrentAttack)
			{
				return;
			}
		}
	}

	if (AttackElapsed >= CurrentAttack->TotalTime())
	{
		CurrentAttack    = nullptr;
		CurrentAttackRow = NAME_None;
		State            = EFighterState::Idle;
	}
}

void AFighterBase::GatherTargets(TArray<AFighterBase*>& OutTargets) const
{
	// Base behaviour: everyone else in the level. Subclasses narrow this to
	// their opposing side so friendly fire never happens.
	if (const UWorld* World = GetWorld())
	{
		for (TActorIterator<AFighterBase> It(World); It; ++It)
		{
			if (*It != this && It->IsAlive())
			{
				OutTargets.Add(*It);
			}
		}
	}
}

void AFighterBase::ResolveAttackHits(const FAttackDef& Attack)
{
	TArray<AFighterBase*> Targets;
	GatherTargets(Targets);

	const FVector Origin = GetActorLocation();

	for (AFighterBase* Target : Targets)
	{
		if (!IsValid(Target) || !Target->IsAlive())
		{
			continue;
		}
		if (Target->State == EFighterState::Down || Target->InvulnerableRemaining > 0.f)
		{
			continue;
		}
		if (HitThisSwing.Contains(Target))
		{
			continue;
		}

		// Forward along the facing, within reach, inside the band either side
		// of that line. Same two numbers the strip used, taken along and
		// across a vector instead of along X and Y.
		if (!SaudArena::InHitbox(Origin, Facing, Target->GetActorLocation(),
		                          Attack.Reach + GetAttackReachBonus(Attack), Attack.DepthTolerance))
		{
			continue;
		}

		HitThisSwing.Add(Target);
		bAttackHitFired = true;

		const FHitResultData Hit = Target->ReceiveHit(this, Attack);
		OnHitLanded(Target, Hit);

		if (!Attack.bMultiHit)
		{
			return;
		}
	}
}

float AFighterBase::GetOutgoingDamageMultiplier(const FAttackDef& Attack) const
{
	return PowerMultiplier;
}

FHitResultData AFighterBase::ReceiveHit(AFighterBase* Attacker, const FAttackDef& Attack)
{
	FHitResultData Result;
	Result.ImpactPoint = GetActorLocation() + FVector(0.f, 0.f, 60.f);

	if (!IsAlive() || InvulnerableRemaining > 0.f || !IsValid(Attacker))
	{
		return Result;
	}

	// A guard only counts if it is facing the blow. The front hemisphere,
	// not a sign: a guard must not cover your back.
	const FVector ToAttacker = Attacker->GetActorLocation() - GetActorLocation();
	const bool bFacingAttacker = SaudArena::Covers(Facing, ToAttacker);
	const bool bGuarding = bBlocking && bFacingAttacker && State != EFighterState::Attack;

	// Where on him it lands, and which way it is going there: his chin, his
	// ribs, the front of his guard (2026-12-23; it was 60 cm over his middle
	// for every blow).
	Result.ImpactPoint = SaudMark::Contact(this, Attacker, bGuarding);
	Result.ImpactDir = SaudMark::Way(Attacker);

	// Perfect parry: the guard went up inside the window before the blow landed.
	if (bGuarding && ParryWindowRemaining > 0.f && Attacker->State == EFighterState::Attack)
	{
		ParryWindowRemaining  = 0.f;
		InvulnerableRemaining = 0.30f;
		Stamina = FMath::Min(MaxStamina, Stamina + 18.f);
		// the parry itself, on him (A_Saud_Parry): from its first frame
		ParryShowRemaining = SaudFeel::ParrySeconds;
		BlockGiveRemaining = 0.f;
		++MotionSerial;

		// The attacker eats the stagger — that is the whole reward for reading it.
		Attacker->State            = EFighterState::Hit;
		Attacker->HitStunRemaining = 0.46f;
		Attacker->CurrentAttack    = nullptr;
		Attacker->LaunchCharacter(Facing * 260.f, true, false);
		// A parry's stagger is longer than either hit clip, and it is not a
		// blow taken: his own clip (A_<Set>_Parried, SaudFeel::ParriedSeconds
		// long). A set without one plays its heavy hit, the nearer of the two.
		Attacker->bLastHitHeavy    = true;
		Attacker->LastHitAttack    = NAME_None;
		Attacker->bParriedReel     = true;
		++Attacker->MotionSerial;

		Result.bParried = true;
		if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this)) { Audio->Play(TEXT("Parry"), this); }
		if (USaudFeelSubsystem* Feel = USaudFeelSubsystem::Get(this)) { Feel->OnBlow(this, Attacker, Result, Attack.bHeavy); }
		BP_OnHitReceived(Result);
		return Result;
	}

	float Damage = Attack.Damage * Attacker->GetOutgoingDamageMultiplier(Attack);
	Damage *= FMath::FRandRange(0.92f, 1.10f);
	if (bGuarding)
	{
		Damage *= SaudGameplay::BlockDamageMultiplier;
	}
	Damage = FMath::Max(1.f, FMath::RoundToFloat(Damage));

	Result.Damage   = Damage;
	Result.bBlocked = bGuarding;

	// The push is the row's, plus what the attacker's swing carries (a
	// burning HAWK FIST punch pushes harder), blocked or clean.
	const float Knockback = SaudBrain::PushTaken(Attack.Knockback + Attacker->GetAttackKnockbackBonus(Attack),
	                                             GetPushScale());

	if (bGuarding)
	{
		Stamina = FMath::Max(0.f, Stamina - SaudGameplay::BlockStaminaCost * GetBlockCostMultiplier(false));
		LaunchCharacter(Attacker->GetFacing() * (Knockback * SaudGameplay::BlockPushShare * GetBlockCostMultiplier(true)),
		                true, false);
		// His guard gives under it and comes back (A_<Set>_Block_Hit_Light /
		// _Heavy): a second blow on the guard starts the give again. Only
		// where his Block is what shows -- a dash's clip is not started over.
		if (State == EFighterState::Idle || State == EFighterState::Walk || State == EFighterState::Block)
		{
			BlockGiveRemaining = SaudFeel::BlockGiveSeconds(Attack.bHeavy);
			bBlockGiveHeavy = Attack.bHeavy;
			++MotionSerial;
		}
		if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this)) { Audio->Play(TEXT("Block"), this); }
		if (USaudFeelSubsystem* Feel = USaudFeelSubsystem::Get(this)) { Feel->OnBlow(this, Attacker, Result, Attack.bHeavy); }
		OnDamaged.Broadcast(Health, Result);
		BP_OnHitReceived(Result);
		return Result;
	}

	Health = FMath::Max(0.f, Health - Damage);
	State  = EFighterState::Hit;
	HitStunRemaining = Attack.bHeavy ? 0.34f : 0.22f;
	CurrentAttack = nullptr;
	bSwingFired = true;		// the swing this blow interrupted never happened
	LaunchCharacter(Attacker->GetFacing() * Knockback, true, false);
	bLastHitHeavy = Attack.bHeavy;
	LastHitAttack = Attacker->GetCurrentAttackRow();
	bParriedReel = false;
	VictoryRemaining = 0.f;
	GetUpRemaining = 0.f;
	FlashRemaining = SaudFeel::FlashSeconds;
	++MotionSerial;

	// Knockdown: always on a killing blow, sometimes on a heavy one, always on
	// the finisher. Bosses shrug most of them off so they cannot be stunlocked.
	const float KnockdownChance = bResistsKnockdown ? BossKnockdownChance : 0.45f;
	const bool bKnockdown = Health <= 0.f
		|| Attack.bMultiHit
		|| (Attack.bHeavy && FMath::FRand() < KnockdownChance);

	if (bKnockdown)
	{
		State = EFighterState::Down;
		DownRemaining = Health <= 0.f ? 1.05f : 0.85f;
		Result.bKnockdown = true;
		OnKnockedDown();
	}

	// Knockdown, heavy or light -- one sound per blow, and the one that puts a
	// fighter down is its own so the player can hear the difference.
	if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this))
	{
		Audio->Play(bKnockdown ? FName(TEXT("Hit_Knockdown")) : Attacker->GetHitSound(Attack), this);
	}
	if (USaudFeelSubsystem* Feel = USaudFeelSubsystem::Get(this)) { Feel->OnBlow(this, Attacker, Result, Attack.bHeavy); }
	OnDamaged.Broadcast(Health, Result);
	BP_OnHitReceived(Result);
	return Result;
}

void AFighterBase::PlayFootstep()
{
	if (!IsAlive())
	{
		return;
	}
	if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this)) { Audio->Play(TEXT("Footstep"), this); }
}

void AFighterBase::FaceTowards(const FVector& WorldLocation)
{
	// Any direction, not one of two. Somewhere too close to turn towards
	// leaves the facing alone rather than snapping it to a default.
	const FVector Wanted = SaudArena::Direction(GetActorLocation(), WorldLocation, Facing);
	if (FVector::DotProduct(Wanted, Facing) > 0.99995f)
	{
		return;
	}
	Facing = Wanted;
	SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(Facing.Y, Facing.X)), 0.f));
}

void AFighterBase::Celebrate()
{
	if (!IsAlive())
	{
		return;
	}
	// set even mid-swing: the clip picker shows it once he stands free. The
	// serial moves only for a man standing free, to start a win already
	// showing again; a swing, a reel or a dash in progress is not restarted.
	VictoryRemaining = SaudFeel::VictorySeconds;
	if (!IsBusy() && State != EFighterState::Dash)
	{
		++MotionSerial;
	}
}

void AFighterBase::OnDeath()
{
	State = EFighterState::Dead;
	SetActorEnableCollision(false);
	if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this)) { Audio->Play(TEXT("KO"), this); }
	OnDefeated.Broadcast(this);
	BP_OnDefeated();
}
