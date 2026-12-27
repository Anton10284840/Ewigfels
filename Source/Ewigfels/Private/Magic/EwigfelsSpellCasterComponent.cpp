// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Magic/EwigfelsSpellCasterComponent.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemy.h"
#include "Settings/EwigfelsDifficulty.h"
#include "Character/EwigfelsCharacter.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellLessons.h"
#include "Magic/EwigfelsSpellObject.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Save/EwigfelsSaveSubsystem.h"
#include "UI/EwigfelsRuneLock.h"
#include "World/EwigfelsSpellTargetComponent.h"
#include "World/EwigfelsThrowable.h"
#include "Magic/EwigfelsSpellProjectile.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsForcedMotionComponent.h"
#include "Ewigfels.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "EwigfelsSpellCaster"

namespace
{
	/** Finger-Knochen des UE5-Mannequins/MetaHumans: Magie kommt aus der Zeigefingerspitze. */
	const FName FingerRight(TEXT("index_03_r"));
	const FName FingerLeft(TEXT("index_03_l"));
	const FName HandRight(TEXT("hand_r"));
	const FName HandLeft(TEXT("hand_l"));

	/** Wie weit der Zielpunkt des Clients maximal vom Wirker weg sein darf (Schutz gegen Unsinn). */
	constexpr float MaxAimDistance = 20000.f;
}

UEwigfelsSpellCasterComponent::UEwigfelsSpellCasterComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	SetIsReplicatedByDefault(true);
}

void UEwigfelsSpellCasterComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UEwigfelsSpellCasterComponent, Atem);
	DOREPLIFETIME(UEwigfelsSpellCasterComponent, bWorldMagicOnly);
	DOREPLIFETIME(UEwigfelsSpellCasterComponent, MaxAtem);
	DOREPLIFETIME(UEwigfelsSpellCasterComponent, Loadout);
	DOREPLIFETIME_CONDITION(UEwigfelsSpellCasterComponent, ActiveSet, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(UEwigfelsSpellCasterComponent, KnownSpells, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UEwigfelsSpellCasterComponent, Cooldowns, COND_OwnerOnly);
	DOREPLIFETIME(UEwigfelsSpellCasterComponent, CastState);
	DOREPLIFETIME(UEwigfelsSpellCasterComponent, bShieldUp);
	DOREPLIFETIME(UEwigfelsSpellCasterComponent, ShieldUpTime);
	DOREPLIFETIME_CONDITION(UEwigfelsSpellCasterComponent, RecastSpell, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UEwigfelsSpellCasterComponent, RecastUntil, COND_OwnerOnly);
}

void UEwigfelsSpellCasterComponent::BeginPlay()
{
	Super::BeginPlay();
	AActor* Owner = GetOwner();
	if (Owner && Owner->HasAuthority())
	{
		MaxAtem = DefaultMaxAtem;
		Atem = MaxAtem;
		if (Loadout.Num() == 0)
		{
			RestoreLoadout();
		}
		RefreshKnown();
	}
	if (UEwigfelsCombatComponent* Combat = GetCombat())
	{
		Combat->DamageInterceptor.BindUObject(this, &UEwigfelsSpellCasterComponent::InterceptDamage);
	}
	OnCastStarted.AddDynamic(this, &UEwigfelsSpellCasterComponent::HandleOwnCastStarted);
	OnAtemChanged.Broadcast(Atem, MaxAtem);
}

void UEwigfelsSpellCasterComponent::HandleOwnCastStarted(FName SpellId, uint8 ChainIndex, float CastTime)
{
	if (const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId))
	{
		EwigfelsSpellVisuals::PlayCharge(GetOwner(), *Spell, EwigfelsSpells::CastHandFor(*Spell, ChainIndex), CastTime);
	}
}

void UEwigfelsSpellCasterComponent::HandleReleaseNotify(EEwigfelsCastHand Hand)
{
	if (!GetOwner() || !GetOwner()->HasAuthority() || PendingSpell.IsNone() || !GetWorld()->GetTimerManager().IsTimerActive(ReleaseTimer))
	{
		return;
	}
	const FEwigfelsSpellDef* Spell = FindSpellDef(PendingSpell);
	if (!Spell || !Spell->Visual.bReleaseOnNotify)
	{
		return;
	}
	GetWorld()->GetTimerManager().ClearTimer(ReleaseTimer);
	// Erholung zählt ab dem echten Auslösen (cast_time war nur die Obergrenze)
	const float Speed = GetCombat() ? GetCombat()->GetActionSpeedMultiplier() : 1.f;
	const float T = Now();
	CastState.ReleaseTime = T;
	CastState.BusyUntil = T + Spell->Recovery / Speed;
	PendingHand = Hand;
	ReleaseSpell(PendingSpell, CastState.ChainIndex);
}

void UEwigfelsSpellCasterComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UEwigfelsCombatComponent* Combat = GetCombat())
	{
		Combat->DamageInterceptor.Unbind();
	}
	if (const UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ReleaseTimer);
	}
	Super::EndPlay(EndPlayReason);
}

// ---------------------------------------------------------------------------
// Hilfen

float UEwigfelsSpellCasterComponent::Now() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return 0.f;
	}
	const AGameStateBase* GS = World->GetGameState();
	return GS ? static_cast<float>(GS->GetServerWorldTimeSeconds()) : World->GetTimeSeconds();
}

UEwigfelsCombatComponent* UEwigfelsSpellCasterComponent::GetCombat() const
{
	return UEwigfelsCombatComponent::Find(GetOwner());
}

UEwigfelsSpellSubsystem* UEwigfelsSpellCasterComponent::GetSpells() const
{
	const UWorld* World = GetWorld();
	UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UEwigfelsSpellSubsystem>() : nullptr;
}

UEwigfelsSaveSubsystem* UEwigfelsSpellCasterComponent::GetPlayerSave() const
{
	const UWorld* World = GetWorld();
	const UGameInstance* GI = World && IsLocallyControlledOwner() ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UEwigfelsSaveSubsystem>() : nullptr;
}

const FEwigfelsSpellDef* UEwigfelsSpellCasterComponent::FindSpellDef(FName SpellId) const
{
	const UEwigfelsSpellSubsystem* Spells = GetSpells();
	return Spells ? Spells->FindSpell(SpellId) : nullptr;
}

bool UEwigfelsSpellCasterComponent::IsLocallyControlledOwner() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Pawn && Pawn->IsLocallyControlled() && Pawn->IsPlayerControlled();
}

FVector UEwigfelsSpellCasterComponent::GetCastOrigin(bool bTwoHanded) const
{
	return GetCastOriginForHand(bTwoHanded ? EEwigfelsCastHand::Both : EEwigfelsCastHand::Right);
}

FVector UEwigfelsSpellCasterComponent::GetCastOriginForHand(EEwigfelsCastHand Hand) const
{
	const AActor* Owner = GetOwner();
	if (!Owner)
	{
		return FVector::ZeroVector;
	}
	if (const ACharacter* Character = Cast<ACharacter>(Owner))
	{
		const USkeletalMeshComponent* Mesh = Character->GetMesh();
		if (Mesh && Mesh->GetSkeletalMeshAsset())
		{
			const FName Right = Mesh->DoesSocketExist(FingerRight) ? FingerRight : HandRight;
			const FName Left = Mesh->DoesSocketExist(FingerLeft) ? FingerLeft : HandLeft;
			const bool bR = Mesh->DoesSocketExist(Right);
			const bool bL = Mesh->DoesSocketExist(Left);
			if (Hand == EEwigfelsCastHand::Both && bR && bL)
			{
				return (Mesh->GetSocketLocation(Right) + Mesh->GetSocketLocation(Left)) * 0.5f;
			}
			if (Hand == EEwigfelsCastHand::Left && bL)
			{
				return Mesh->GetSocketLocation(Left);
			}
			if (bR)
			{
				return Mesh->GetSocketLocation(Right);
			}
		}
	}
	// Platzhalter-Körper: Komponenten mit Tag "CastOriginR" / "CastOriginL" / "CastOriginBoth"
	const FName Tag = Hand == EEwigfelsCastHand::Both ? FName(TEXT("CastOriginBoth"))
		: (Hand == EEwigfelsCastHand::Left ? FName(TEXT("CastOriginL")) : FName(TEXT("CastOriginR")));
	TArray<UActorComponent*> Tagged = Owner->GetComponentsByTag(USceneComponent::StaticClass(), Tag);
	if (Tagged.Num() == 0 && Hand != EEwigfelsCastHand::Right)
	{
		Tagged = Owner->GetComponentsByTag(USceneComponent::StaticClass(), TEXT("CastOriginR"));
	}
	if (Tagged.Num() > 0)
	{
		return CastChecked<USceneComponent>(Tagged[0])->GetComponentLocation();
	}
	return Owner->GetActorLocation() + Owner->GetActorForwardVector() * 60.f + FVector(0.f, 0.f, 40.f);
}

FVector UEwigfelsSpellCasterComponent::ComputeLocalAimPoint() const
{
	if (AimPointProvider)
	{
		return AimPointProvider();
	}
	const AActor* Owner = GetOwner();
	return Owner ? Owner->GetActorLocation() + Owner->GetActorForwardVector() * 3000.f : FVector::ZeroVector;
}

float UEwigfelsSpellCasterComponent::GetCooldownRemaining(FName SpellId) const
{
	const FEwigfelsSpellCooldown* Cd = Cooldowns.FindByPredicate([SpellId](const FEwigfelsSpellCooldown& C) { return C.SpellId == SpellId; });
	return Cd ? FMath::Max(0.f, Cd->ReadyTime - Now()) : 0.f;
}

bool UEwigfelsSpellCasterComponent::IsCasting() const
{
	const float T = Now();
	return !CastState.SpellId.IsNone() && T < CastState.BusyUntil;
}

bool UEwigfelsSpellCasterComponent::IsWindingUp() const
{
	return !PendingSpell.IsNone() && GetWorld() && GetWorld()->GetTimerManager().IsTimerActive(ReleaseTimer);
}

uint8 UEwigfelsSpellCasterComponent::NextChainIndex(const FEwigfelsSpellDef& Spell, FName LastSpell, uint8 LastIndex, float LastReleaseTime, float NowTime)
{
	if (Spell.Delivery.Chain <= 1 || LastSpell != Spell.Id)
	{
		return 0;
	}
	if (NowTime - LastReleaseTime > Spell.Delivery.ChainWindow)
	{
		return 0;
	}
	const int32 Next = LastIndex + 1;
	return Next >= Spell.Delivery.Chain ? 0 : static_cast<uint8>(Next);
}

EEwigfelsCastFailReason UEwigfelsSpellCasterComponent::CanCast(FName SpellId) const
{
	const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId);
	if (!Spell)
	{
		return EEwigfelsCastFailReason::UnknownSpell;
	}
	const UEwigfelsCombatComponent* Combat = GetCombat();
	if (Combat && !Combat->CanAct())
	{
		return EEwigfelsCastFailReason::CannotAct;
	}
	if (Now() < CastState.BusyUntil)
	{
		return EEwigfelsCastFailReason::Busy;
	}
	if (IsRecastReady(SpellId))
	{
		return EEwigfelsCastFailReason::None; // Zweitwirkung: ohne Abklingzeit und Atem
	}
	if (GetCooldownRemaining(SpellId) > 0.f)
	{
		return EEwigfelsCastFailReason::Cooldown;
	}
	if (Atem + KINDA_SMALL_NUMBER < Spell->Cost)
	{
		return EEwigfelsCastFailReason::NoAtem;
	}
	return EEwigfelsCastFailReason::None;
}

// ---------------------------------------------------------------------------
// Lokaler Spieler → Server

FName UEwigfelsSpellCasterComponent::GetSlotSpell(int32 SlotIndex) const
{
	return SlotIndex == 0 ? BasicSpell : GetSetSpell(ActiveSet, SlotIndex);
}

FName UEwigfelsSpellCasterComponent::GetSetSpell(int32 SetIndex, int32 SlotIndex) const
{
	if (SetIndex < 0 || SetIndex >= SetCount || SlotIndex < 1 || SlotIndex > SlotsPerSet)
	{
		return NAME_None;
	}
	const int32 Index = SetSlotToLoadoutIndex(SetIndex, SlotIndex);
	return Loadout.IsValidIndex(Index) && Knows(Loadout[Index]) ? Loadout[Index] : NAME_None;
}

TArray<FName> UEwigfelsSpellCasterComponent::NormalizeSetLoadout(const TArray<FName>& Raw, FName Basic, FName Shield)
{
	TArray<FName> Out;
	Out.Add(Basic);
	Out.Add(Shield);
	// Übrige Weisen der Reihe nach auf die 16 Plätze (leere Einträge in Raw bleiben leer, damit Positionen stimmen)
	for (const FName Id : Raw)
	{
		if ((Id == Basic || Id == Shield) && !Id.IsNone())
		{
			continue;
		}
		if (Out.Num() < 2 + SetCount * SlotsPerSet)
		{
			Out.Add(Id);
		}
	}
	while (Out.Num() < 2 + SetCount * SlotsPerSet)
	{
		Out.Add(NAME_None);
	}
	return Out;
}

void UEwigfelsSpellCasterComponent::RequestCastSlot(int32 SlotIndex)
{
	const FName Id = GetSlotSpell(SlotIndex);
	if (!Id.IsNone())
	{
		RequestCast(Id);
	}
}

void UEwigfelsSpellCasterComponent::RequestCast(FName SpellId)
{
	if (!Knows(SpellId))
	{
		return;
	}
	const EEwigfelsCastFailReason Reason = CanCast(SpellId);
	if (Reason != EEwigfelsCastFailReason::None)
	{
		// Busy bei Ketten-Weisen nicht melden: Spieler hämmert die Taste, das ist gewollt
		if (Reason != EEwigfelsCastFailReason::Busy)
		{
			OnCastFailed.Broadcast(SpellId, Reason);
		}
		return;
	}
	const FVector AimPoint = ComputeLocalAimPoint();
	AActor* Target = AimTarget.Get();

	// Vorhersage: eigener Client spielt Ausholen sofort (nicht auf dem Server, der macht das in CastSpell)
	if (!GetOwner()->HasAuthority())
	{
		if (const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId))
		{
			const uint8 Chain = NextChainIndex(*Spell, CastState.SpellId, CastState.ChainIndex, CastState.ReleaseTime, Now());
			bHasPrediction = true;
			PredictedSerial = CastState.Serial + 1;
			OnCastStarted.Broadcast(SpellId, Chain, Spell->CastTime);
		}
	}
	Server_Cast(SpellId, AimPoint, Target);
}

void UEwigfelsSpellCasterComponent::Server_Cast_Implementation(FName SpellId, FVector_NetQuantize AimPoint, AActor* Target)
{
	const EEwigfelsCastFailReason Reason = CastSpell(SpellId, AimPoint, Target);
	if (Reason != EEwigfelsCastFailReason::None)
	{
		Client_CastRejected(SpellId, Reason);
	}
}

void UEwigfelsSpellCasterComponent::Client_CastRejected_Implementation(FName SpellId, EEwigfelsCastFailReason Reason)
{
	bHasPrediction = false;
	if (Reason != EEwigfelsCastFailReason::Busy)
	{
		OnCastFailed.Broadcast(SpellId, Reason);
	}
}

void UEwigfelsSpellCasterComponent::RequestShield(bool bUp)
{
	if (bUp == bShieldUp || (bUp && !Knows(ShieldSpell)))
	{
		return;
	}
	if (!GetOwner()->HasAuthority())
	{
		OnShieldChanged.Broadcast(bUp); // Vorhersage für Animation
	}
	Server_SetShield(bUp);
}

void UEwigfelsSpellCasterComponent::Server_SetShield_Implementation(bool bUp)
{
	SetShieldServer(bUp && !bWorldMagicOnly && Knows(ShieldSpell));
}

// ---------------------------------------------------------------------------
// Server: Wirken

EEwigfelsCastFailReason UEwigfelsSpellCasterComponent::CastSpell(FName SpellId, FVector AimPoint, AActor* Target)
{
	return CastSpellInternal(SpellId, AimPoint, Target, false);
}

void UEwigfelsSpellCasterComponent::SetWorldMagicOnly(bool bOnly)
{
	bWorldMagicOnly = bOnly;
	if (bOnly && bShieldUp)
	{
		SetShieldServer(false);
	}
}

EEwigfelsCastFailReason UEwigfelsSpellCasterComponent::CastFromWorld(FName SpellId)
{
	const AActor* Owner = GetOwner();
	return Owner ? CastSpellInternal(SpellId, Owner->GetActorLocation() + Owner->GetActorForwardVector() * 100.f, nullptr, true)
		: EEwigfelsCastFailReason::CannotAct;
}

EEwigfelsCastFailReason UEwigfelsSpellCasterComponent::CastSpellInternal(FName SpellId, FVector AimPoint, AActor* Target, bool bSkipLoadoutCheck)
{
	AActor* Owner = GetOwner();
	if (!Owner || !Owner->HasAuthority())
	{
		return EEwigfelsCastFailReason::CannotAct;
	}
	if (bWorldMagicOnly && !bSkipLoadoutCheck)
	{
		return EEwigfelsCastFailReason::CannotAct;
	}
	const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId);
	if (!Spell)
	{
		return EEwigfelsCastFailReason::UnknownSpell;
	}
	// Spieler dürfen nur Weisen aus ihrer Belegung wirken; KI und Konter rufen CastSpell direkt (ohne Server_Cast)
	const APawn* Pawn = Cast<APawn>(Owner);
	if (!bSkipLoadoutCheck && Pawn && Pawn->IsPlayerControlled() && ((!Loadout.Contains(SpellId) && SpellId != BasicSpell) || !Knows(SpellId)))
	{
		return EEwigfelsCastFailReason::NotInLoadout;
	}
	if (Spell->Delivery.Type == EEwigfelsSpellDelivery::Shield)
	{
		SetShieldServer(true);
		return EEwigfelsCastFailReason::None;
	}
	const EEwigfelsCastFailReason Reason = CanCast(SpellId);
	if (Reason != EEwigfelsCastFailReason::None)
	{
		return Reason;
	}
	if (IsRecastReady(SpellId) && TryRecast(*Spell))
	{
		return EEwigfelsCastFailReason::None;
	}

	// Schild senkt sich beim Wirken
	if (bShieldUp)
	{
		SetShieldServer(false);
	}

	const float T = Now();
	const float Speed = GetCombat() ? GetCombat()->GetActionSpeedMultiplier() : 1.f;
	float CastTime = Spell->CastTime / Speed;
	float Recovery = Spell->Recovery / Speed;
	float Cooldown = Spell->Cooldown;
	if (GetCombat() && GetCombat()->GetTeam() == EEwigfelsTeam::Enemy)
	{
		const AEwigfelsEnemy* Enemy = Cast<AEwigfelsEnemy>(GetOwner());
		const FEwigfelsCreatureDef* Def = Enemy ? Enemy->GetCreatureDef() : nullptr;
		const FEwigfelsDifficulty Level = FEwigfelsDifficulty::Get();
		CastTime = Level.WarningFor(CastTime, Def && Def->Phases.Num() > 0);
		Recovery *= Level.Pause;
		Cooldown *= Level.Pause;
	}

	SpendAtem(Spell->Cost);
	if (Cooldown > 0.f)
	{
		FEwigfelsSpellCooldown* Cd = Cooldowns.FindByPredicate([SpellId](const FEwigfelsSpellCooldown& C) { return C.SpellId == SpellId; });
		if (!Cd)
		{
			Cd = &Cooldowns.AddDefaulted_GetRef();
			Cd->SpellId = SpellId;
		}
		Cd->ReadyTime = T + Cooldown;
	}

	const uint8 Chain = NextChainIndex(*Spell, CastState.SpellId, CastState.ChainIndex, CastState.ReleaseTime, T);
	CastState.SpellId = SpellId;
	CastState.StartTime = T;
	CastState.ReleaseTime = T + CastTime;
	CastState.BusyUntil = T + CastTime + Recovery;
	CastState.ChainIndex = Chain;
	CastState.Serial++;

	PendingHand = EwigfelsSpells::CastHandFor(*Spell, Chain);
	const FVector Origin = GetCastOriginForHand(PendingHand);
	if (FVector::DistSquared(Origin, AimPoint) > FMath::Square(MaxAimDistance))
	{
		AimPoint = Origin + (AimPoint - Origin).GetSafeNormal() * MaxAimDistance;
	}
	PendingSpell = SpellId;
	PendingAimPoint = AimPoint;
	PendingTarget = Target;

	OnCastStarted.Broadcast(SpellId, Chain, CastTime);

	if (CastTime <= KINDA_SMALL_NUMBER)
	{
		ReleaseSpell(SpellId, Chain);
	}
	else
	{
		FTimerDelegate Delegate = FTimerDelegate::CreateUObject(this, &UEwigfelsSpellCasterComponent::ReleaseSpell, SpellId, Chain);
		GetWorld()->GetTimerManager().SetTimer(ReleaseTimer, Delegate, CastTime, false);
	}
	return EEwigfelsCastFailReason::None;
}

void UEwigfelsSpellCasterComponent::InterruptCast()
{
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	if (GetWorld()->GetTimerManager().IsTimerActive(ReleaseTimer))
	{
		GetWorld()->GetTimerManager().ClearTimer(ReleaseTimer);
		CastState.BusyUntil = Now();
		CastState.SpellId = NAME_None;
		CastState.Serial++;
		PendingSpell = NAME_None;
	}
}

void UEwigfelsSpellCasterComponent::ReleaseSpell(FName SpellId, uint8 ChainIndex)
{
	const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId);
	const UEwigfelsCombatComponent* Combat = GetCombat();
	if (!Spell || PendingSpell != SpellId || (Combat && Combat->IsDead()))
	{
		return;
	}
	PendingSpell = NAME_None;

	const FVector Origin = GetCastOriginForHand(PendingHand);
	// Zielt das Lock-On-Ziel noch? Dann darauf (Brusthöhe), sonst auf den Zielpunkt
	FVector AimPoint = PendingAimPoint;
	if (const AActor* Target = PendingTarget.Get())
	{
		AimPoint = Target->GetActorLocation();
	}
	FVector Direction = (AimPoint - Origin).GetSafeNormal();
	if (Direction.IsNearlyZero())
	{
		Direction = GetOwner()->GetActorForwardVector();
	}
	ExecuteDelivery(*Spell, ChainIndex, Origin, Direction, AimPoint);
}

void UEwigfelsSpellCasterComponent::SpawnSpellProjectile(const FEwigfelsSpellDef& Spell, bool bChainEnd, const FVector& Origin, const FVector& Direction)
{
	AActor* Owner = GetOwner();
	const FTransform SpawnTM(Direction.Rotation(), Origin);
	AEwigfelsSpellProjectile* Projectile = GetWorld()->SpawnActorDeferred<AEwigfelsSpellProjectile>(
		AEwigfelsSpellProjectile::StaticClass(), SpawnTM, Owner, Cast<APawn>(Owner), ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (Projectile)
	{
		Projectile->InitSpell(Spell.Id, bChainEnd, PendingTarget.Get());
		UGameplayStatics::FinishSpawningActor(Projectile, SpawnTM);
	}
}

void UEwigfelsSpellCasterComponent::FireBurstShot(FName SpellId, bool bChainEnd, int32 ShotIndex)
{
	const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId);
	const UEwigfelsCombatComponent* Combat = GetCombat();
	if (!Spell || !GetOwner() || (Combat && (Combat->IsDead() || !Combat->CanAct())))
	{
		return; // Salve bricht ab, wenn die Zaubernde fällt oder betäubt wird
	}
	// Jeder Schuss zielt neu (Lock-On-Ziel oder Blickrichtung), abwechselnd aus beiden Händen
	const FVector Origin = GetCastOrigin(Spell->bTwoHanded);
	FVector AimPoint = PendingTarget.IsValid() ? PendingTarget->GetActorLocation() : ComputeLocalAimPoint();
	FVector Direction = (AimPoint - Origin).GetSafeNormal();
	if (Direction.IsNearlyZero())
	{
		Direction = GetOwner()->GetActorForwardVector();
	}
	if (Spell->Delivery.Spread > 0.f)
	{
		Direction = FMath::VRandCone(Direction, FMath::DegreesToRadians(Spell->Delivery.Spread));
	}
	const bool bLast = ShotIndex + 1 >= Spell->Delivery.Burst;
	SpawnSpellProjectile(*Spell, bChainEnd && bLast, Origin, Direction);
	Multicast_SpellReleased(Spell->Id, Origin, Direction);
	if (!bLast)
	{
		FTimerHandle Handle;
		GetWorld()->GetTimerManager().SetTimer(Handle,
			FTimerDelegate::CreateUObject(this, &UEwigfelsSpellCasterComponent::FireBurstShot, SpellId, bChainEnd, ShotIndex + 1),
			Spell->Delivery.BurstInterval, false);
	}
}

float UEwigfelsSpellCasterComponent::ReachOf(const FEwigfelsSpellDef& Spell) const
{
	const AActor* Target = PendingTarget.Get();
	const UEwigfelsCombatComponent* Combat = GetCombat();
	const bool bSure = Target && Combat && Combat->GetTeam() == EEwigfelsTeam::Player;
	return bSure ? FMath::Max(Spell.Delivery.Range, FVector::Dist(Target->GetActorLocation(), GetOwner()->GetActorLocation()) + 100.f) : Spell.Delivery.Range;
}

FVector UEwigfelsSpellCasterComponent::ResolveGroundPoint(const FEwigfelsSpellDef& Spell, const FVector& AimPoint) const
{
	const AActor* Owner = GetOwner();
	const FVector From = Owner->GetActorLocation();
	FVector Flat = AimPoint - From;
	Flat.Z = 0.f;
	const float Reach = ReachOf(Spell);
	if (Flat.Size() > Reach)
	{
		Flat = Flat.GetSafeNormal() * Reach;
	}
	FVector Point = From + Flat;
	Point.Z = AimPoint.Z;
	// Auf den Boden legen: von oben nach unten suchen
	FHitResult Floor;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsGroundSpell), false, Owner);
	const FVector Top(Point.X, Point.Y, FMath::Max(Point.Z, From.Z) + 400.f);
	const FVector Bottom(Point.X, Point.Y, FMath::Min(Point.Z, From.Z) - 1500.f);
	// Nur feste Welt: ein Kanal-Strahl bliebe auf dem Kopf der anvisierten Figur liegen
	if (GetWorld()->LineTraceSingleByObjectType(Floor, Top, Bottom, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
	{
		return Floor.ImpactPoint;
	}
	return FVector(Point.X, Point.Y, From.Z - 90.f);
}

void UEwigfelsSpellCasterComponent::GroundTick(FName SpellId, FVector Point, int32 TickIndex)
{
	const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId);
	AActor* Owner = GetOwner();
	if (!Spell || !Owner)
	{
		return;
	}
	// Ziele bis Hüfthöhe über dem Boden-Kreis
	const FVector Center = Point + FVector(0.f, 0.f, 60.f);
	for (AActor* Target : EwigfelsSpellEffects::GatherSphere(Owner, Center, Spell->Delivery.Radius))
	{
		FEwigfelsSpellHit Hit;
		Hit.Caster = Owner;
		Hit.Target = Target;
		Hit.Location = Target->GetActorLocation();
		Hit.Direction = (Target->GetActorLocation() - Point).GetSafeNormal2D();
		Hit.bChainEnd = TickIndex + 1 >= Spell->Delivery.Ticks;
		EwigfelsSpellEffects::ApplyEffects(*Spell, Spell->Effects, Hit);
	}
	Multicast_GroundFx(SpellId, Point, static_cast<int8>(FMath::Min(TickIndex, 127)));
	if (TickIndex + 1 < Spell->Delivery.Ticks)
	{
		FTimerHandle Handle;
		GetWorld()->GetTimerManager().SetTimer(Handle,
			FTimerDelegate::CreateUObject(this, &UEwigfelsSpellCasterComponent::GroundTick, SpellId, Point, TickIndex + 1),
			Spell->Delivery.TickInterval, false);
	}
}

void UEwigfelsSpellCasterComponent::Multicast_GroundFx_Implementation(FName SpellId, FVector_NetQuantize Location, int8 Tick)
{
	if (const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId))
	{
		EwigfelsSpellVisuals::PlayGround(GetWorld(), *Spell, Location, Tick);
	}
}

void UEwigfelsSpellCasterComponent::ExecuteDelivery(const FEwigfelsSpellDef& Spell, uint8 ChainIndex, const FVector& Origin, const FVector& Direction,
	const FVector& AimPoint)
{
	AActor* Owner = GetOwner();
	UWorld* World = GetWorld();
	const bool bChainEnd = ChainIndex + 1 >= Spell.Delivery.Chain;
	LeaveStealth(Spell);
	AEwigfelsSpellObject::HandleSpell(Owner, Spell, AimPoint);
	if (UEwigfelsCombatComponent* Combat = GetCombat(); Combat && Combat->GetTeam() == EEwigfelsTeam::Player)
	{
		AEwigfelsThrowable::HandleSpell(Owner, Spell, Direction, PendingTarget.Get());
		// Quest-Ziel {kind: cast, target: Katalog-Nummer oder id}
		const APawn* Pawn = Cast<APawn>(Owner);
		if (UEwigfelsQuestSubsystem* Quests = Pawn && Pawn->IsPlayerControlled() && World->GetGameInstance()
			? World->GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr)
		{
			Quests->ReportEvent(TEXT("cast"), Spell.Id.ToString());
			if (!Spell.CatalogId.IsNone())
			{
				Quests->ReportEvent(TEXT("cast"), Spell.CatalogId.ToString());
			}
		}
	}

	switch (Spell.Delivery.Type)
	{
	case EEwigfelsSpellDelivery::Projectile:
		if (Spell.Delivery.Burst > 1)
		{
			FireBurstShot(Spell.Id, bChainEnd, 0);
			return; // jeder Schuss meldet sich selbst (Multicast_SpellReleased)
		}
		SpawnSpellProjectile(Spell, bChainEnd, Origin, Direction);
		break;
	case EEwigfelsSpellDelivery::Cone:
	{
		const FVector Flat = FVector(Direction.X, Direction.Y, 0.f).GetSafeNormal();
		const FVector ConeOrigin = Owner->GetActorLocation();
		for (AActor* Target : EwigfelsSpellEffects::GatherCone(Owner, ConeOrigin, Flat, ReachOf(Spell), Spell.Delivery.Angle))
		{
			FEwigfelsSpellHit Hit;
			Hit.Caster = Owner;
			Hit.Target = Target;
			Hit.Location = Target->GetActorLocation();
			Hit.Direction = (Target->GetActorLocation() - ConeOrigin).GetSafeNormal2D();
			Hit.bChainEnd = bChainEnd;
			EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit);
		}
		break;
	}
	case EEwigfelsSpellDelivery::Area:
	{
		const FVector Center = Owner->GetActorLocation();
		for (AActor* Target : EwigfelsSpellEffects::GatherSphere(Owner, Center, Spell.Delivery.Radius))
		{
			FEwigfelsSpellHit Hit;
			Hit.Caster = Owner;
			Hit.Target = Target;
			Hit.Location = Target->GetActorLocation();
			Hit.Direction = (Target->GetActorLocation() - Center).GetSafeNormal2D();
			EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit);
		}
		break;
	}
	case EEwigfelsSpellDelivery::Self:
	{
		FEwigfelsSpellHit Hit;
		Hit.Caster = Owner;
		Hit.Target = Owner;
		Hit.Location = Owner->GetActorLocation();
		EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit);
		break;
	}
	case EEwigfelsSpellDelivery::Ally:
	{
		FEwigfelsSpellHit Hit;
		Hit.Caster = Owner;
		Hit.Target = EwigfelsSpellEffects::FindAlly(Owner, Direction, Spell.Delivery.Range);
		Hit.Location = Hit.Target->GetActorLocation();
		EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit);
		break;
	}
	case EEwigfelsSpellDelivery::Object:
	{
		const FVector Point = ResolveGroundPoint(Spell, AimPoint);
		Multicast_GroundFx(Spell.Id, Point, -1);
		AEwigfelsSpellObject::Place(Owner, Spell, Point);
		for (AActor* Target : Spell.Effects.Num() ? EwigfelsSpellEffects::GatherSphere(Owner, Point + FVector(0.0, 0.0, 90.0), Spell.Delivery.Radius) : TArray<AActor*>())
		{
			FEwigfelsSpellHit Hit;
			Hit.Caster = Owner;
			Hit.Target = Target;
			Hit.Location = Target->GetActorLocation();
			EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit);
		}
		break;
	}
	case EEwigfelsSpellDelivery::Touch:
	{
		FVector End;
		const bool bHit = UEwigfelsSpellTargetComponent::Touch(Owner, Spell, Direction, PendingTarget.Get(), End);
		Multicast_BeamFired(Spell.Id, Origin, End, -Direction, bHit, 0);
		break;
	}
	case EEwigfelsSpellDelivery::Beam:
	{
		FVector End;
		FVector Normal;
		const TArray<AActor*> Targets = EwigfelsSpellEffects::TraceBeam(Owner, Origin, Direction, ReachOf(Spell),
			Spell.Delivery.Radius, 1 + Spell.Delivery.Pierce, End, Normal);
		for (AActor* Target : Targets)
		{
			FEwigfelsSpellHit Hit;
			Hit.Caster = Owner;
			Hit.Target = Target;
			Hit.Location = FMath::ClosestPointOnSegment(Target->GetActorLocation(), Origin, End);
			Hit.Direction = Direction;
			Hit.bChainEnd = bChainEnd;
			EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit);
			ApplyHitStop(Target, bChainEnd ? 0.09f : 0.05f);
		}
		Multicast_BeamFired(Spell.Id, Origin, End, Normal, Targets.Num() > 0, ChainIndex);
		if (Spell.Delivery.Bounces > 0 && Targets.Num() > 0)
		{
			BounceBeam(Spell, Targets.Last(), Targets);
		}
		break;
	}
	case EEwigfelsSpellDelivery::Ground:
	{
		// Vorhalten: der Kreis liegt dort, wo das Ziel beim Einschlag steht
		const FVector Lead = PendingTarget.IsValid() ? PendingTarget->GetVelocity() * FMath::Min(Spell.Delivery.Delay, 1.f) : FVector::ZeroVector;
		const FVector Point = ResolveGroundPoint(Spell, AimPoint + FVector(Lead.X, Lead.Y, 0.0));
		Multicast_GroundFx(Spell.Id, Point, -1);
		if (Spell.Delivery.Delay <= 0.f)
		{
			GroundTick(Spell.Id, Point, 0);
		}
		else
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle,
				FTimerDelegate::CreateUObject(this, &UEwigfelsSpellCasterComponent::GroundTick, Spell.Id, Point, 0), Spell.Delivery.Delay, false);
		}
		break;
	}
	case EEwigfelsSpellDelivery::Shield:
		break;
	}

	Multicast_SpellReleased(Spell.Id, Origin, Direction);
}

void UEwigfelsSpellCasterComponent::StartLock(UEwigfelsSpellTargetComponent* Lock)
{
	OpenLock = Lock;
	Client_OpenLock(Lock);
}

void UEwigfelsSpellCasterComponent::Client_OpenLock_Implementation(UEwigfelsSpellTargetComponent* Lock)
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* PC = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	const ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
	if (UEwigfelsRuneLockSubsystem* Runes = LP ? LP->GetSubsystem<UEwigfelsRuneLockSubsystem>() : nullptr)
	{
		Runes->Open(this, Lock);
	}
}

void UEwigfelsSpellCasterComponent::Server_LockSolved_Implementation(UEwigfelsSpellTargetComponent* Lock)
{
	if (Lock && Lock == OpenLock.Get() && FVector::Dist(Lock->GetOwner()->GetActorLocation(), GetOwner()->GetActorLocation()) < 1500.f)
	{
		OpenLock.Reset();
		Lock->Unlock();
	}
}

void UEwigfelsSpellCasterComponent::LeaveStealth(const FEwigfelsSpellDef& Spell)
{
	UEwigfelsCombatComponent* Combat = GetCombat();
	const FEwigfelsStatusDef* Veil = Combat && Spell.Delivery.Type != EEwigfelsSpellDelivery::Self && Spell.Delivery.Type != EEwigfelsSpellDelivery::Object && Spell.Delivery.Type != EEwigfelsSpellDelivery::Touch
		? Combat->FindStatusWhere([](const FEwigfelsStatusDef& Def) { return Def.bHidden; }) : nullptr;
	if (Veil)
	{
		AmbushMultiplier = Veil->AmbushMultiplier;
		AmbushUntil = GetWorld()->GetTimeSeconds() + 2.f; // so lange darf das Geschoss unterwegs sein
		Combat->RemoveStatus(Veil->Id);
	}
}

float UEwigfelsSpellCasterComponent::ConsumeAmbush()
{
	const float T = GetWorld()->GetTimeSeconds();
	if (T > AmbushUntil)
	{
		return 1.f;
	}
	AmbushUntil = T; // alle Ziele desselben Schlags zählen noch, danach ist es vorbei
	return AmbushMultiplier;
}

void UEwigfelsSpellCasterComponent::BounceBeam(const FEwigfelsSpellDef& Spell, AActor* FirstTarget, const TArray<AActor*>& AlreadyHit)
{
	// Kettenblitz: vom Ziel zum nächsten noch nicht getroffenen Gegner springen (Sturmweise)
	AActor* Owner = GetOwner();
	TArray<AActor*> Hit = AlreadyHit;
	AActor* From = FirstTarget;
	for (int32 Jump = 0; Jump < Spell.Delivery.Bounces && From; ++Jump)
	{
		const FVector FromLoc = From->GetActorLocation();
		AActor* Best = nullptr;
		float BestDist = TNumericLimits<float>::Max();
		for (AActor* Candidate : EwigfelsSpellEffects::GatherSphere(Owner, FromLoc, Spell.Delivery.BounceRange, From))
		{
			const float D = FVector::DistSquared(FromLoc, Candidate->GetActorLocation());
			if (!Hit.Contains(Candidate) && D < BestDist)
			{
				Best = Candidate;
				BestDist = D;
			}
		}
		if (!Best)
		{
			break;
		}
		const FVector ToLoc = Best->GetActorLocation();
		FEwigfelsSpellHit HitInfo;
		HitInfo.Caster = Owner;
		HitInfo.Target = Best;
		HitInfo.Location = ToLoc;
		HitInfo.Direction = (ToLoc - FromLoc).GetSafeNormal();
		EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, HitInfo);
		ApplyHitStop(Best, 0.05f);
		Multicast_BeamFired(Spell.Id, FromLoc, ToLoc, -HitInfo.Direction, true, 0);
		Hit.Add(Best);
		From = Best;
	}
}

bool UEwigfelsSpellCasterComponent::IsRecastReady(FName SpellId) const
{
	return !SpellId.IsNone() && RecastSpell == SpellId && Now() < RecastUntil;
}

void UEwigfelsSpellCasterComponent::NotifyHeldTarget(FName SpellId, AActor* Target, float Seconds)
{
	const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId);
	if (!Spell || Spell->RecastWindow <= 0.f || !GetOwner()->HasAuthority())
	{
		return;
	}
	if (RecastSpell != SpellId || Now() >= RecastUntil)
	{
		RecastTargets.Reset();
	}
	RecastTargets.AddUnique(Target);
	RecastSpell = SpellId;
	RecastUntil = Now() + FMath::Min(Seconds, Spell->RecastWindow);
}

bool UEwigfelsSpellCasterComponent::TryRecast(const FEwigfelsSpellDef& Spell)
{
	AActor* Owner = GetOwner();
	TArray<AActor*> Targets;
	for (const TWeakObjectPtr<AActor>& Weak : RecastTargets)
	{
		AActor* A = Weak.Get();
		const UEwigfelsForcedMotionComponent* Motion = A ? A->FindComponentByClass<UEwigfelsForcedMotionComponent>() : nullptr;
		if (Motion && Motion->IsHeldBy(Owner, Spell.Id))
		{
			Targets.Add(A);
		}
	}
	RecastSpell = NAME_None;
	RecastUntil = 0.f;
	RecastTargets.Reset();
	if (Targets.Num() == 0)
	{
		return false; // niemand mehr gehalten → normales Wirken
	}

	const float T = Now();
	CastState.SpellId = Spell.Id;
	CastState.StartTime = T;
	CastState.ReleaseTime = T;
	CastState.BusyUntil = T + Spell.Recovery;
	CastState.ChainIndex = 1; // 1 = Zweitwirkung (Animation: Schmettern)
	CastState.Serial++;
	OnCastStarted.Broadcast(Spell.Id, 1, 0.f);
	for (AActor* Target : Targets)
	{
		FEwigfelsSpellHit Hit;
		Hit.Caster = Owner;
		Hit.Target = Target;
		Hit.Location = Target->GetActorLocation();
		Hit.Direction = (Target->GetActorLocation() - Owner->GetActorLocation()).GetSafeNormal2D();
		EwigfelsSpellEffects::ApplyEffects(Spell, Spell.RecastEffects, Hit);
	}
	return true;
}

void UEwigfelsSpellCasterComponent::BroadcastImpactFx(FName SpellId, const FVector& Location, const FVector& Normal, bool bBig)
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		Multicast_ImpactFx(SpellId, Location, Normal, bBig);
	}
}

void UEwigfelsSpellCasterComponent::Multicast_ImpactFx_Implementation(FName SpellId, FVector_NetQuantize Location,
	FVector_NetQuantizeNormal Normal, bool bBig)
{
	if (const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId))
	{
		EwigfelsSpellVisuals::PlayLandImpact(GetWorld(), *Spell, Location, bBig);
		OnImpactFx.Broadcast(SpellId, Location, Normal, bBig);
	}
}

void UEwigfelsSpellCasterComponent::Multicast_SpellReleased_Implementation(FName SpellId, FVector_NetQuantize Origin, FVector_NetQuantizeNormal Direction)
{
	OnSpellReleased.Broadcast(SpellId, Origin, Direction);
}

void UEwigfelsSpellCasterComponent::ApplyHitStop(AActor* Target, float Seconds)
{
	// Treff-Stopp: das getroffene Ziel friert kurz ein (Wucht-Gefühl). Nur für KI-Ziele auf dem Server,
	// Spielerfiguren nicht (deren Bewegung sagt der Client voraus, ein Stopp nur auf dem Server würde ruckeln).
	const APawn* Pawn = Cast<APawn>(Target);
	if (!Target || !GetOwner()->HasAuthority() || (Pawn && Pawn->IsPlayerControlled()) || Seconds <= 0.f)
	{
		return;
	}
	Target->CustomTimeDilation = 0.03f;
	FTimerHandle Handle;
	TWeakObjectPtr<AActor> Weak(Target);
	GetWorld()->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([Weak]()
	{
		if (AActor* A = Weak.Get())
		{
			A->CustomTimeDilation = 1.f;
		}
	}), Seconds, false);
}

void UEwigfelsSpellCasterComponent::Multicast_BeamFired_Implementation(FName SpellId, FVector_NetQuantize Start, FVector_NetQuantize End,
	FVector_NetQuantizeNormal Normal, bool bHitTarget, uint8 ChainIndex)
{
	if (const FEwigfelsSpellDef* Spell = FindSpellDef(SpellId))
	{
		// Start lokal an den Fingern neu bestimmen: auf Clients steht die Hand minimal anders als auf dem Server
		const FVector LocalStart = GetOwner() ? GetCastOriginForHand(EwigfelsSpells::CastHandFor(*Spell, ChainIndex)) : FVector(Start);
		const FVector From = FVector::DistSquared(LocalStart, Start) < FMath::Square(80.f) ? LocalStart : FVector(Start);
		EwigfelsSpellVisuals::PlayBeam(GetWorld(), *Spell, From, End, Normal, bHitTarget, ChainIndex, GetOwner());
		OnBeamFired.Broadcast(SpellId, From, End, bHitTarget, ChainIndex);
	}
}

void UEwigfelsSpellCasterComponent::OnRep_CastState()
{
	if (CastState.SpellId.IsNone())
	{
		bHasPrediction = false;
		return;
	}
	// Gleiche Wirkung, nur ReleaseTime/BusyUntil geändert (Auslösen per Notify): nicht neu ausholen
	if (CastState.Serial == LastRepSerial)
	{
		return;
	}
	LastRepSerial = CastState.Serial;
	if (bHasPrediction && IsLocallyControlledOwner())
	{
		bHasPrediction = false;
		if (CastState.Serial == PredictedSerial)
		{
			return; // schon lokal gespielt
		}
	}
	const FEwigfelsSpellDef* Spell = FindSpellDef(CastState.SpellId);
	OnCastStarted.Broadcast(CastState.SpellId, CastState.ChainIndex, Spell ? CastState.ReleaseTime - CastState.StartTime : 0.f);
}

// ---------------------------------------------------------------------------
// Atem

void UEwigfelsSpellCasterComponent::SpendAtem(float Amount)
{
	if (Amount <= 0.f)
	{
		return;
	}
	Atem = FMath::Max(0.f, Atem - Amount);
	LastSpendTime = Now();
	OnAtemChanged.Broadcast(Atem, MaxAtem);
}

void UEwigfelsSpellCasterComponent::RestoreAtem(float Amount)
{
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	Atem = FMath::Min(MaxAtem, Atem + Amount);
	OnAtemChanged.Broadcast(Atem, MaxAtem);
}

bool UEwigfelsSpellCasterComponent::TrySpendAtem(float Amount)
{
	if (!GetOwner() || !GetOwner()->HasAuthority() || Atem + KINDA_SMALL_NUMBER < Amount)
	{
		return false;
	}
	SpendAtem(Amount);
	return true;
}

void UEwigfelsSpellCasterComponent::OnRep_Atem()
{
	OnAtemChanged.Broadcast(Atem, MaxAtem);
}

void UEwigfelsSpellCasterComponent::SetLoadout(const TArray<FName>& NewLoadout)
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		Loadout = NewLoadout;
	}
}

void UEwigfelsSpellCasterComponent::RestoreLoadout()
{
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	const UEwigfelsSaveSubsystem* Save = GetPlayerSave();
	if (Save && Save->GetSpellLoadout().Num() > 0)
	{
		Loadout = NormalizeSetLoadout(Save->GetSpellLoadout(), BasicSpell, ShieldSpell);
	}
	else if (const UEwigfelsSpellSubsystem* Spells = GetSpells())
	{
		Loadout = NormalizeSetLoadout(bStoryMagic ? TArray<FName>() : Spells->GetDefaultLoadout(), BasicSpell, ShieldSpell);
	}
	bFreshLoadout = true;
	NextKnownCheck = 0.f;
}

bool UEwigfelsSpellCasterComponent::Knows(FName SpellId) const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return !Pawn || !Pawn->IsPlayerControlled() || KnownSpells.Contains(SpellId);
}

bool UEwigfelsSpellCasterComponent::KnowsCategory(EEwigfelsSpellCategory Category) const
{
	return KnownSpells.ContainsByPredicate([this, Category](FName Id)
	{
		const FEwigfelsSpellDef* Def = FindSpellDef(Id);
		return Def && UEwigfelsCombatComponent::BreaksWard(Def->Category, Category);
	});
}

void UEwigfelsSpellCasterComponent::RefreshKnown()
{
	NextKnownCheck = GetWorld() ? GetWorld()->GetTimeSeconds() + 0.25f : 0.f;
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const UGameInstance* GI = GetWorld() ? GetWorld()->GetGameInstance() : nullptr;
	const UEwigfelsQuestSubsystem* Quests = GI ? GI->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr;
	const UEwigfelsSpellSubsystem* Spells = GetSpells();
	if (!Pawn || !Pawn->IsPlayerControlled() || !Spells)
	{
		return;
	}
	const bool bStory = Quests && EwigfelsSpellLessons::IsStory(*Quests);
	if (bStory != bStoryMagic)
	{
		bStoryMagic = bStory;
		RestoreLoadout();
	}
	if (!bStory)
	{
		// Übungshof und Werkzeug-Läufe: alle spielbaren Weisen
		if (bFreshLoadout)
		{
			KnownSpells = { BasicSpell, ShieldSpell };
			for (const FName Id : Loadout)
			{
				if (!Id.IsNone()) { KnownSpells.AddUnique(Id); }
			}
			for (const FName Id : Spells->GetAllSpellIds())
			{
				const FEwigfelsSpellDef* Def = Spells->FindSpell(Id);
				if (Def && Def->Unlock != FName(TEXT("hidden")) && Def->Kind != FName(TEXT("gegner"))) { KnownSpells.AddUnique(Id); }
			}
			bFreshLoadout = false;
		}
		return;
	}

	const TArray<FName> Before = KnownSpells;
	KnownSpells.Reset();
	for (const FEwigfelsSpellLesson& Lesson : EwigfelsSpellLessons::All())
	{
		if (Spells->FindSpell(Lesson.Spell) && EwigfelsSpellLessons::IsLearned(Lesson, *Quests))
		{
			KnownSpells.AddUnique(Lesson.Spell);
		}
	}
	UEwigfelsSaveSubsystem* Save = GetPlayerSave();
	const bool bKeepSets = bFreshLoadout && Save && Save->GetSpellLoadout().Num() > 0; // der Spieler hat sie so gelegt
	TArray<FName> New;
	for (const FName Id : KnownSpells)
	{
		if (bFreshLoadout ? !bKeepSets : !Before.Contains(Id))
		{
			PlaceLearned(Id);
			New.Add(Id);
		}
	}
	if (New.Num() > 0)
	{
		if (Save) { Save->SetSpellLoadout(Loadout); }
		if (!bFreshLoadout) { Client_SpellsLearned(New); }
	}
	bFreshLoadout = false;
}

void UEwigfelsSpellCasterComponent::PlaceLearned(FName SpellId)
{
	if (SpellId == BasicSpell || SpellId == ShieldSpell || Loadout.Contains(SpellId))
	{
		return;
	}
	for (int32 Index = 2; Index < Loadout.Num(); ++Index)
	{
		if (Loadout[Index].IsNone() || !KnownSpells.Contains(Loadout[Index]))
		{
			Loadout[Index] = SpellId;
			return;
		}
	}
}

void UEwigfelsSpellCasterComponent::Client_SpellsLearned_Implementation(const TArray<FName>& SpellIds)
{
	AEwigfelsCharacter* Character = Cast<AEwigfelsCharacter>(GetOwner());
	TArray<FText> Names;
	FText Who;
	FLinearColor Color = FLinearColor::White;
	for (const FName Id : SpellIds)
	{
		const FEwigfelsSpellDef* Def = FindSpellDef(Id);
		if (!Def)
		{
			continue;
		}
		Names.Add(Def->Category == EEwigfelsSpellCategory::None ? Def->Name : FText::Format(LOCTEXT("LearnedKind", "{0} ({1})"), Def->Name, EwigfelsSpells::CategoryName(Def->Category)));
		if (Def->Category != EEwigfelsSpellCategory::None) { Color = EwigfelsSpells::CategoryColor(Def->Category); }
		const FEwigfelsSpellLesson* Lesson = EwigfelsSpellLessons::All().FindByPredicate([Id](const FEwigfelsSpellLesson& L) { return L.Spell == Id; });
		if (Who.IsEmpty() && Lesson) { Who = Lesson->Who; }
	}
	if (Character && Names.Num() > 0)
	{
		Character->ShowMessage(FText::Format(LOCTEXT("Learned", "Neuer Zauber: {0} · {1}"), FText::Join(FText::FromString(TEXT(", ")), Names), Who), Color, 6.f);
	}
}

void UEwigfelsSpellCasterComponent::LearnSpell(FName SpellId)
{
	if (GetOwner() && GetOwner()->HasAuthority() && FindSpellDef(SpellId))
	{
		KnownSpells.AddUnique(SpellId);
	}
}

void UEwigfelsSpellCasterComponent::RequestSetSlot(int32 SetIndex, int32 SlotIndex, FName SpellId)
{
	if (SetIndex < 0 || SetIndex >= SetCount || SlotIndex < 1 || SlotIndex > SlotsPerSet)
	{
		return;
	}
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		Server_SetSetSlot_Implementation(static_cast<uint8>(SetIndex), static_cast<uint8>(SlotIndex), SpellId);
	}
	else
	{
		Server_SetSetSlot(static_cast<uint8>(SetIndex), static_cast<uint8>(SlotIndex), SpellId);
	}
}

void UEwigfelsSpellCasterComponent::Server_SetSetSlot_Implementation(uint8 SetIndex, uint8 SlotIndex, FName SpellId)
{
	if (SetIndex >= SetCount || SlotIndex < 1 || SlotIndex > SlotsPerSet || !KnownSpells.Contains(SpellId)
		|| SpellId == BasicSpell || SpellId == ShieldSpell)
	{
		return;
	}
	if (Loadout.Num() != 2 + SetCount * SlotsPerSet)
	{
		Loadout = NormalizeSetLoadout(Loadout, BasicSpell, ShieldSpell);
	}
	const int32 Target = SetSlotToLoadoutIndex(SetIndex, SlotIndex);
	// Liegt die Weise im selben Set schon auf einem anderen Platz: tauschen
	for (int32 Slot = 1; Slot <= SlotsPerSet; ++Slot)
	{
		const int32 Other = SetSlotToLoadoutIndex(SetIndex, Slot);
		if (Other != Target && Loadout[Other] == SpellId)
		{
			Loadout[Other] = Loadout[Target];
		}
	}
	Loadout[Target] = SpellId;
	if (UEwigfelsSaveSubsystem* Save = GetPlayerSave())
	{
		Save->SetSpellLoadout(Loadout);
	}
}

void UEwigfelsSpellCasterComponent::RequestSelectSet(int32 SetIndex)
{
	if (SetIndex < 0 || SetIndex >= SetCount || SetIndex == ActiveSet)
	{
		return;
	}
	ActiveSet = static_cast<uint8>(SetIndex); // lokal sofort (HUD), Server übernimmt
	if (GetOwner() && !GetOwner()->HasAuthority())
	{
		Server_SelectSet(ActiveSet);
	}
}

void UEwigfelsSpellCasterComponent::Server_SelectSet_Implementation(uint8 SetIndex)
{
	if (SetIndex < SetCount)
	{
		ActiveSet = SetIndex;
	}
}

void UEwigfelsSpellCasterComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	AActor* Owner = GetOwner();
	if (!Owner || !Owner->HasAuthority())
	{
		return;
	}
	if (GetWorld()->GetTimeSeconds() >= NextKnownCheck)
	{
		RefreshKnown();
	}
	const UEwigfelsCombatComponent* Combat = GetCombat();
	if (Combat && Combat->IsDead())
	{
		return;
	}
	// Atem lädt nach kurzer Pause nach, nicht bei erhobenem Schild
	if (!bShieldUp && Atem < MaxAtem && Now() - LastSpendTime >= AtemRegenDelay)
	{
		const float Mult = Combat ? Combat->GetAtemRegenMultiplier() : 1.f;
		Atem = FMath::Min(MaxAtem, Atem + AtemRegenPerSecond * Mult * DeltaTime);
		OnAtemChanged.Broadcast(Atem, MaxAtem);
	}
	// Abgelaufene Abklingzeiten aufräumen (spart Replikation)
	const float T = Now();
	Cooldowns.RemoveAll([T](const FEwigfelsSpellCooldown& C) { return C.ReadyTime <= T; });
}

// ---------------------------------------------------------------------------
// Schild und Parade (Reinklang)

void UEwigfelsSpellCasterComponent::SetShieldServer(bool bUp)
{
	if (bUp)
	{
		// Schild geht immer: laufende Weise bzw. Erholung wird abgebrochen
		if (Now() < CastState.BusyUntil)
		{
			CancelForDefense();
		}
		const UEwigfelsCombatComponent* Combat = GetCombat();
		if ((Combat && !Combat->CanAct()) || !FindSpellDef(ShieldSpell))
		{
			bUp = false;
		}
	}
	if (bUp == bShieldUp)
	{
		return;
	}
	bShieldUp = bUp;
	if (bUp)
	{
		ShieldUpTime = Now();
	}
	OnShieldChanged.Broadcast(bShieldUp);
}

void UEwigfelsSpellCasterComponent::OnRep_ShieldUp()
{
	OnShieldChanged.Broadcast(bShieldUp);
}

EEwigfelsHitResult UEwigfelsSpellCasterComponent::InterceptDamage(FEwigfelsDamageInfo& Info)
{
	const FEwigfelsSpellDef* Shield = FindSpellDef(ShieldSpell);
	AActor* Owner = GetOwner();
	if (!bShieldUp || !Shield || !Owner)
	{
		return EEwigfelsHitResult::Hit;
	}
	// Nur Treffer aus dem vorderen Bogen
	const FVector From = Info.Instigator ? Info.Instigator->GetActorLocation() : Info.HitLocation;
	const FVector ToSource = (From - Owner->GetActorLocation()).GetSafeNormal2D();
	const float CosHalf = FMath::Cos(FMath::DegreesToRadians(ShieldArc * 0.5f));
	if (!ToSource.IsNearlyZero() && FVector::DotProduct(Owner->GetActorForwardVector(), ToSource) < CosHalf)
	{
		return EEwigfelsHitResult::Hit;
	}

	const FEwigfelsSpellDeliveryDef& D = Shield->Delivery;
	if (IsWithinParryWindow(ShieldUpTime, Now(), D.ParryWindow * FEwigfelsDifficulty::Get().Parry))
	{
		// Reinklang!
		AActor* Attacker = Info.Instigator;
		FEwigfelsSpellHit Self;
		Self.Caster = Owner;
		Self.Target = Owner;
		Self.Location = Info.HitLocation;
		EwigfelsSpellEffects::ApplyEffects(*Shield, Shield->OnParry, Self, Attacker);
		if (!Shield->CounterSpell.IsNone() && Attacker && UEwigfelsCombatComponent::AreHostile(Owner, Attacker))
		{
			// Konter darf trotz Erholung raus: Busy kurz freigeben
			CastState.BusyUntil = 0.f;
			CastSpellInternal(Shield->CounterSpell, Attacker->GetActorLocation(), Attacker, true);
		}
		Multicast_Parried(Attacker, Info.HitLocation);
		// Quest-Ziel {kind: custom, target: Reinklang_Erfolg}
		const APawn* Pawn = Cast<APawn>(Owner);
		if (UEwigfelsQuestSubsystem* Quests = Pawn && Pawn->IsPlayerControlled() && GetWorld()->GetGameInstance()
			? GetWorld()->GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr)
		{
			Quests->ReportEvent(TEXT("custom"), TEXT("Reinklang_Erfolg"));
		}
		return EEwigfelsHitResult::Parried;
	}

	const float AtemCost = Info.Amount * D.BlockAtemPerDamage;
	if (Atem < AtemCost)
	{
		// Schild bricht: Atem leer, voller Schaden, kurz taumeln
		SpendAtem(Atem);
		SetShieldServer(false);
		if (UEwigfelsCombatComponent* Combat = GetCombat())
		{
			Combat->Stagger(0.6f);
		}
		return EEwigfelsHitResult::Hit;
	}
	SpendAtem(AtemCost);
	Info.Amount *= D.BlockDamageMultiplier;
	return EEwigfelsHitResult::Blocked;
}

void UEwigfelsSpellCasterComponent::Multicast_Parried_Implementation(AActor* Attacker, FVector_NetQuantize Location)
{
	OnParried.Broadcast(Attacker, Location);

	// Zeitlupe nur im Einzelspiel: Im Koop würde globale Zeitdehnung alle Spieler treffen
	UWorld* World = GetWorld();
	if (bParrySlowMotion && World && World->GetNetMode() == NM_Standalone)
	{
		UGameplayStatics::SetGlobalTimeDilation(World, 0.25f);
		FTimerHandle Restore;
		TWeakObjectPtr<UWorld> WeakWorld = World;
		// 0,3 s echte Zeit = 0,075 s Spielzeit bei 0,25
		World->GetTimerManager().SetTimer(Restore, FTimerDelegate::CreateLambda([WeakWorld]()
		{
			if (UWorld* W = WeakWorld.Get())
			{
				UGameplayStatics::SetGlobalTimeDilation(W, 1.f);
			}
		}), 0.3f * 0.25f, false);
	}
}

void UEwigfelsSpellCasterComponent::CancelForDefense()
{
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	InterruptCast();
	if (Now() < CastState.BusyUntil)
	{
		// SpellId leer, damit OnRep_CastState keine Animation neu startet
		CastState.BusyUntil = Now();
		CastState.SpellId = NAME_None;
		CastState.Serial++;
		PendingSpell = NAME_None;
	}
}

#undef LOCTEXT_NAMESPACE
