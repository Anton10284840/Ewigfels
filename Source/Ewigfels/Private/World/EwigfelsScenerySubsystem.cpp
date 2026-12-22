// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsScenerySubsystem.h"
#include "Ewigfels.h"
#include "Animation/AnimationAsset.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "TimerManager.h"

bool UEwigfelsScenerySubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UEwigfelsScenerySubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	// Erst nach dem ersten Bild: dann hat jeder Baum seine Pose
	FTimerHandle Handle;
	InWorld.GetTimerManager().SetTimer(Handle, this, &UEwigfelsScenerySubsystem::FreezeScenery, 0.2f, false);
}

void UEwigfelsScenerySubsystem::FreezeScenery()
{
	int32 Count = 0;
	for (TActorIterator<ASkeletalMeshActor> It(GetWorld()); It; ++It)
	{
		USkeletalMeshComponent* Mesh = It->GetSkeletalMeshComponent();
		const bool bAnimated = Mesh && (Mesh->GetAnimInstance() || Mesh->AnimationData.AnimToPlay || Mesh->IsAnySimulatingPhysics());
		if (Mesh && !bAnimated)
		{
			Mesh->bNoSkeletonUpdate = true;
			Mesh->SetComponentTickEnabled(false);
			++Count;
		}
	}
	UE_LOG(LogEwigfels, Log, TEXT("Kulisse: %d unbewegte Skelett-Meshes stillgelegt"), Count);
}
