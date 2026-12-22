// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsRevealComponent.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

UEwigfelsRevealComponent::UEwigfelsRevealComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickInterval = 0.2f;
	SetIsReplicatedByDefault(false);
}

void UEwigfelsRevealComponent::BeginPlay()
{
	Super::BeginPlay();
	if (GetNetMode() == NM_DedicatedServer)
	{
		SetComponentTickEnabled(false);
		return;
	}
	Show(false);
}

void UEwigfelsRevealComponent::Show(bool bShow)
{
	bRevealed = bShow;
	if (USceneComponent* Root = GetOwner()->GetRootComponent())
	{
		Root->SetVisibility(bShow, true); // nicht SetActorHiddenInGame: das würde der Server an alle verteilen
	}
}

void UEwigfelsRevealComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController(); // auf jeder Maschine der eigene Spieler
	const APawn* Pawn = PC && PC->IsLocalController() ? PC->GetPawn() : nullptr;
	const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Pawn);
	const FVector At = GetOwner()->GetActorLocation();
	const bool bWanted = Combat && FVector::Dist(Pawn->GetActorLocation(), At) < Combat->GetRevealRadius();
	if (bWanted != bRevealed)
	{
		Show(bWanted);
		if (bWanted)
		{
			EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), At, FRotator::ZeroRotator, FLinearColor(0.7f, 0.85f, 1.f), FVector(0.1f), FVector(0.9f), 0.4f, 3000.f, 300.f);
		}
		OnRevealChanged.Broadcast(bWanted);
	}
}
