#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RepairKit.generated.h"

class USphereComponent;
class UStaticMeshComponent;

/**
 * A repair kit on the ground. Walking into it gives the player back a third of
 * his full health (SaudRepair::Heal) and the kit is used up. Unverified: this
 * has not been compiled, because no engine has ever built this project.
 */
UCLASS()
class SAUDFIGHTER_API ARepairKit : public AActor
{
	GENERATED_BODY()

public:
	ARepairKit();

protected:
	UPROPERTY(VisibleAnywhere) USphereComponent* Trigger = nullptr;
	UPROPERTY(VisibleAnywhere) UStaticMeshComponent* Mesh = nullptr;

	UFUNCTION()
	void OnTriggerBegin(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
};
