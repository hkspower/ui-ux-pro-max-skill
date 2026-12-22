#include "Combat/FightStyleComponent.h"
#include "Combat/SaudArena.h"
#include "Combat/SaudBrain.h"

#include "Combat/EnemyFighter.h"
#include "Combat/FighterBase.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "World/WaveDirector.h"

UFightStyleComponent::UFightStyleComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickInterval = 0.f;
	// Before the mesh poses: FaceTowards below must land before the body's
	// lag is measured, and a component left in TG_DuringPhysics would drag
	// the mesh it is a prerequisite of out of TG_PrePhysics.
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

AFighterBase* UFightStyleComponent::GetFighter() const
{
	return Cast<AFighterBase>(GetOwner());
}

void UFightStyleComponent::BeginPlay()
{
	Super::BeginPlay();

	// Eating a hit is a reaction, and the fighter already announces it. No
	// need for anything to call in here.
	if (AFighterBase* Fighter = GetFighter())
	{
		Fighter->OnDamaged.AddDynamic(this, &UFightStyleComponent::HandleDamaged);
		// the mesh poses after this has turned him (FaceTowards in TickComponent)
		if (USkeletalMeshComponent* Body = Fighter->GetMesh())
		{
			Body->AddTickPrerequisiteComponent(this);
		}
	}
	CircleDirection = FMath::RandBool() ? 1.f : -1.f;
	// Stagger the first swing across a wave so five enemies do not all throw
	// on the same frame they spawned.
	AttackCooldown = FMath::FRandRange(0.15f, 0.8f);
}

void UFightStyleComponent::TickComponent(float DeltaTime, ELevelTick TickType,
	FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	AFighterBase* Fighter = GetFighter();
	if (!IsDriving() || !Fighter || !Fighter->IsAlive())
	{
		return;
	}

	AttackCooldown = FMath::Max(0.f, AttackCooldown - DeltaTime);
	ResetRemaining = FMath::Max(0.f, ResetRemaining - DeltaTime);
	AfterRemaining = FMath::Max(0.f, AfterRemaining - DeltaTime);
	ComboHold      = FMath::Max(0.f, ComboHold      - DeltaTime);
	AcquireTimer   = FMath::Max(0.f, AcquireTimer   - DeltaTime);
	SlipRemaining  = FMath::Max(0.f, SlipRemaining  - DeltaTime);

	// Runs even while busy: a swing ends during the busy window, and whether
	// it landed is decided there.
	TickSwingResult();

	if (!Opponent.IsValid() || !Opponent->IsAlive() || AcquireTimer <= 0.f)
	{
		AcquireOpponent();
	}
	if (!Opponent.IsValid())
	{
		return;
	}

	// Mid-swing, stunned or on the floor: not making decisions. Ticking a
	// style through those states is how AI queues three strikes into a
	// knockdown and throws them all on standing up.
	// A boss who is getting up makes no decision either. The browser holds
	// him 0.3-0.8 s after the floor (index.html:3708); GetUpRemaining is that
	// wait here (0.6 s), so he cannot strike the moment he is standing. Only
	// bosses take the wait, so the street men keep their own pace.
	const AEnemyFighter* Enemy = Cast<AEnemyFighter>(Fighter);
	const bool bBossGettingUp = Enemy && Enemy->bIsBoss && Fighter->GetUpRemaining > 0.f;
	if (Fighter->IsBusy() || bBossGettingUp)
	{
		return;
	}

	const FVector Self = Fighter->GetActorLocation();
	const FVector Them = Opponent->GetActorLocation();
	const FVector To = Them - Self;
	// Flat, between centres. It was |To.X| until 2026-09-24 -- the strip's
	// own measure, which put a man standing due north of the player at
	// distance zero, in the Close band, throwing knees at nobody.
	const float Distance = SaudArena::Flat(To);

	Band = Style->BandFor(Distance);
	// Fighting, he faces his man. Free -- far from him, past
	// SaudSteer::FreeBeyondCm -- he turns toward where his feet take him
	// instead, at a rate (TickFootwork, AFighterBase::SteerFree); a turn
	// clip already playing is let finish the same way.
	const bool bSteerFree = Fighter->IsMovingFree() || Fighter->GetLocoTurn() != SaudSteer::ETurn::None;
	if (!bSteerFree)
	{
		Fighter->FaceTowards(Them);
	}

	TickRead(DeltaTime, To, Distance);
	TickDefence(DeltaTime, Distance);
	TickOffence();
	TickFootwork(DeltaTime, To, Distance);
}

void UFightStyleComponent::AddStrike(const FStyleStrike& Strike)
{
	if (Strike.AttackRow.IsNone())
	{
		return;
	}
	for (const FStyleStrike& S : ExtraStrikes)
	{
		if (S.AttackRow == Strike.AttackRow)
		{
			return;
		}
	}
	ExtraStrikes.Add(Strike);
}

void UFightStyleComponent::AcquireOpponent()
{
	AcquireTimer = 0.5f;

	AFighterBase* Fighter = GetFighter();
	if (!Fighter)
	{
		return;
	}
	TArray<AFighterBase*> Targets;
	Fighter->GatherOpponents(Targets);

	const FVector Origin = Fighter->GetActorLocation();
	float Best = TNumericLimits<float>::Max();
	AFighterBase* Nearest = nullptr;
	for (AFighterBase* T : Targets)
	{
		if (!IsValid(T) || !T->IsAlive())
		{
			continue;
		}
		// The nearest, flat. It scored |X| + 2|Y| -- depth counting double,
		// which was a corridor's idea of "in front".
		const float Score = SaudArena::Flat(T->GetActorLocation() - Origin);
		if (Score < Best)
		{
			Best = Score;
			Nearest = T;
		}
	}
	Opponent = Nearest;
}

/**
 * The read.
 *
 * Everything this can see of him is public on the fighter -- state, guard,
 * facing, the attack he is in and how far into it -- and SaudBrain::Read
 * turns it into one intent. The rolls it decides on are the defence roll
 * the browser's guard already used and an offence roll beside it, both
 * re-rolled a few times a second in TickDefence, so a decision holds for
 * a beat instead of flickering.
 */
void UFightStyleComponent::TickRead(float DeltaTime, const FVector& To, float Distance)
{
	AFighterBase* Fighter = GetFighter();
	if (!Fighter || !Opponent.IsValid())
	{
		Intent = SaudBrain::EIntent::Free;
		return;
	}
	const AFighterBase* Him = Opponent.Get();
	const FVector Self = Fighter->GetActorLocation();
	const FVector HimToMe = -To;

	SaudBrain::FSeen S;
	S.State = static_cast<int>(Him->State);
	S.bBlocking = Him->bBlocking;
	S.bFacingMe = SaudArena::Covers(Him->GetFacing(), HimToMe);
	S.Distance = Distance;
	if (Him->State == EFighterState::Attack)
	{
		if (const FAttackDef* A = Him->GetCurrentAttack())
		{
			S.bAttacking = true;
			S.Elapsed = Him->GetAttackElapsed();
			S.Startup = A->Startup;
			S.Active = A->Active;
			S.Recovery = A->Recovery;
			S.bInHisLine = SaudArena::InHitbox(Him->GetActorLocation(), Him->GetFacing(), Self,
			                                   A->Reach, A->DepthTolerance);
			S.HisReach = A->Reach;
			S.HisLateral = A->DepthTolerance;
			SaudArena::AlongAcross(Him->GetActorLocation(), Him->GetFacing(), Self, S.MyForward, S.MyAcross);
		}
	}
	if (!S.bAttacking)
	{
		bSlippedThisSwing = false;      // his next swing may be stepped off again
	}
	if (Him->State != EFighterState::Hit)
	{
		bPressedThisStun = false;       // his next stun may be pressed again
	}

	// The quickest thing legal from here, and its reach: what a window is
	// measured against.
	FastestRow = NAME_None;
	FastestStartup = 0.f;
	FastestReach = 0.f;
	FastestOpens = 0.f;
	bool bCanReach = false;
	auto Consider = [&](const FStyleStrike& K)
	{
		if (K.AttackRow.IsNone() || K.Weight <= 0.f || !K.Bands.Contains(Band))
		{
			return;
		}
		const FAttackDef* Def = Fighter->GetAttackDef(K.AttackRow);
		if (!Def)
		{
			return;
		}
		if (!bCanReach || Def->Startup < FastestStartup)
		{
			FastestRow = K.AttackRow;
			FastestStartup = Def->Startup;
			FastestReach = Def->Reach;
			FastestOpens = K.OpensCombination;
		}
		bCanReach = true;
	};
	for (const FStyleStrike& K : Style->Strikes) { Consider(K); }
	for (const FStyleStrike& K : ExtraStrikes)   { Consider(K); }

	SaudBrain::FReadDials Dials;
	Dials.ReactionSeconds = Style->ReactionSeconds;
	Dials.GuardChance = Style->GuardChance;
	Dials.SlipShare = Style->SlipShare;
	Dials.PunishChance = Style->PunishChance;
	Dials.GuardRespect = Style->GuardRespect;
	const UCharacterMovementComponent* Move = Fighter->GetCharacterMovement();
	Dials.MySpeed = Move ? Move->MaxWalkSpeed : 300.f;

	Intent = SaudBrain::Read(S, Dials, GuardRoll, OffenceRoll, FastestStartup, FastestReach, bCanReach, BlockedInARow);

	// A slip is one step, once per swing of his; after it the read falls
	// back to the guard, which is what the roll would have given anyway.
	if (Intent == SaudBrain::EIntent::Slip)
	{
		if (bSlippedThisSwing)
		{
			Intent = SaudBrain::EIntent::Guard;
		}
		else
		{
			bSlippedThisSwing = true;
			SlipRemaining = SaudBrain::SlipSeconds;
			SlipDirection = SaudBrain::SlipDirection(Him->GetFacing(), HimToMe, SaudBrain::SlipWay(S, Dials.MySpeed));
		}
	}

	// A press is one strike per stun of his, the way a slip is one per
	// swing: the second would land inside the stun the first one caused,
	// and a man who can neither block nor dash in hitstun would never get
	// out. After the one, the style's own rhythm -- the browser's e.cd.
	if (Intent == SaudBrain::EIntent::Press && bPressedThisStun)
	{
		Intent = SaudBrain::EIntent::Free;
	}

	// A flank, once begun, is held past his shoulder line: the read says
	// Flank only while his guard covers me (90 degrees), and letting go
	// there would steer me back under it next frame.
	if (Intent == SaudBrain::EIntent::Flank)
	{
		bFlankHold = true;
	}
	else if (bFlankHold)
	{
		const float Now = FMath::Abs(SaudBrain::BearingOf(Him->GetActorLocation(), Him->GetFacing(), Self));
		if (Intent == SaudBrain::EIntent::Free && Him->bBlocking && Now < SaudBrain::FlankReleaseDegrees)
		{
			Intent = SaudBrain::EIntent::Flank;
		}
		else
		{
			bFlankHold = false;
		}
	}
}

/**
 * Footwork.
 *
 * Layered: hold the style's distance, circle rather than walk straight in,
 * bounce in and out if the style bounces -- and, in a crowd, steer to the
 * place the director gave this one round the player, step off a teammate's
 * line, and go round a guard the read says to go round. A slip in progress
 * is the whole of the footwork for its 0.2 s.
 */
void UFightStyleComponent::TickFootwork(float DeltaTime, const FVector& To, float Distance)
{
	AFighterBase* Fighter = GetFighter();
	if (!Fighter)
	{
		return;
	}
	// Committed to a swing -- TickOffence may have started one a moment ago
	// in this same frame. Feet stay where they are: sliding during startup is
	// the single most common thing that makes a fight look weightless, and
	// walking here would also stamp Walk over the attack state.
	if (Fighter->State == EFighterState::Attack)
	{
		return;
	}

	// Stepping off his line: nothing else moves the feet until it is done.
	if (SlipRemaining > 0.f && !SlipDirection.IsNearlyZero())
	{
		Fighter->AddMovementInput(SlipDirection, 1.f);
		Fighter->State = EFighterState::Walk;
		return;
	}

	// Towards the opponent, and across that line. On the strip these were
	// the sign of X and the world's Y — footwork that only worked because
	// every fight happened along one axis.
	const FVector Towards = SaudArena::Direction(FVector::ZeroVector, To,
	                                              Fighter->GetFacing());
	const FVector Across(-Towards.Y, Towards.X, 0.f);

	// 1. The distance it wants right now.
	float Wanted = Style->PreferredRange;
	if (ResetRemaining > 0.f && Style->ResetDistance > 0.f)
	{
		Wanted = Style->ResetDistance;			// backing off after committing
	}
	// After a combination of his own: stay in close, step out, or stand
	// where he threw it (the style's After; SaudBrain holds the rules).
	const SaudBrain::EAfter After = static_cast<SaudBrain::EAfter>(Style->After);
	const bool bAfter = AfterRemaining > 0.f && Style->Combinations.Num() > 0;
	if (bAfter)
	{
		if (!SaudBrain::AfterMoves(After))
		{
			Fighter->State = EFighterState::Idle;	// planted: the feet are down
			return;
		}
		Wanted = SaudBrain::AfterWanted(After, Style->PreferredRange, Style->ResetDistance, AfterDistance);
	}
	if (Style->BounceRate > 0.f && !bAfter)
	{
		BouncePhase += DeltaTime * Style->BounceRate * 2.f * PI;
		Wanted += FMath::Sin(BouncePhase) * Style->BounceAmplitude;
	}
	// Waiting him out -- his dash, his knockdown -- is done a step further
	// back than the fighting distance, out of the swing he stands up into.
	if (Intent == SaudBrain::EIntent::Wait)
	{
		Wanted *= 1.35f;
	}
	const AEnemyFighter* Enemy = Cast<AEnemyFighter>(Fighter);
	if (Enemy && Enemy->bHasCrowdRole)
	{
		Wanted += Enemy->CrowdRoleLane;
	}

	// 2. Close or back off, scaled by how much this style cares. A pressure
	//    fighter barely corrects; a range fighter corrects constantly.
	const float Error = Distance - Wanted;
	const float Urgency = FMath::Lerp(0.35f, 1.f, Style->RangeDiscipline);
	float Forward = 0.f;
	if (FMath::Abs(Error) > 18.f)
	{
		Forward = FMath::Clamp(Error / 120.f, -1.f, 1.f) * Urgency;
	}

	// 3. Circling: around him, at whatever angle the two of them are at.
	CircleTimer -= DeltaTime;
	if (CircleTimer <= 0.f)
	{
		CircleTimer = Style->CircleSwitchTime * FMath::FRandRange(0.6f, 1.5f);
		CircleDirection = FMath::RandBool() ? 1.f : -1.f;
	}
	// Circling is around him now, not along a depth band. On the strip there
	// was a line to get back onto and two walls to avoid; in the open the
	// only thing to stay off is the other fighters, which the enemy's own
	// approach handles, so this is the tendency and nothing else.
	float Sideways = Style->CircleTendency * CircleDirection;

	// 4. The crowd, and the guard. A role is a bearing off HIS facing; the
	//    steer is how hard to go round him to reach it, and RoundHim is
	//    which way round raises the bearing. A guard facing this fighter
	//    wants the same thing with the bearing at his back, harder.
	const FVector Self = Fighter->GetActorLocation();
	const FVector Them = Self + To;
	const FVector Round = SaudBrain::RoundHim(Them, Self);
	float RoundStep = 0.f;
	if (Intent == SaudBrain::EIntent::Flank && Opponent.IsValid())
	{
		const float Now = SaudBrain::BearingOf(Them, Opponent->GetFacing(), Self);
		// The nearer side of his back, so the way round is the short one.
		RoundStep = SaudBrain::RoleSteer(Now, Now >= 0.f ? SaudBrain::FlankBearingDegrees : -SaudBrain::FlankBearingDegrees);
		Sideways = 0.f;
		bRoleSteering = false;
	}
	else if (Enemy && Enemy->bHasCrowdRole && Opponent.IsValid())
	{
		const float Now = SaudBrain::BearingOf(Them, Opponent->GetFacing(), Self);
		// With a memory: steering runs until well inside the band and does
		// not start again until well outside it, so the band's edge is not
		// a place a fighter twitches on.
		const float Steer = SaudBrain::RoleSteerHeld(Now, Enemy->CrowdRoleBearing, bRoleSteering);
		if (Steer != 0.f)
		{
			RoundStep = Steer * FMath::Max(0.45f, Style->CircleTendency);
			Sideways = 0.f;                 // the role's way round, not a coin's
		}
	}
	else
	{
		bRoleSteering = false;
	}

	// 5. A teammate on the line to him: step off it, this frame.
	FVector Clear = FVector::ZeroVector;
	if (Enemy)
	{
		for (TActorIterator<AEnemyFighter> It(GetWorld()); It; ++It)
		{
			const AEnemyFighter* Other = *It;
			if (Other == Enemy || !IsValid(Other) || !Other->IsAlive()) { continue; }
			if (SaudBrain::LineBlocked(Self, Them, Other->GetActorLocation(), SaudGameplay::CrowdLineWidth))
			{
				Clear = SaudBrain::ClearLineStep(Self, Them, Other->GetActorLocation());
				break;
			}
		}
	}

	// Guarding halves the pace, the way it does for a person.
	const float Scale = Fighter->bBlocking ? 0.45f : 1.f;
	// Summed into one call: two calls are two sweeps, and the second starts
	// where the first left off, which quietly makes a circling step faster
	// than a straight one.
	const FVector Step = Towards * Forward + Across * Sideways + Round * RoundStep + Clear * 0.8f;
	// Free, the body turns toward the step at the free rate (a turn on the
	// spot or a pivot holding his feet while its clip plays); fighting, he
	// already faces his man and this is a strafe.
	float Share = 1.f;
	if (Fighter->IsMovingFree() || Fighter->GetLocoTurn() != SaudSteer::ETurn::None)
	{
		Share = Fighter->SteerFree(Step.GetSafeNormal2D(), Step.SizeSquared2D() > SaudSteer::PushedSq, DeltaTime);
	}
	if (!Step.IsNearlyZero() && Share > 0.f)
	{
		Fighter->AddMovementInput(Step.GetSafeNormal2D(), FMath::Min(1.f, Step.Size2D()) * Scale * Share);
	}

	Fighter->State = Step.IsNearlyZero() ? EFighterState::Idle : EFighterState::Walk;
}

/**
 * Offence.
 *
 * Range decides what is available; the style's weights decide which of those.
 * If nothing is legal at this distance the fighter throws nothing and keeps
 * walking, which separates a boxer from a kickboxer far more than any damage
 * number does. The read overrides the rhythm: a window is taken at once
 * with the fastest thing that fits it, and a guard, a dash or a knockdown
 * is not swung at.
 */
void UFightStyleComponent::TickOffence()
{
	// A combination held up too long (a guard to go round, a man on the
	// floor) is not picked up again where it stopped. Its own clock, not
	// the interval's: a short interval in phase two ends before the third
	// blow of a combination is due.
	if (ComboPick >= 0 && ComboHold <= 0.f)
	{
		ComboPick = -1;
		ComboIndex = 0;
		AttackCooldown = FMath::Max(AttackCooldown, SaudBrain::MinRestSeconds);
	}
	switch (Intent)
	{
	case SaudBrain::EIntent::Guard:
	case SaudBrain::EIntent::Slip:
	case SaudBrain::EIntent::Wait:
	case SaudBrain::EIntent::Flank:
		return;                     // not the moment, or not from here
	default:
		break;
	}
	const bool bWindow = Intent == SaudBrain::EIntent::Punish || Intent == SaudBrain::EIntent::Press;
	// The blows of a combination follow one another: the interval is from
	// the start of one combination to the start of the next, not a wait
	// inside it.
	const bool bMidCombination = ComboPick >= 0 && Style->Combinations.IsValidIndex(ComboPick);
	if (!bWindow && !bMidCombination && (AttackCooldown > 0.f || Band == ERangeBand::Out))
	{
		return;
	}
	AFighterBase* Fighter = GetFighter();
	if (!Fighter || !Opponent.IsValid() || !Opponent->IsAlive())
	{
		return;
	}
	const float Distance = SaudArena::Flat(Opponent->GetActorLocation() - Fighter->GetActorLocation());
	// Not while the opponent is on the floor. Hitting someone down is both
	// unfair and, in a crowd, unreadable.
	if (Opponent->State == EFighterState::Down)
	{
		return;
	}

	// The crowd rule: only a couple may be swinging at once, the rest circle
	// -- and only from a place a swing can be thrown (the director's say).
	// Every strike asks, the follow-ups of a combination included: the
	// director drops a holder the moment he is not in Attack, so a token
	// does not survive the gap inside a combination, and a fighter that
	// lost his between strikes is checked again for a slot, a clear line
	// and the player's back. A current holder is answered at once.
	if (AEnemyFighter* Enemy = Cast<AEnemyFighter>(Fighter))
	{
		if (AWaveDirector* Director = AWaveDirector::Get(GetWorld()))
		{
			if (!Director->TryClaimAttackToken(Enemy))
			{
				ComboRemaining = 0;         // the rest of it is not ours to throw
				if (bMidCombination) { EndCombination(Distance); }
				return;
			}
		}
	}

	// His own combination: the next blow of it, in order. A blow that
	// cannot start (no stamina, a row he does not have) ends it.
	if (bMidCombination)
	{
		const FStyleCombination& Combination = Style->Combinations[ComboPick];
		FStyleStrike Next;
		Next.AttackRow = Combination.Blows.IsValidIndex(ComboIndex) ? Combination.Blows[ComboIndex] : NAME_None;
		if (TryThrow(Next))
		{
			++ComboIndex;
			ComboHold = SaudBrain::ComboHoldSeconds;
			if (ComboIndex >= Combination.Blows.Num()) { EndCombination(Distance); }
		}
		else
		{
			EndCombination(Distance);
		}
		return;
	}

	// A style with combinations of its own opens with one, on the rhythm.
	// A punish or a press is still the read's single fastest strike, below.
	if (!bWindow && Style->Combinations.Num() > 0)
	{
		// What he has gained since (an enraged boss's finisher) is thrown
		// alone, as often as its weight says beside his combinations'.
		float Own = 0.f, Gained = 0.f;
		for (const FStyleCombination& C : Style->Combinations)
		{
			if (C.Blows.Num() > 0 && Style->IsLegal(C.Blows[0], Band)) { Own += FMath::Max(0.f, C.Weight); }
		}
		TArray<float> ExtraWeights;
		for (const FStyleStrike& S : ExtraStrikes)
		{
			ExtraWeights.Add(S.Bands.Contains(Band) ? S.Weight : 0.f);
			Gained += FMath::Max(0.f, ExtraWeights.Last());
		}
		if (Gained > 0.f && FMath::FRand() * (Own + Gained) < Gained)
		{
			const int32 Extra = SaudBrain::PickWeighted(ExtraWeights.GetData(), ExtraWeights.Num(), FMath::FRand());
			if (ExtraStrikes.IsValidIndex(Extra) && TryThrow(ExtraStrikes[Extra]))
			{
				const float Beat = FMath::FRandRange(1.f - Style->RhythmJitter, 1.f + Style->RhythmJitter);
				AttackCooldown = SaudBrain::CombinationCooldown(Style->AttackInterval, Beat, Haste);
				return;
			}
		}
		const int32 Pick = Style->ChooseCombination(Band, FMath::FRand());
		if (Pick < 0)
		{
			AttackCooldown = 0.25f;     // nothing of his starts from here
			return;
		}
		const FStyleCombination& Combination = Style->Combinations[Pick];
		FStyleStrike First;
		First.AttackRow = Combination.Blows[0];
		if (!TryThrow(First))
		{
			AttackCooldown = 0.2f;
			return;
		}
		const float Rhythm = FMath::FRandRange(1.f - Style->RhythmJitter, 1.f + Style->RhythmJitter);
		AttackCooldown = SaudBrain::CombinationCooldown(Style->AttackInterval, Rhythm, Haste);
		ComboPick = Pick;
		ComboIndex = 1;
		ComboHold = SaudBrain::ComboHoldSeconds;
		if (ComboIndex >= Combination.Blows.Num()) { EndCombination(Distance); }
		return;
	}

	// Mid-combination: keep going on the recovery's gap, not the interval's.
	if (ComboRemaining > 0)
	{
		if (const FStyleStrike* Next = Style->ChooseStrike(Band, ExtraStrikes))
		{
			if (TryThrow(*Next))
			{
				--ComboRemaining;
				AttackCooldown = 0.06f;
				return;
			}
		}
		ComboRemaining = 0;
	}

	// A punish is the fastest strike that fits the window, not the style's
	// favourite; the read already checked it fits.
	const FStyleStrike* Strike = nullptr;
	FStyleStrike Fast;
	if (Intent == SaudBrain::EIntent::Punish && !FastestRow.IsNone())
	{
		Fast.AttackRow = FastestRow;
		Fast.Bands.Add(Band);
		Fast.Weight = 1.f;
		Fast.OpensCombination = FastestOpens;
		Strike = &Fast;
	}
	else
	{
		Strike = Style->ChooseStrike(Band, ExtraStrikes);
	}
	if (!Strike)
	{
		// Nothing from here. Wait a beat rather than re-rolling every frame.
		AttackCooldown = 0.25f;
		return;
	}
	if (!TryThrow(*Strike))
	{
		AttackCooldown = 0.2f;
		return;
	}
	if (Intent == SaudBrain::EIntent::Press)
	{
		bPressedThisStun = true;        // the one this stun earns
	}

	// Openers start combinations; finishers stand alone. A punish opens one
	// as its strike would: landing it is what earns the rest.
	ComboRemaining = (FMath::FRand() < Strike->OpensCombination)
		? FMath::RandRange(1, FMath::Max(1, Style->MaxComboLength - 1))
		: 0;

	const float Jitter = FMath::FRandRange(1.f - Style->RhythmJitter, 1.f + Style->RhythmJitter);
	AttackCooldown = Style->AttackInterval * Jitter / FMath::Max(0.1f, Haste);

	if (Style->ResetDistance > 0.f)
	{
		ResetRemaining = FMath::FRandRange(0.6f, 1.1f);
	}
}

void UFightStyleComponent::EndCombination(float Distance)
{
	if (ComboPick < 0 || !Style)
	{
		return;
	}
	ComboPick = -1;
	ComboIndex = 0;
	// What is left of the interval is the rest, and never no rest at all.
	const AFighterBase* Fighter = GetFighter();
	const FAttackDef* Last = Fighter ? Fighter->GetCurrentAttack() : nullptr;
	const float LastSeconds = Last ? Last->TotalTime() : 0.f;
	AttackCooldown = SaudBrain::RestAfterLast(AttackCooldown, LastSeconds);
	const SaudBrain::EAfter After = static_cast<SaudBrain::EAfter>(Style->After);
	AfterRemaining = SaudBrain::AfterSeconds(After, AttackCooldown, LastSeconds);
	AfterDistance = Distance;
	// A step out changes the side he circles to, and holds it for a while.
	const float Side = SaudBrain::AfterSide(After, CircleDirection);
	if (Side != CircleDirection)
	{
		CircleDirection = Side;
		CircleTimer = Style->CircleSwitchTime;
	}
}

bool UFightStyleComponent::TryThrow(const FStyleStrike& Strike)
{
	AFighterBase* Fighter = GetFighter();
	if (!Fighter || Strike.AttackRow.IsNone() || !Fighter->StartAttack(Strike.AttackRow))
	{
		return false;
	}
	bSwingPending = true;
	return true;
}

/**
 * Defence.
 *
 * The guard is rolled a few times a second rather than every frame: one that
 * re-decides sixty times a second flickers instead of guarding, which looks
 * like a bug and plays like one. Whether to guard is the read's answer:
 * the browser's roll against the style's guard chance, while something is
 * coming this way, less the share that is a step off the line instead.
 */
void UFightStyleComponent::TickDefence(float DeltaTime, float Distance)
{
	AFighterBase* Fighter = GetFighter();
	if (!Fighter || !Opponent.IsValid())
	{
		return;
	}

	GuardRollTimer -= DeltaTime;
	if (GuardRollTimer <= 0.f)
	{
		GuardRollTimer = FMath::FRandRange(0.35f, 0.9f);
		GuardRoll = FMath::FRand();
		OffenceRoll = FMath::FRand();
	}

	const bool bAdvancing = Distance > Style->PreferredRange * 1.1f;
	if (bAdvancing && !Style->bGuardsWhileAdvancing)
	{
		Fighter->bBlocking = false;
		return;
	}
	Fighter->bBlocking = Intent == SaudBrain::EIntent::Guard;
}

/* ------------------------------------------------------------- reactions */

/**
 * A swing ends whether or not it touched anybody, and the difference has to
 * cost something. Without this an AI that misses simply throws again, which
 * is how a fight becomes noise.
 */
void UFightStyleComponent::TickSwingResult()
{
	const AFighterBase* Fighter = GetFighter();
	if (!Fighter)
	{
		return;
	}
	const bool bAttacking = Fighter->State == EFighterState::Attack;
	if (bWasAttacking && !bAttacking && bSwingPending)
	{
		NotifyWhiffed();
	}
	bWasAttacking = bAttacking;
}

void UFightStyleComponent::HandleDamaged(float NewHealth, const FHitResultData& Hit)
{
	if (!Style)
	{
		return;
	}
	// Answering back is a decision, not a reflex: a style with a low counter
	// chance resets instead, and that is what makes it feel like it respects
	// the player rather than trading blindly.
	ComboRemaining = 0;
	bSwingPending = false;			// interrupted, not missed
	if (const AFighterBase* Me = GetFighter(); Me && Opponent.IsValid())
	{
		EndCombination(SaudArena::Flat(Opponent->GetActorLocation() - Me->GetActorLocation()));
	}

	if (FMath::FRand() < Style->CounterChance)
	{
		AttackCooldown = 0.f;		// fire the moment the stun ends
	}
	else
	{
		AttackCooldown = FMath::Max(AttackCooldown, Style->AttackInterval * 0.6f / FMath::Max(0.1f, Haste));
		ResetRemaining = Style->ResetDistance > 0.f ? 0.8f : 0.f;
	}
}

void UFightStyleComponent::NotifyHitLanded()
{
	bSwingPending = false;
	BlockedInARow = 0;				// it got through: the guard is not a wall after all
	// Landing one is what earns the rest of the combination -- but a style
	// that hits and resets stops here instead.
	if (Style && Style->ResetDistance > 0.f && ComboRemaining <= 0 && ComboPick < 0)
	{
		ResetRemaining = FMath::FRandRange(0.6f, 1.f);
	}
}

void UFightStyleComponent::NotifyBlocked()
{
	bSwingPending = false;
	++BlockedInARow;
	// A guard that stopped it ends the combination: the rest would go into
	// the same guard.
	ComboRemaining = 0;
	if (const AFighterBase* Me = GetFighter(); Me && Opponent.IsValid())
	{
		EndCombination(SaudArena::Flat(Opponent->GetActorLocation() - Me->GetActorLocation()));
	}
}

void UFightStyleComponent::NotifyWhiffed()
{
	bSwingPending = false;
	// A whiff costs the combination and a beat of hesitation.
	ComboRemaining = 0;
	if (const AFighterBase* Me = GetFighter(); Me && Opponent.IsValid())
	{
		EndCombination(SaudArena::Flat(Opponent->GetActorLocation() - Me->GetActorLocation()));
	}
	if (Style)
	{
		AttackCooldown = FMath::Max(AttackCooldown, Style->AttackInterval * 0.75f / FMath::Max(0.1f, Haste));
	}
}
