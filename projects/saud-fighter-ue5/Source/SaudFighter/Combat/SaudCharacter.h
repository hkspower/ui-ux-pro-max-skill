#pragma once

#include "CoreMinimal.h"
#include "Combat/FighterBase.h"
#include "Combat/SaudFire.h"
#include "Combat/SaudCamera.h"
#include "Combat/SaudStrikes.h"
#include "SaudCharacter.generated.h"

class UCameraComponent;
class UPrimitiveComponent;
class USpringArmComponent;
class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnComboChanged, int32, ComboCount);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnRageChanged, float, RageFraction);

/**
 * Saud. Adds to the shared fighter: the punch chain and the press kept through
 * a swing (Combat/SaudStrikes.h), the dodge dash, the parry window, the rage
 * meter and its finisher, and the upgrade tracks.
 */
UCLASS()
class SAUDFIGHTER_API ASaudCharacter : public AFighterBase
{
	GENERATED_BODY()

public:
	ASaudCharacter();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	virtual float GetOutgoingDamageMultiplier(const FAttackDef& Attack) const override;
	virtual float GetBlockCostMultiplier(bool bPush) const override;
	virtual float GetAttackReachBonus(const FAttackDef& Attack) const override;
	virtual float GetAttackKnockbackBonus(const FAttackDef& Attack) const override;
	virtual FName GetHitSound(const FAttackDef& Attack) const override;

	// ------------------------------------------------------------ HAWK FIST
	/*
	 * "Your punches carry fire. Burns MP, and only punches -- kicks stay
	 * cold." The rules and every number are the browser's, in
	 * Combat/SaudFire.h. On this path -- the state machine the fight runs
	 * on -- there was no mana and nothing burned; the ability path's
	 * USaudAttackAbility::IsBurning is still its own. Mana is kept here as
	 * Rage is: a number on the man, filled by the clock and by landing
	 * hits, spent by a burning punch when it lands.
	 */

	UFUNCTION(BlueprintPure, Category = "Combat")
	float GetMana() const { return Mana; }

	UFUNCTION(BlueprintPure, Category = "Combat")
	float GetManaFraction() const { return MaxMana > 0.f ? Mana / MaxMana : 0.f; }

	/** SaudFire::MaxMana plus his level's MP (ApplyUpgrades). */
	UFUNCTION(BlueprintPure, Category = "Combat")
	float GetMaxMana() const { return MaxMana; }

	/** hawkReady(): HAWK FIST carried and the MP to burn. */
	UFUNCTION(BlueprintPure, Category = "Combat")
	bool IsHawkLit() const;

	/** How bright the flame on his fist is drawn, 0 for none: the eased
	    lit-ness, brighter through a punch. */
	UFUNCTION(BlueprintPure, Category = "Combat")
	float GetHawkHeat() const;

	/** Which fist the flame is on and the forearm behind it (the flame
	    points along it), as bone names: the lead fist, or the one a punch
	    is thrown with. */
	void GetFlameBones(FName& OutHand, FName& OutForearm) const;

	const SaudFire::FState& GetFire() const { return Fire; }

	/** The punch he is throwing now carries the fire (SaudFire::Burning,
	    decided as it started). */
	bool IsAttackBurning() const { return bAttackBurning && State == EFighterState::Attack; }

	/** Rebuilds max health, stamina and speed from the saved upgrade levels. */
	UFUNCTION(BlueprintCallable, Category = "Progression")
	void ApplyUpgrades();

	UFUNCTION(BlueprintPure, Category = "Combat")
	float GetRageFraction() const { return Rage / SaudGameplay::RageMax; }

	UFUNCTION(BlueprintPure, Category = "Combat")
	bool IsRageReady() const { return Rage >= SaudGameplay::RageMax; }

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FOnComboChanged OnComboChanged;

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FOnRageChanged OnRageChanged;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 ComboCount = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 BestCombo = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	float Rage = 0.f;

	/** The repair kits he carries, 0..SaudRepair::MaxCarried. Travels between
	    levels with his health (AAreaExit, ASaudGameMode), not in the save. */
	UPROPERTY(BlueprintReadOnly, Category = "Fighter")
	int32 RepairKits = 0;

	/** Takes a kit off the ground; false, and the kit stays, when he is dead
	    or has no room for it. */
	bool PickUpRepairKit();

	/** What he arrived with, from another level. */
	void SetRepairKits(int32 Count);

	/** Times a strike or a dash was refused for want of stamina; the HUD
	    flashes his stamina each time it rises. */
	int32 GetStaminaDenials() const { return StaminaDenials; }

	// ----------------------------------------------------------------- input
	/*
	 * Since 2026-09-30 these are filled at SetupPlayerInputComponent from
	 * USaudInputBindings (Game/SaudInputBindings.h: the actions built in
	 * C++ from Combat/SaudControls.h's table) when a Blueprint has left
	 * them null -- which every one of them was, so no input ever reached
	 * the fight in C++ before that day. A Blueprint that sets them still
	 * wins. DefaultMappingContext is NOT filled: the fight's context is
	 * added by USaudMenuSubsystem when a fight starts (never under the
	 * title) and removed while a menu is open.
	 */

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext = nullptr;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> MoveAction = nullptr;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> PunchAction = nullptr;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> KickAction = nullptr;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> BlockAction = nullptr;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> RageAction = nullptr;

	/** Uses a carried repair kit (d-pad up, R). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> RepairAction = nullptr;

	/** Right stick or mouse: the boom the player swings and pitches. On the
	    strip there was nothing to bind this to — the camera looked one way
	    for the whole game. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> LookAction = nullptr;

	/** The dash on its own button (east: B / Circle, Shift), beside the
	    browser's Block-tapped-while-moving, which stays. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> DashAction = nullptr;

	/** The pad's Menu / Options button, Esc, P: opens the pause. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Input")
	TObjectPtr<UInputAction> PauseAction = nullptr;

	// ---------------------------------------------------------------- camera

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<USpringArmComponent> CameraBoom = nullptr;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera")
	TObjectPtr<UCameraComponent> FollowCamera = nullptr;

	/** Which way the boom is looking. Movement is measured against this, so
	    pushing the stick away from the player means away on screen. */
	UFUNCTION(BlueprintPure, Category = "Camera")
	float GetCameraYaw() const { return CameraYaw; }

	/** A blow Saud is in, from USaudFeelSubsystem::OnBlow: a heavy one or a
	    parry tips the camera, a knockout that ends the fight (or a boss's)
	    swings it round him. The stick's turn rates and limits, which were
	    properties here, are SaudCamera.h's now (the same numbers). */
	void OnCameraBlow(const AFighterBase* Victim, const AFighterBase* Attacker, const FHitResultData& Hit, bool bHeavy);

	/**
	 * Where this fighter may stand: a circle, since 2026-09-16.
	 *
	 * It was two numbers on X with the depth fixed for the whole game,
	 * because a corridor has a near end and a far end and nothing else. An
	 * arena in the open is the same size in every direction — any other
	 * shape tells the player which way the level used to run.
	 */
	UFUNCTION(BlueprintCallable, Category = "Arena")
	void SetArenaCircle(const FVector& InCentre, float InRadius);

protected:
	virtual void OnHitLanded(AFighterBase* Victim, const FHitResultData& Hit) override;
	virtual void OnAttackStarted(const FAttackDef& Attack) override;
	virtual void OnStaminaRefused() override;
	virtual void GatherTargets(TArray<AFighterBase*>& OutTargets) const override;

	/** Strikes hit fighters first, then any sealed route standing in reach. */
	virtual void ResolveAttackHits(const FAttackDef& Attack) override;

	void Input_Move(const FInputActionValue& Value);
	void Input_Look(const FInputActionValue& Value);
	void Input_Punch();
	void Input_Kick();
	void Input_BlockStarted();
	void Input_BlockReleased();
	void Input_Rage();
	void Input_Repair();
	void Input_Dash();
	void Input_Pause();

	/** The dodge dash: the stick past 0.35 and 14 stamina, else nothing
	    (false). Block tapped while moving and the Dash button both come
	    here; bSayNo, the Dash button's, says when stamina was the reason
	    (Block has its guard to show instead). */
	bool TryDash(bool bSayNo = false);

	/** Turns toward the man a strike is for -- the one the stick points at
	    (SaudStrikes::AimAt), else the nearest living one -- and says how far
	    off he is. */
	void FaceTarget(const FVector& Stick, float* OutDistance = nullptr);

	/** A punch or kick button: thrown, or kept for after this swing. */
	void PressStrike(SaudStrikes::EPress Button);
	void ThrowStrike(SaudStrikes::EPress Button, const FVector& Stick);
	SaudStrikes::EBody StrikeBody() const;

	UFUNCTION(BlueprintImplementableEvent, Category = "Combat", meta = (DisplayName = "On Parry"))
	void BP_OnParry();

	UFUNCTION(BlueprintImplementableEvent, Category = "Combat", meta = (DisplayName = "On Rage Released"))
	void BP_OnRageReleased();

	/** Clears the per-swing gate list so one swing cannot count twice. */
	void BeginAttackBookkeeping();

private:
	FVector2D MoveInput = FVector2D::ZeroVector;
	FVector2D LookInput = FVector2D::ZeroVector;

	/** Gates already struck by the current swing. */
	TArray<TWeakObjectPtr<class AAbilityGate>> StruckGatesThisSwing;

	/** The punches' chain, and the press kept through the swing in hand. */
	SaudStrikes::FChain Chain;
	SaudStrikes::FKept Kept;
	float ComboWindowRemaining = 0.f;
	float DashRemaining = 0.f;

	FVector ArenaCentre = FVector::ZeroVector;
	float ArenaRadius = FLT_MAX;

	float CameraYaw = 0.f;
	float CameraPitch = -18.f;

	/** The dynamic camera (Combat/SaudCamera.h): its state, and every
	    surface it has faded between itself and Saud, with how far. */
	SaudCamera::FState Cam;
	bool bCameraStarted = false;
	TMap<TWeakObjectPtr<UPrimitiveComponent>, float> CameraFades;

	/** Each frame, after movement: the view, the walls, the boom, the fades. */
	void UpdateCamera();
	void UpdateCameraFades(const FVector& Eye, float Dt);

	/** His speed before the SPEED upgrade: the MoveSpeed attribute (341,
	    Player.json's BaseMoveSpeed), set on his movement component in
	    BeginPlay. */
	float BaseWalkSpeed = SaudCamera::RunSpeedCm;

	/** HAWK FIST: the MP (the browser's p.mp), the flame and the burst's
	    clock, whether this swing burns (decided when it starts, as
	    hawkAttack() does) and whether it has spent its MP yet (once per
	    swing, on the first man it lands on: applyHit's hawkSwing). */
	float Mana = SaudFire::MaxMana;
	float MaxMana = SaudFire::MaxMana;
	/** A level earned mid-stage (a kill's XP) raises the maxima at once. */
	UFUNCTION()
	void HandleExperienceChanged(int32 NewTotal);
	SaudFire::FState Fire;
	bool bAttackBurning = false;
	bool bHawkSpent = false;
	/** Lit last frame: 0 or 1, -1 before the first (SaudFire::Ignites). */
	int32 HawkWas = -1;

	int32 StaminaDenials = 0;
};
