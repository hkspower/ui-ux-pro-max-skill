#include "Game/SaudFeelSubsystem.h"
#include "Combat/FighterBase.h"
#include "Combat/SaudCharacter.h"
#include "Game/SaudGameInstance.h"
#include "Game/SaudLookSubsystem.h"
#include "Game/SaudTitleCamera.h"

#include "Camera/CameraComponent.h"
#include "Curves/RichCurve.h"
#include "Engine/World.h"
#include "GameFramework/ForceFeedbackEffect.h"
#include "GameFramework/ForceFeedbackParameters.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"

USaudFeelSubsystem* USaudFeelSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<USaudFeelSubsystem>() : nullptr;
}

bool USaudFeelSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	// A fight happens in a game; an editor viewport has no blows to feel.
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void USaudFeelSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Feel = SaudFeel::FState();
	bHoldingTime = false;
	bCameraMoved = false;
	RealClock = 0.f;
}

void USaudFeelSubsystem::Deinitialize()
{
	ReleaseTime();
	RestoreCamera();
	Super::Deinitialize();
}

TStatId USaudFeelSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(USaudFeelSubsystem, STATGROUP_Tickables);
}

/* ------------------------------------------------------------------ blows */

void USaudFeelSubsystem::OnBlow(const AFighterBase* Victim, const AFighterBase* Attacker,
                                const FHitResultData& Hit, bool bHeavy)
{
	const bool bVictimIsPlayer = Victim && Victim->IsPlayerControlled();
	const bool bAttackerIsPlayer = Attacker && Attacker->IsPlayerControlled();

	const SaudFeel::FBlowFeel F = SaudFeel::ForBlow(bHeavy, Hit.bBlocked, Hit.bParried, Hit.bKnockdown,
	                                                bVictimIsPlayer, bAttackerIsPlayer);
	Feel.Add(F);

	// The freeze starts on this frame, not the next: the blow's own frame is
	// the one that holds.
	if (Feel.Frozen())
	{
		HoldTime(FrozenDilation);
	}

	// Only a blow the player is in reaches his hands -- and his camera
	// (Combat/SaudCamera.h: a heavy blow or a parry tips it, a knockout
	// swings it round him).
	if (bVictimIsPlayer || bAttackerIsPlayer)
	{
		Buzz(F);
		const AFighterBase* Player = bVictimIsPlayer ? Victim : Attacker;
		if (ASaudCharacter* Saud = Cast<ASaudCharacter>(const_cast<AFighterBase*>(Player)))
		{
			Saud->OnCameraBlow(Victim, Attacker, Hit, bHeavy);
		}
	}

	// And the picture's half of it: the impact frame and the speed lines.
	if (USaudLookSubsystem* Look = USaudLookSubsystem::Get(this))
	{
		Look->OnBlow(Victim, Hit, bHeavy);
	}
}

void USaudFeelSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// DeltaTime is the world's, and during a freeze the world's clock is all
	// but stopped. Everything here runs on the frame's real length.
	const float Real = FMath::Clamp(static_cast<float>(FApp::GetDeltaTime()), 0.f, 0.1f);
	RealClock += Real;
	Feel.Tick(Real);

	if (Feel.Frozen())
	{
		HoldTime(FrozenDilation);
	}
	else if (Feel.Slowed())
	{
		HoldTime(SaudFeel::LastManSpeed);
	}
	else
	{
		ReleaseTime();
	}

	if (Feel.ShakePx > 0.f || Feel.Punch > 0.f || ViewportAspect() > SaudFeel::AuthoredAspect + 1e-3f)
	{
		ApplyCamera();
	}
	else
	{
		RestoreCamera();
	}
}

/* ------------------------------------------------------------------- time */

void USaudFeelSubsystem::HoldTime(float Dilation)
{
	if (bHoldingTime && HeldDilation == Dilation)
	{
		return;
	}
	UWorld* World = GetWorld();
	AWorldSettings* Settings = World ? World->GetWorldSettings() : nullptr;
	if (!Settings)
	{
		return;
	}
	if (!bHoldingTime)
	{
		DilationBefore = Settings->TimeDilation;
	}
	UGameplayStatics::SetGlobalTimeDilation(World, Dilation);
	HeldDilation = Dilation;
	bHoldingTime = true;
}

void USaudFeelSubsystem::ReleaseTime()
{
	if (!bHoldingTime)
	{
		return;
	}
	bHoldingTime = false;
	if (UWorld* World = GetWorld())
	{
		UGameplayStatics::SetGlobalTimeDilation(World, DilationBefore > 0.f ? DilationBefore : 1.f);
	}
}

/* ----------------------------------------------------------------- camera */

float USaudFeelSubsystem::ViewportAspect() const
{
	if (const APlayerController* PC = UGameplayStatics::GetPlayerController(GetWorld(), 0))
	{
		int32 W = 0, H = 0;
		PC->GetViewportSize(W, H);
		if (W > 0 && H > 0)
		{
			return static_cast<float>(W) / static_cast<float>(H);
		}
	}
	return SaudFeel::AuthoredAspect;
}

UCameraComponent* USaudFeelSubsystem::FindCamera() const
{
	const APlayerController* PC = UGameplayStatics::GetPlayerController(GetWorld(), 0);
	const AActor* Target = PC ? PC->GetViewTarget() : nullptr;
	return Target ? Target->FindComponentByClass<UCameraComponent>() : nullptr;
}

void USaudFeelSubsystem::ApplyCamera()
{
	UCameraComponent* Cam = FindCamera();
	if (Cam != Camera.Get())
	{
		// A new view: give the old one back as it was, take this one as it is.
		RestoreCamera();
		Camera = Cam;
		BaseFov = Cam ? Cam->FieldOfView : 0.f;
		BaseRotation = Cam ? Cam->GetRelativeRotation() : FRotator::ZeroRotator;
	}
	if (!Cam)
	{
		return;
	}

	// FieldOfView is horizontal. A wider screen than 16:9 opens it (the
	// title's camera sets its own for the screen, so it is left as it is).
	const float Aspect = ViewportAspect();
	const float Fov = Cam->GetOwner() && Cam->GetOwner()->IsA<ASaudTitleCamera>()
		? BaseFov : SaudFeel::WideFov(BaseFov, Aspect);

	// The shake is the browser's share of a 720-pixel picture, turned into
	// degrees of this camera's vertical field of view.
	const float HalfH = FMath::DegreesToRadians(Fov * 0.5f);
	const float VFov = FMath::RadiansToDegrees(2.f * FMath::Atan(FMath::Tan(HalfH) / FMath::Max(0.1f, Aspect)));

	// The browser moves the picture by up to shake/2 each way.
	const float Amp = 0.5f * SaudFeel::ShakeDegrees(Feel.ShakePx, VFov);
	float P = 0.f, Y = 0.f;
	SaudFeel::ShakeWave(RealClock, P, Y);
	Cam->SetRelativeRotation(BaseRotation + FRotator(P * Amp, Y * Amp, 0.f));
	Cam->SetFieldOfView(SaudFeel::PunchFov(Fov, Feel.Punch));
	bCameraMoved = true;
}

void USaudFeelSubsystem::RestoreCamera()
{
	if (!bCameraMoved)
	{
		return;
	}
	bCameraMoved = false;
	if (UCameraComponent* Cam = Camera.Get())
	{
		Cam->SetRelativeRotation(BaseRotation);
		Cam->SetFieldOfView(BaseFov);
	}
}

/* ------------------------------------------------------------------- pad */

APlayerController* USaudFeelSubsystem::PadOwner() const
{
	// The profile's vibration switch, the same one the browser's haptic()
	// reads (save.haptics).
	const UWorld* World = GetWorld();
	const USaudGameInstance* GI = World ? World->GetGameInstance<USaudGameInstance>() : nullptr;
	if (GI && !GI->GetProgress().bVibration)
	{
		return nullptr;
	}
	return UGameplayStatics::GetPlayerController(World, 0);
}

void USaudFeelSubsystem::Buzz(const SaudFeel::FBlowFeel& F)
{
	const float Seconds = SaudFeel::PadBuzzSeconds(F.Buzz);
	if (Seconds <= 0.f || F.BuzzStrength <= 0.f)
	{
		return;
	}
	if (APlayerController* PC = PadOwner())
	{
		// All four motors: a blow is felt in both hands. The native overload,
		// not the latent Blueprint one -- nothing waits on it.
		PC->PlayDynamicForceFeedback(F.BuzzStrength, Seconds, true, true, true, true,
		                             EDynamicForceFeedbackAction::Start);
	}
}

void USaudFeelSubsystem::TestBuzz(float Seconds)
{
	constexpr float Strength = 0.7f;
	if (Seconds <= 0.f)
	{
		return;
	}
	APlayerController* PC = PadOwner();
	if (!PC)
	{
		return;
	}
	// A dynamic force feedback does not advance while the game is paused,
	// and the settings screen is open in a pause. An effect asset made
	// here -- one channel on all four motors, a flat two-key curve at
	// Strength over Seconds -- plays with bPlayWhilePaused.
	if (!TestEffect)
	{
		TestEffect = NewObject<UForceFeedbackEffect>(this);
		FForceFeedbackChannelDetails Channel;
		Channel.bAffectsLeftLarge = true;
		Channel.bAffectsLeftSmall = true;
		Channel.bAffectsRightLarge = true;
		Channel.bAffectsRightSmall = true;
		TestEffect->ChannelDetails.Add(Channel);
	}
	if (TestEffect->ChannelDetails.Num() > 0)
	{
		FRichCurve* Curve = TestEffect->ChannelDetails[0].Curve.GetRichCurve();
		Curve->Reset();
		Curve->AddKey(0.f, Strength);
		Curve->AddKey(Seconds, Strength);
	}
	// Duration 0: GetDuration() reads it back off the curve's range.
	TestEffect->Duration = 0.f;

	FForceFeedbackParameters Params;
	Params.bLooping = false;
	Params.bIgnoreTimeDilation = true;
	Params.bPlayWhilePaused = true;
	PC->ClientPlayForceFeedback(TestEffect, Params);
}
