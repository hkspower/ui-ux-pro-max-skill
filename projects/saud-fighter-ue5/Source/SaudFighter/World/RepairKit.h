#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RepairKit.generated.h"

class USphereComponent;
class UStaticMeshComponent;

/**
 * A repair kit on the ground. Walking into it adds it to the ones the player
 * carries (at most SaudRepair::MaxCarried); with no room, or dead, he leaves it
 * where it is. The button uses one (ASaudCharacter::Input_Repair). One stands
 * in each district of the open world (Tools/levels/build_world.py), and is back
 * when the level is loaded again. Unverified: this has not been compiled,
 * because no engine has ever built this project.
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
