// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsScenerySubsystem.h"
#include "Ewigfels.h"
#include "Animation/AnimationAsset.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/InstancedSkinnedMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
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
	SoftenPlants();
	// Erst nach dem ersten Bild: dann hat jeder Baum seine Pose
	FTimerHandle Handle;
	InWorld.GetTimerManager().SetTimer(Handle, this, &UEwigfelsScenerySubsystem::FreezeScenery, 0.2f, false);
}

void UEwigfelsScenerySubsystem::FreezeScenery()
{
	int32 Count = 0;
	AActor* Holder = nullptr;
	TMap<USkeletalMesh*, UInstancedSkinnedMeshComponent*> Groves;
	for (TActorIterator<ASkeletalMeshActor> It(GetWorld()); It; ++It)
	{
		USkeletalMeshComponent* Mesh = It->GetSkeletalMeshComponent();
		const bool bAnimated = Mesh && (Mesh->GetAnimInstance() || Mesh->AnimationData.AnimToPlay || Mesh->IsAnySimulatingPhysics());
		if (Mesh && !bAnimated)
		{
			Mesh->bNoSkeletonUpdate = true;
			Mesh->SetComponentTickEnabled(false);
			++Count;
			USkeletalMesh* Asset = Mesh->GetSkeletalMeshAsset();
			if (!Asset || !Asset->IsNaniteEnabled() || Mesh->GetNumOverrideMaterials() > 0 || !Mesh->IsVisible())
			{
				continue;
			}
			// Ein Skelett-Mesh gilt der Grafikkarte immer als bewegt: sein Schatten wurde in jedem Bild neu gerechnet (4,6 ms im Hof).
			// Als starre Instanz bleibt er liegen. Das Original bleibt unsichtbar stehen und hält die Kollision.
			UInstancedSkinnedMeshComponent*& Grove = Groves.FindOrAdd(Asset);
			if (!Grove)
			{
				if (!Holder)
				{
					Holder = GetWorld()->SpawnActor<AActor>();
				}
				Grove = NewObject<UInstancedSkinnedMeshComponent>(Holder);
				Grove->SetSkinnedAssetAndUpdate(Asset);
				Grove->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Grove->SetCanEverAffectNavigation(false);
				Grove->SetAnimationMinScreenSize(1000.f); // nie nah genug für Knochenbewegung
				Grove->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Static;
				Grove->RegisterComponent();
			}
			Grove->AddInstance(Mesh->GetComponentTransform(), 0, true);
			Mesh->SetVisibility(false);
		}
	}
	UE_LOG(LogEwigfels, Log, TEXT("Kulisse: %d unbewegte Skelett-Meshes stillgelegt, %d Baumarten als Instanzen"), Count, Groves.Num());
}

bool UEwigfelsScenerySubsystem::IsSoftPlant(const FString& MeshName)
{
	static const TCHAR* const Words[] = { TEXT("Gras"), TEXT("Laub"), TEXT("Efeu"), TEXT("Wiese"), TEXT("wdvlditia") };
	for (const TCHAR* Word : Words)
	{
		if (MeshName.Contains(Word, ESearchCase::CaseSensitive))
		{
			return true;
		}
	}
	return false;
}

void UEwigfelsScenerySubsystem::SoftenPlants()
{
	int32 Count = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TInlineComponentArray<UStaticMeshComponent*> Meshes(*It);
		for (UStaticMeshComponent* Mesh : Meshes)
		{
			if (!Mesh->GetStaticMesh() || !IsSoftPlant(Mesh->GetStaticMesh()->GetName()))
			{
				continue;
			}
			// Einzelne Halme hielten Gegner und Spieler fest: man läuft hindurch
			Mesh->SetCanEverAffectNavigation(false);
			Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Mesh->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid;
			Mesh->MarkRenderStateDirty();
			++Count;
		}
	}
	UE_LOG(LogEwigfels, Log, TEXT("Kulisse: %d Pflanzen ohne Kollision"), Count);
}
