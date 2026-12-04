// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Combat/EwigfelsComboComponent.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

UEwigfelsComboComponent::UEwigfelsComboComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UEwigfelsComboComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UEwigfelsComboComponent, ComboCount, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UEwigfelsComboComponent, FinisherEnergy, COND_OwnerOnly);
}

float UEwigfelsComboComponent::GetComboMultiplier(int32 Count)
{
	return Count >= 50 ? 3.f : Count >= 25 ? 2.f : Count >= 10 ? 1.5f : 1.f;
}

void UEwigfelsComboComponent::RegisterHit(EEwigfelsHitResult Result, bool bSilent)
{
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	const bool bKill = Result == EEwigfelsHitResult::Killed;
	// Dauerschaden (still) hält die Kombo am Leben, zählt aber nicht
	if (!bSilent || bKill)
	{
		if (Result != EEwigfelsHitResult::Hit && Result != EEwigfelsHitResult::Blocked && !bKill)
		{
			return;
		}
		SetCount(ComboCount + 1);
		AddEnergy((bKill ? EnergyPerKill : EnergyPerHit) * GetComboMultiplier(ComboCount));
	}
	if (ComboCount > 0)
	{
		GetWorld()->GetTimerManager().SetTimer(WindowTimer, this, &UEwigfelsComboComponent::ComboTimedOut, ComboWindow, false);
	}
}

void UEwigfelsComboComponent::RegisterParry()
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		AddEnergy(EnergyPerParry);
	}
}

void UEwigfelsComboComponent::BreakCombo()
{
	if (!GetOwner() || !GetOwner()->HasAuthority() || ComboCount == 0)
	{
		return;
	}
	GetWorld()->GetTimerManager().ClearTimer(WindowTimer);
	SetCount(0);
}

bool UEwigfelsComboComponent::TrySpendSegments(int32 Count)
{
	if (!GetOwner() || !GetOwner()->HasAuthority() || Count <= 0 || GetFullSegments() < Count)
	{
		return false;
	}
	FinisherEnergy -= Count * SegmentSize;
	return true;
}

void UEwigfelsComboComponent::AddEnergy(float Amount)
{
	FinisherEnergy = FMath::Clamp(FinisherEnergy + Amount, 0.f, SegmentCount * SegmentSize);
}

void UEwigfelsComboComponent::SetCount(int32 NewCount)
{
	const int32 Old = ComboCount;
	ComboCount = NewCount;
	OnRep_ComboCount(Old); // Server/Host zeigt es ebenfalls an
}

void UEwigfelsComboComponent::ComboTimedOut()
{
	SetCount(0);
}

void UEwigfelsComboComponent::OnRep_ComboCount(int32 OldCount)
{
	if (const UWorld* World = GetWorld())
	{
		LastChangeTime = World->GetRealTimeSeconds();
	}
	LastBrokenCount = ComboCount == 0 ? OldCount : 0;
}
