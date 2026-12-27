// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "AI/EwigfelsBossComponent.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemy.h"
#include "AI/EwigfelsEnemyController.h"
#include "Character/EwigfelsCharacter.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Settings/EwigfelsDifficulty.h"
#include "Ewigfels.h"
#include "Components/CapsuleComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "Net/UnrealNetwork.h"

#define LOCTEXT_NAMESPACE "EwigfelsBoss"

namespace
{
	constexpr float AnnounceRadius = 4500.f;
	constexpr float VanishDelay = 9.f;
	const FLinearColor PhaseColor(1.f, 0.72f, 0.35f);
	const FLinearColor SurrenderColor(0.75f, 0.9f, 1.f);
}

UEwigfelsBossComponent::UEwigfelsBossComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickInterval = 0.1f;
	SetIsReplicatedByDefault(true);
}

void UEwigfelsBossComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UEwigfelsBossComponent, PhaseIndex);
	DOREPLIFETIME(UEwigfelsBossComponent, bSurrendered);
}

AEwigfelsEnemy* UEwigfelsBossComponent::GetEnemy() const
{
	return Cast<AEwigfelsEnemy>(GetOwner());
}

void UEwigfelsBossComponent::BeginPlay()
{
	Super::BeginPlay();
	AEwigfelsEnemy* Enemy = GetEnemy();
	const FEwigfelsCreatureDef* Def = Enemy ? Enemy->GetCreatureDef() : nullptr;
	if (!Def || !Enemy->HasAuthority())
	{
		return;
	}
	bMaySurrender = Def->Surrender.At > 0.f && FMath::FRand() < Def->Surrender.Chance;
	Enemy->GetCombat()->OnDied.AddDynamic(this, &UEwigfelsBossComponent::HandleDied);
	UpdateFloor();
	SetComponentTickEnabled(bMaySurrender || Def->Phases.Num() > 0);
}

void UEwigfelsBossComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (bSurrendered && EndPlayReason == EEndPlayReason::Destroyed && GetNetMode() != NM_DedicatedServer)
	{
		EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), GetOwner()->GetActorLocation(), FRotator::ZeroRotator, SurrenderColor,
			FVector(1.6f), FVector(0.1f), 0.4f, 6000.f, 500.f);
	}
	Super::EndPlay(EndPlayReason);
}

// ---------------------------------------------------------------------------
// Phasen

int32 UEwigfelsBossComponent::NextPhase(const TArray<FEwigfelsBossPhase>& Phases, int32 Current, float HealthFraction)
{
	const int32 Next = Current + 1;
	return Phases.IsValidIndex(Next) && HealthFraction <= Phases[Next].At + 0.001f ? Next : Current;
}

float UEwigfelsBossComponent::FloorFraction(const FEwigfelsCreatureDef& Def, int32 Current)
{
	if (Def.Phases.IsValidIndex(Current + 1))
	{
		return Def.Phases[Current + 1].At;
	}
	return Def.Surrender.Chance >= 1.f ? Def.Surrender.At : 0.f;
}

const FEwigfelsBossPhase* UEwigfelsBossComponent::GetPhase() const
{
	const AEwigfelsEnemy* Enemy = GetEnemy();
	const FEwigfelsCreatureDef* Def = Enemy ? Enemy->GetCreatureDef() : nullptr;
	return Def && Def->Phases.IsValidIndex(PhaseIndex) ? &Def->Phases[PhaseIndex] : nullptr;
}

void UEwigfelsBossComponent::UpdateFloor()
{
	const AEwigfelsEnemy* Enemy = GetEnemy();
	if (const FEwigfelsCreatureDef* Def = Enemy->GetCreatureDef())
	{
		Enemy->GetCombat()->SetHealthFloor(FloorFraction(*Def, PhaseIndex));
	}
}

void UEwigfelsBossComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	AEwigfelsEnemy* Enemy = GetEnemy();
	const FEwigfelsCreatureDef* Def = Enemy ? Enemy->GetCreatureDef() : nullptr;
	const UEwigfelsCombatComponent* Combat = Enemy ? Enemy->GetCombat() : nullptr;
	if (!Def || !Combat || Combat->IsDead() || bSurrendered)
	{
		SetComponentTickEnabled(false);
		return;
	}
	const float Fraction = Combat->GetHealth() / FMath::Max(1.f, Combat->GetMaxHealth());
	const int32 Next = NextPhase(Def->Phases, PhaseIndex, Fraction);
	if (Next != PhaseIndex)
	{
		// Phase ab 100 % (Auftakt mit Helfern) wartet, bis der Kampf wirklich beginnt
		const AEwigfelsEnemyController* AI = Cast<AEwigfelsEnemyController>(Enemy->GetController());
		if (Fraction < 1.f || (AI && AI->GetTarget()))
		{
			EnterPhase(Next);
		}
		return;
	}
	if (bMaySurrender && !Def->Phases.IsValidIndex(PhaseIndex + 1) && Fraction <= Def->Surrender.At + 0.001f)
	{
		Surrender();
	}
}

void UEwigfelsBossComponent::EnterPhase(int32 NewIndex)
{
	AEwigfelsEnemy* Enemy = GetEnemy();
	PhaseIndex = NewIndex;
	const FEwigfelsBossPhase* Phase = GetPhase();
	UEwigfelsCombatComponent* Combat = Enemy->GetCombat();
	UpdateFloor();
	if (Phase->Invulnerable > 0.f)
	{
		// Kurzer Umbruch: unverwundbar, Angriff bricht ab, Status fallen ab
		Combat->ClearStatuses();
		Combat->SetInvulnerableFor(Phase->Invulnerable);
		Combat->Stagger(Phase->Invulnerable);
	}
	const FEwigfelsCreatureDef* Def = Enemy->GetCreatureDef();
	TArray<FName> Attacks = Phase->Spells.Num() > 0 ? Phase->Spells : Def->Spells;
	if (FEwigfelsDifficulty::Get().bMasterSpells && !Def->MasterSpell.IsNone())
	{
		Attacks.AddUnique(Def->MasterSpell);
		UE_LOG(LogEwigfels, Log, TEXT("%s: Meister-Angriff %s"), *GetNameSafe(GetOwner()), *Def->MasterSpell.ToString());
	}
	Enemy->GetCaster()->SetLoadout(Attacks);
	Combat->SetWard(Phase->Ward);
	Summon(Phase->Summon);
	UE_LOG(LogEwigfels, Log, TEXT("%s: Phase %d (%s)"), *Enemy->GetCreatureId().ToString(), PhaseIndex + 1, *Phase->Name.ToString());
	OnRep_Phase();
}

void UEwigfelsBossComponent::OnRep_Phase()
{
	const FEwigfelsBossPhase* Phase = GetPhase();
	if (!Phase || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const FEwigfelsCreatureDef* Def = GetEnemy()->GetCreatureDef();
	// Runenkreis am Boden statt Leuchtkugel: die verdeckte den ganzen Boss
	const FVector Feet = GetOwner()->GetActorLocation() - FVector(0.f, 0.f, GetOwner()->GetSimpleCollisionHalfHeight() - 6.f);
	EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("cylinder"), Feet, FRotator::ZeroRotator, Def->Look.Accent,
		FVector(1.f, 1.f, 0.01f), FVector(5.f + 3.f * Def->Look.Height, 5.f + 3.f * Def->Look.Height, 0.01f), 1.2f, 26000.f, 1400.f);
	Announce(Phase->Name, PhaseColor, 2.2f);
}

// ---------------------------------------------------------------------------
// Aufgeben

void UEwigfelsBossComponent::Surrender()
{
	AEwigfelsEnemy* Enemy = GetEnemy();
	const FEwigfelsCreatureDef* Def = Enemy ? Enemy->GetCreatureDef() : nullptr;
	if (!Def || !Enemy->HasAuthority() || bSurrendered || Enemy->GetCombat()->IsDead())
	{
		return;
	}
	bSurrendered = true;
	UEwigfelsCombatComponent* Combat = Enemy->GetCombat();
	Combat->Stagger(0.6f); // bricht den laufenden Angriff auf allen Maschinen ab
	Combat->ClearStatuses();
	Combat->SetWard(EEwigfelsSpellCategory::None);
	Combat->SetGuard(false);
	Combat->SetTeam(EEwigfelsTeam::Neutral);
	Combat->SetSafe(true);
	Enemy->SetThreatTarget(nullptr);
	ReleaseBoundMinions();
	// Zählt für Quest-Ziele wie ein Sieg {kind: defeat, target: <CreatureId>}
	const UGameInstance* GI = Enemy->GetGameInstance();
	if (UEwigfelsQuestSubsystem* Quests = GI ? GI->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr)
	{
		Quests->ReportEvent(TEXT("defeat"), Enemy->GetCreatureId().ToString());
	}
	if (UEwigfelsInventorySubsystem* Bag = GI ? GI->GetSubsystem<UEwigfelsInventorySubsystem>() : nullptr)
	{
		Bag->AddGold(UEwigfelsInventorySubsystem::CoinsFor(Def->Health, true));
	}
	if (!Def->Surrender.bStay)
	{
		Enemy->SetLifeSpan(VanishDelay);
	}
	SetComponentTickEnabled(false);
	OnRep_Surrendered();
}

void UEwigfelsBossComponent::OnRep_Surrendered()
{
	AEwigfelsEnemy* Enemy = GetEnemy();
	const FEwigfelsCreatureDef* Def = Enemy ? Enemy->GetCreatureDef() : nullptr;
	if (!bSurrendered || !Def || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	Enemy->PlaySurrenderPose();
	Announce(!Def->Surrender.Text.IsEmpty() ? Def->Surrender.Text : FText::Format(LOCTEXT("Surrender", "{0} gibt auf."), Def->Name), SurrenderColor, 2.6f);
}

void UEwigfelsBossComponent::Announce(const FText& Text, const FLinearColor& Color, float Seconds) const
{
	if (Text.IsEmpty())
	{
		return;
	}
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		AEwigfelsCharacter* Player = PC && PC->IsLocalController() ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (Player && FVector::Dist(Player->GetActorLocation(), GetOwner()->GetActorLocation()) < AnnounceRadius)
		{
			Player->ShowMessage(Text, Color, Seconds);
		}
	}
}

// ---------------------------------------------------------------------------
// Helfer

void UEwigfelsBossComponent::Summon(const FEwigfelsSummon& What)
{
	const AEwigfelsEnemy* Enemy = GetEnemy();
	if (What.Creature.IsNone() || What.Count <= 0)
	{
		return;
	}
	UWorld* World = GetWorld();
	const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(World);
	const FVector Feet = Enemy->GetActorLocation() - FVector(0.0, 0.0, Enemy->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const float Ring = 240.f + Enemy->GetCapsuleComponent()->GetScaledCapsuleRadius();
	for (int32 i = 0; i < What.Count; ++i)
	{
		const float Angle = Enemy->GetActorRotation().Yaw + 360.f * (i + 0.5f) / What.Count;
		FVector Spot = Feet + FRotator(0.f, Angle, 0.f).Vector() * Ring;
		FNavLocation OnNet;
		if (Nav && Nav->ProjectPointToNavigation(Spot, OnNet, FVector(400.0, 400.0, 400.0)))
		{
			Spot = OnNet.Location;
		}
		const FTransform At(FRotator(0.f, Enemy->GetActorRotation().Yaw, 0.f), Spot + FVector(0.0, 0.0, 100.0));
		AEwigfelsEnemy* Minion = World->SpawnActorDeferred<AEwigfelsEnemy>(AEwigfelsEnemy::StaticClass(), At, GetOwner(), nullptr,
			ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
		if (Minion)
		{
			Minion->SetCreatureId(What.Creature);
			Minion->SetHunting(true);
			UGameplayStatics::FinishSpawningActor(Minion, At);
			if (What.bBound)
			{
				BoundMinions.Add(Minion);
			}
		}
	}
}

void UEwigfelsBossComponent::ReleaseBoundMinions()
{
	for (const TWeakObjectPtr<AEwigfelsEnemy>& Minion : BoundMinions)
	{
		if (Minion.IsValid())
		{
			Minion->GetCombat()->Kill(nullptr);
		}
	}
	BoundMinions.Reset();
}

void UEwigfelsBossComponent::HandleDied(AActor* Killer)
{
	ReleaseBoundMinions();
	if (const FEwigfelsCreatureDef* Def = GetEnemy()->GetCreatureDef())
	{
		Summon(Def->OnDeathSpawn);
	}
}

#undef LOCTEXT_NAMESPACE
