#include "World/RepairKit.h"

#include "Combat/SaudRepair.h"
#include "Combat/SaudCharacter.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"

ARepairKit::ARepairKit()
{
	PrimaryActorTick.bCanEverTick = false;

	Trigger = CreateDefaultSubobject<USphereComponent>(TEXT("Trigger"));
	Trigger->InitSphereRadius(120.f);
	Trigger->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	RootComponent = Trigger;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Trigger->OnComponentBeginOverlap.AddDynamic(this, &ARepairKit::OnTriggerBegin);
}

void ARepairKit::OnTriggerBegin(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	ASaudCharacter* Player = Cast<ASaudCharacter>(OtherActor);
	if (!Player)
	{
		return;
	}

	const float NewHealth = SaudRepair::Heal(Player->GetHealth(), Player->MaxHealth);
	Player->SetCondition(NewHealth, Player->GetStamina());
	Destroy();
}
