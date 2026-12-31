#include "World/WaveDirector.h"
#include "Combat/SaudArena.h"
#include "Game/SaudAudioSubsystem.h"
#include "Game/SaudFeelSubsystem.h"

#include "Combat/SaudCharacter.h"
#include "Combat/EnemyFighter.h"
#include "Combat/SaudBrain.h"
#include "Combat/SaudFeel.h"
#include "Engine/DataTable.h"
#include "Engine/SkeletalMesh.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "Game/SaudGameInstance.h"
#include "Game/SaudSystemSubsystem.h"
#include "Kismet/GameplayStatics.h"

AWaveDirector::AWaveDirector()
{
	PrimaryActorTick.bCanEverTick = true;
}

AWaveDirector* AWaveDirector::Get(const UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}
	const APawn* Player = UGameplayStatics::GetPlayerPawn(World, 0);
	const FVector Where = Player ? Player->GetActorLocation() : FVector::ZeroVector;

	AWaveDirector* Nearest = nullptr;
	float NearestDist = FLT_MAX;
	for (TActorIterator<AWaveDirector> It(World); It; ++It)
	{
		if (Player && It->Contains(Where))
		{
			return *It;
		}
		const float Dist = FVector::DistSquared(It->GetActorLocation(), Where);
		if (Dist < NearestDist)
		{
			Nearest = *It;
			NearestDist = Dist;
		}
	}
	return Nearest;
}

void AWaveDirector::GetAll(const UWorld* World, TArray<AWaveDirector*>& Out)
{
	Out.Reset();
	if (!World)
	{
		return;
	}
	for (TActorIterator<AWaveDirector> It(World); It; ++It)
	{
		Out.Add(*It);
	}
}

float AWaveDirector::GetStageLength() const
{
	return Stage ? Stage->Length : 0.f;
}

bool AWaveDirector::UsesSites() const
{
	return Stage && Stage->Index >= 0 && !Stage->bSurvival;
}

FVector AWaveDirector::WaveSiteWorld(const FWaveDef& Wave) const
{
	if (!Stage)
	{
		return GetActorLocation();
	}
	const FVector Site = SaudArena::WaveSite(Wave.TriggerDistance, Stage->Length,
	                                         SaudArena::DistrictPhase(Stage->Index));
	return FVector(GetActorLocation().X + Site.X, GetActorLocation().Y + Site.Y, GetActorLocation().Z);
}

bool AWaveDirector::Contains(const FVector& WorldLocation) const
{
	// A district is a round place, not a strip with two ends. The margin is
	// the doorway: an exit sits just inside the rim and the arriving step
	// lands a little past it, and both are still ours.
	//
	// Its size is DistrictExtent(Length), not Length itself -- the same
	// derivation Tools/fab/lay_out_world.py lays a district's ground out
	// with. Length alone was a strip measurement, and a round place built to
	// hold it can be twice that across; checking against the smaller,
	// unscaled number said a player standing on his own district's floor was
	// not in it.
	constexpr float Margin = 400.f;
	const float Extent = Stage ? SaudArena::DistrictExtent(Stage->Length) : 100000.f;
	return SaudArena::InCircle(WorldLocation, GetActorLocation(), Extent + Margin);
}

void AWaveDirector::BeginPlay()
{
	Super::BeginPlay();

	if (StageTable && !StageRow.IsNone())
	{
		static const FString Context(TEXT("AWaveDirector::BeginPlay"));
		Stage = StageTable->FindRow<FStageDef>(StageRow, Context, false);
	}
	if (!Stage)
	{
		UE_LOG(LogTemp, Error, TEXT("[Saud] WaveDirector has no stage row '%s'"), *StageRow.ToString());
		return;
	}

	Waves = Stage->Waves;
	if (Stage->bSurvival && Waves.Num() == 0)
	{
		Waves.Add(MakeSurvivalWave(1));
	}
}

int32 AWaveDirector::CountLivingEnemies() const
{
	int32 Count = 0;
	for (const AEnemyFighter* E : LiveEnemies)
	{
		if (IsValid(E) && E->IsAlive())
		{
			++Count;
		}
	}
	return Count;
}

void AWaveDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	USaudSystemSubsystem::DirectorTick(this);   // the System: the area he is in (its quest, the ring closing)

	if (!Stage || bFinished)
	{
		return;
	}
	ElapsedTime += DeltaSeconds;

	ASaudCharacter* Player = Cast<ASaudCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
	if (!Player)
	{
		return;
	}

	// Another district's fight is not this director's business.
	if (!Contains(Player->GetActorLocation()))
	{
		return;
	}

	// Where each of them stands round him, from where they all are now.
	AssignCrowdRoles();

	if (!Player->IsAlive())
	{
		bFinished = true;
		if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this)) { Audio->PlayUI(TEXT("Stage_Fail")); }
		OnStageFailed.Broadcast();
		return;
	}

	// Wake the next wave when the player reaches it. In a round district
	// that is its site on the spiral, where the map put its marker -- in
	// order, so a player who came in by the far door walks the street to the
	// first fight rather than having every wave wake at the doorway. A row
	// that is not a district keeps the strip's rule: far enough along X.
	if (!bArenaLocked && WaveIndex < Waves.Num())
	{
		const FWaveDef& Next = Waves[WaveIndex];
		const bool bReached = Stage->bFightAtDirector
			? SaudArena::InCircle(Player->GetActorLocation(), GetActorLocation(), SaudArena::SiteRadius)
			: Next.TriggerDistance < 0.f
			|| (UsesSites()
				? SaudArena::InCircle(Player->GetActorLocation(), WaveSiteWorld(Next), SaudArena::SiteRadius)
				: LocalX(Player->GetActorLocation()) > Next.TriggerDistance);
		if (bReached)
		{
			BeginWave(Next);
		}
	}

	// The last man of the wave, on the blow that puts him down: slow motion.
	// He stays "alive" until his fall ends, so his health is what says so.
	if (bArenaLocked && !bLastManSlowed)
	{
		int32 InWave = 0, Standing = 0;
		for (const AEnemyFighter* E : LiveEnemies)
		{
			if (IsValid(E))
			{
				++InWave;
				Standing += E->GetHealth() > 0.f ? 1 : 0;
			}
		}
		if (SaudFeel::LastManDown(InWave, Standing))
		{
			bLastManSlowed = true;
			if (USaudFeelSubsystem* Feel = USaudFeelSubsystem::Get(this))
			{
				Feel->OnLastMan();
			}
		}
	}

	// Wave cleared?
	if (bArenaLocked && CountLivingEnemies() == 0)
	{
		bArenaLocked = false;
		AttackTokenHolders.Reset();
		if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this))
		{
			Audio->PlayUI(TEXT("Wave_Clear"));
			if (bBossMusic)
			{
				Audio->PlayMusic(SaudFeel::StageMusic);
			}
		}
		bBossMusic = false;
		if (Waves.IsValidIndex(WaveIndex))
		{
			USaudSystemSubsystem::WaveDown(this, Waves[WaveIndex].Fighters);
		}
		OnWaveCleared.Broadcast(WaveIndex);
		++WaveIndex;

		if (Stage->bSurvival)
		{
			++SurvivalWave;
			Waves.Add(MakeSurvivalWave(SurvivalWave));
			if (USaudGameInstance* GI = GetWorld()->GetGameInstance<USaudGameInstance>())
			{
				GI->RecordSurvivalWave(SurvivalWave);
			}
		}
		ApplyArenaBounds();
	}

	// Stage cleared once every wave is down and the end of the way through
	// is reached: the strip's last 360 cm, which in a round district is the
	// same fraction of the way along its street.
	const bool bAtEnd = Stage->bFightAtDirector ? true
		: UsesSites()
		? SaudArena::InCircle(Player->GetActorLocation(),
			GetActorLocation() + SaudArena::StreetEnd(Stage->Length, SaudArena::DistrictPhase(Stage->Index)),
			SaudArena::SiteRadius)
		: LocalX(Player->GetActorLocation()) >= Stage->Length - 360.f;
	if (!Stage->bSurvival
		&& WaveIndex >= Waves.Num()
		&& bAtEnd)
	{
		bFinished = true;
		if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this)) { Audio->PlayUI(TEXT("Stage_Clear")); }
		OnStageCleared.Broadcast();
	}
}

void AWaveDirector::BeginWave(const FWaveDef& Wave)
{
	ASaudCharacter* Player = Cast<ASaudCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
	if (!Player)
	{
		return;
	}

	bArenaLocked = true;
	bLastManSlowed = false;
	// The fight happens at its site, the room the map kept clear for it; a
	// wave with no site (it wakes at once) or in a row that is not a
	// district happens where he is standing.
	const FVector Where = Stage->bFightAtDirector ? GetActorLocation()
		: (UsesSites() && Wave.TriggerDistance >= 0.f) ? WaveSiteWorld(Wave) : Player->GetActorLocation();
	ArenaCentre = FVector(Where.X, Where.Y, GetActorLocation().Z);
	ApplyArenaBounds();

	const int32 Tier = (Wave.TierOverride >= 0) ? Wave.TierOverride : Stage->Tier;
	for (int32 i = 0; i < Wave.Fighters.Num(); ++i)
	{
		SpawnFighter(Wave.Fighters[i], Tier, i, Wave.Fighters.Num());
	}

	if (USaudAudioSubsystem* Audio = USaudAudioSubsystem::Get(this))
	{
		Audio->PlayUI(TEXT("Wave_Start"));
		// A boss's wave is fought to his own theme (SaudFeel::BossTheme).
		for (const FName& Row : Wave.Fighters)
		{
			const FFighterDef* Def = FighterTable
				? FighterTable->FindRow<FFighterDef>(Row, TEXT("AWaveDirector::BeginWave"), false) : nullptr;
			if (!Def || !Def->bIsBoss)
			{
				continue;
			}
			USaudSystemSubsystem::BossWave(this, Row);   // the System: the HUD's WARNING, AL-SAQR's line
			const char* Theme = SaudFeel::BossTheme(TCHAR_TO_ANSI(*Row.ToString()));
			const FName Cue = (Theme && Audio->HasCue(FName(Theme))) ? FName(Theme) : FName(SaudFeel::BossMusic);
			Audio->PlayMusic(Cue);
			bBossMusic = true;
			break;
		}
	}
	USaudSystemSubsystem::WaveStarted(this, Wave.Fighters);
	OnWaveStarted.Broadcast(WaveIndex);
}

void AWaveDirector::ApplyArenaBounds()
{
	// A locked fight is a circle around where the wave woke. Unlocked, the
	// district is the whole of it: DistrictExtent(Length), not Length --
	// the district's floor is built to that size, and clamping a player to
	// the smaller, unscaled number left him unable to reach ground his own
	// district actually has.
	const FVector Centre = bArenaLocked ? ArenaCentre : GetActorLocation();
	const float Radius = bArenaLocked
		? SaudGameplay::ArenaRadius
		: (Stage ? SaudArena::DistrictExtent(Stage->Length) : 100000.f);

	if (ASaudCharacter* Player = Cast<ASaudCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		Player->SetArenaCircle(Centre, Radius);
	}
	for (AEnemyFighter* E : LiveEnemies)
	{
		if (IsValid(E))
		{
			E->SetArenaCircle(Centre, Radius);
		}
	}
}

void AWaveDirector::SpawnFighter(FName Row, int32 Tier, int32 IndexInWave, int32 WaveSize)
{
	if (!FighterTable)
	{
		return;
	}
	static const FString Context(TEXT("AWaveDirector::SpawnFighter"));
	const FFighterDef* Def = FighterTable->FindRow<FFighterDef>(Row, Context, false);
	if (!Def)
	{
		UE_LOG(LogTemp, Warning, TEXT("[Saud] Unknown fighter row '%s'"), *Row.ToString());
		return;
	}

	UClass* PawnClass = Def->PawnClass.IsNull() ? DefaultEnemyClass.Get() : Def->PawnClass.LoadSynchronous();
	if (!PawnClass)
	{
		UE_LOG(LogTemp, Warning, TEXT("[Saud] No pawn class for fighter '%s'"), *Row.ToString());
		return;
	}

	// In from around the ring rather than from one of two ends: a wave that
	// can only arrive from east and west is a wave in a corridor. Spread by
	// index so six of them do not walk in shoulder to shoulder, and jittered
	// so it is not a parade.
	const float Angle = (WaveSize > 0 ? (IndexInWave / (float)WaveSize) : 0.f) * 360.f
	                  + FMath::FRandRange(-18.f, 18.f);
	const float Radians = FMath::DegreesToRadians(Angle);
	const FVector Spawn = ArenaCentre
		+ FVector(FMath::Cos(Radians), FMath::Sin(Radians), 0.f) * SaudGameplay::SpawnRing;

	// Deferred, so his clips' set is his before BeginPlay poses him: the
	// motion component plays his guard on his first frame.
	const FTransform At(FRotator::ZeroRotator, FVector(Spawn.X, Spawn.Y, GetActorLocation().Z));
	AEnemyFighter* Enemy = GetWorld()->SpawnActorDeferred<AEnemyFighter>(
		PawnClass, At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (!Enemy)
	{
		return;
	}
	Enemy->AttackTable = AttackTable;
	// His clips are his row's: A_Boss_*, A_Saqr_*, A_Zayos_*, and Saud's
	// for everything a row has none of.
	Enemy->MotionSet = Row;
	// A body of his own (a creature from a level's own table), on before
	// BeginPlay so his clips play on it from his first frame.
	if (!Def->Mesh.IsNull())
	{
		if (USkeletalMesh* Body = Def->Mesh.LoadSynchronous())
		{
			Enemy->GetMesh()->SetSkeletalMesh(Body);
		}
	}
	Enemy->FinishSpawning(At);

	const USaudGameInstance* GI = GetWorld()->GetGameInstance<USaudGameInstance>();
	const FDifficultyDef Diff = GI ? GI->GetDifficulty() : FDifficultyDef();

	Enemy->ConfigureFromDefinition(*Def, Tier, Diff.EnemyHealth, Diff.EnemyDamage);
	// The slot it holds in the crowd, so a wave spreads round him instead of
	// piling onto one spot. The numbers used to be here, ad hoc.
	SaudArena::CrowdSlot(IndexInWave, Enemy->CrowdBearing, Enemy->LaneOffset);
	Enemy->OnDefeated.AddDynamic(this, &AWaveDirector::HandleEnemyDefeated);

	LiveEnemies.Add(Enemy);
	ApplyArenaBounds();
}

void AWaveDirector::HandleEnemyDefeated(AFighterBase* Fighter)
{
	AEnemyFighter* Enemy = Cast<AEnemyFighter>(Fighter);
	if (!Enemy)
	{
		return;
	}
	ReleaseAttackToken(Enemy);
	++EnemiesDefeated;
	ExperienceEarned += Enemy->ExperienceValue;

	if (USaudGameInstance* GI = GetWorld()->GetGameInstance<USaudGameInstance>())
	{
		GI->AddExperience(Enemy->ExperienceValue);
	}
}

bool AWaveDirector::TryClaimAttackToken(AEnemyFighter* Claimant)
{
	AttackTokenHolders.RemoveAll([](const AEnemyFighter* E)
	{
		return !IsValid(E) || !E->IsAlive() || E->State != EFighterState::Attack;
	});

	if (AttackTokenHolders.Contains(Claimant))
	{
		return true;
	}
	if (!IsValid(Claimant))
	{
		return false;
	}

	// Placed to use it? In his range, a clear line to him, and not a second
	// man at his back. It used to be first come first served, which in a
	// ring round him meant two swings from behind at once and a swing
	// through a teammate.
	FVector PlayerPos, PlayerFacing;
	if (!PlayerFrame(PlayerPos, PlayerFacing))
	{
		return false;
	}
	const FVector Self = Claimant->GetActorLocation();
	const float Bearing = SaudBrain::BearingOf(PlayerPos, PlayerFacing, Self);
	const float Score = SaudBrain::AttackScore(SaudArena::Flat(PlayerPos - Self), Claimant->GetFightingRange(),
	                                           Bearing, !LineToPlayerBlocked(Claimant, PlayerPos));
	int32 Behind = 0;
	for (const AEnemyFighter* H : AttackTokenHolders)
	{
		if (IsValid(H) && SaudBrain::IsBehind(SaudBrain::BearingOf(PlayerPos, PlayerFacing, H->GetActorLocation())))
		{
			++Behind;
		}
	}
	if (!SaudBrain::MayAttack(Score, SaudBrain::IsBehind(Bearing), AttackTokenHolders.Num(), Behind,
	                          SaudGameplay::MaxSimultaneousAttackers))
	{
		return false;
	}
	AttackTokenHolders.Add(Claimant);
	return true;
}

bool AWaveDirector::PlayerFrame(FVector& OutPos, FVector& OutFacing) const
{
	const AFighterBase* Player = Cast<AFighterBase>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
	if (!Player || !Player->IsAlive())
	{
		return false;
	}
	OutPos = Player->GetActorLocation();
	OutFacing = Player->GetFacing();
	return true;
}

bool AWaveDirector::LineToPlayerBlocked(const AEnemyFighter* Enemy, const FVector& PlayerPos) const
{
	if (!IsValid(Enemy))
	{
		return false;
	}
	for (const AEnemyFighter* Other : LiveEnemies)
	{
		if (Other == Enemy || !IsValid(Other) || !Other->IsAlive())
		{
			continue;
		}
		if (SaudBrain::LineBlocked(Enemy->GetActorLocation(), PlayerPos, Other->GetActorLocation(),
		                           SaudGameplay::CrowdLineWidth))
		{
			return true;
		}
	}
	return false;
}

void AWaveDirector::AssignCrowdRoles()
{
	FVector PlayerPos, PlayerFacing;
	TArray<AEnemyFighter*> Live;
	for (AEnemyFighter* E : LiveEnemies)
	{
		if (IsValid(E) && E->IsAlive())
		{
			Live.Add(E);
		}
	}
	// One man alone has no crowd to hold a place in: the style's own
	// footwork is his. A role would have him circle to the player's front
	// every time the player turned.
	if (Live.Num() < 2 || !PlayerFrame(PlayerPos, PlayerFacing))
	{
		for (AEnemyFighter* E : Live)
		{
			E->bHasCrowdRole = false;
		}
		return;
	}
	TArray<FVector> Positions;
	TArray<int32> Roles;
	Positions.Reserve(Live.Num());
	Roles.SetNumZeroed(Live.Num());
	for (const AEnemyFighter* E : Live)
	{
		Positions.Add(E->GetActorLocation());
	}
	SaudBrain::AssignRoles(PlayerPos, PlayerFacing, Positions.GetData(), Live.Num(), Roles.GetData());
	for (int32 I = 0; I < Live.Num(); ++I)
	{
		Live[I]->CrowdRoleBearing = SaudBrain::RoleBearing(Roles[I]);
		Live[I]->CrowdRoleLane = SaudBrain::RoleLane(Roles[I]);
		Live[I]->bHasCrowdRole = true;
	}
}

void AWaveDirector::ReleaseAttackToken(AEnemyFighter* Claimant)
{
	AttackTokenHolders.Remove(Claimant);
}

FWaveDef AWaveDirector::MakeSurvivalWave(int32 WaveNumber) const
{
	FWaveDef Wave;
	Wave.TriggerDistance = -1.f;					// endless waves start immediately
	Wave.TierOverride = WaveNumber / 2;

	TArray<FName> Pool = { TEXT("Thug"), TEXT("Brawler") };
	if (WaveNumber >= 2)  Pool.Add(TEXT("Runner"));
	if (WaveNumber >= 3)  Pool.Add(TEXT("Kickboxer"));
	if (WaveNumber >= 5)  Pool.Add(TEXT("Grappler"));
	if (WaveNumber >= 6)  Pool.Add(TEXT("Bouncer"));
	if (WaveNumber >= 7)  Pool.Add(TEXT("Enforcer"));
	if (WaveNumber >= 9)  Pool.Add(TEXT("Contender"));

	const int32 Count = FMath::Min(6, 2 + WaveNumber / 2);
	for (int32 i = 0; i < Count; ++i)
	{
		Wave.Fighters.Add(Pool[FMath::RandRange(0, Pool.Num() - 1)]);
	}
	// A boss every fifth wave, the big one every tenth.
	if (WaveNumber % 10 == 0)     Wave.Fighters.Add(TEXT("AlWahsh"));
	else if (WaveNumber % 5 == 0) Wave.Fighters.Add(TEXT("AlSaqr"));

	return Wave;
}
