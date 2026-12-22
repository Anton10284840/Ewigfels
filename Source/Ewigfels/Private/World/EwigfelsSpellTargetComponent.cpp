// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsSpellTargetComponent.h"
#include "Ewigfels.h"
#include "Character/EwigfelsCharacter.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "EwigfelsLanguage.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "World/EwigfelsMemoryFigure.h"
#include "World/EwigfelsThrowable.h"
#include "WorldState/EwigfelsWorldStateSubsystem.h"
#include "Components/PrimitiveComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TimerManager.h"
#include "UObject/UObjectIterator.h"

namespace
{
	const FName TagWhole(TEXT("Ganz"));
	const FName TagBroken(TEXT("Kaputt"));
	constexpr float MemoryLineSeconds = 3.6f;

	FVector ReadMemoryVector(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		return Obj->TryGetArrayField(Field, A) && A->Num() == 3
			? FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber()) : FVector::ZeroVector;
	}
}

// ---------------------------------------------------------------------------
// Erinnerungen

bool FEwigfelsMemoryDef::Parse(const FString& JsonText, TMap<FName, FEwigfelsMemoryDef>& Out, FString& OutError)
{
	Out.Reset();
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid() || !Root->TryGetArrayField(TEXT("memories"), List))
	{
		OutError = TEXT("kein gueltiges JSON oder 'memories' fehlt: ") + Reader->GetErrorMessage();
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *List)
	{
		const TSharedPtr<FJsonObject>* O = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* Items = nullptr;
		FString Id;
		if (!Value->TryGetObject(O) || !(*O)->TryGetStringField(TEXT("id"), Id) || !(*O)->TryGetArrayField(TEXT("lines"), Items))
		{
			OutError = TEXT("memories: Eintrag ohne id oder lines");
			return false;
		}
		FEwigfelsMemoryDef& Def = Out.Add(FName(*Id));
		for (const TSharedPtr<FJsonValue>& Line : *Items)
		{
			Def.Lines.Add(EwigfelsLanguage::TextFromJson(Line));
		}
		if ((*O)->TryGetArrayField(TEXT("figures"), Items))
		{
			for (const TSharedPtr<FJsonValue>& Item : *Items)
			{
				const TSharedPtr<FJsonObject>* F = nullptr;
				if (Item->TryGetObject(F))
				{
					FFigure& Figure = Def.Figures.AddDefaulted_GetRef();
					Figure.From = ReadMemoryVector(*F, TEXT("from"));
					Figure.To = (*F)->HasField(TEXT("to")) ? ReadMemoryVector(*F, TEXT("to")) : Figure.From;
					double Height = 1.0;
					(*F)->TryGetNumberField(TEXT("height"), Height);
					Figure.Height = static_cast<float>(Height);
				}
			}
		}
	}
	return true;
}

const FEwigfelsMemoryDef* FEwigfelsMemoryDef::Find(FName Id)
{
	static TMap<FName, FEwigfelsMemoryDef> All;
	static bool bLoaded = false;
	if (!bLoaded)
	{
		bLoaded = true;
		FString Text;
		FString Error;
		const FString File = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("World"), TEXT("Erinnerungen.json"));
		if (!FFileHelper::LoadFileToString(Text, *File) || !Parse(Text, All, Error))
		{
			UE_LOG(LogEwigfels, Error, TEXT("Erinnerungen.json: %s"), *Error);
		}
	}
	return All.Find(Id);
}

// ---------------------------------------------------------------------------

UEwigfelsSpellTargetComponent::UEwigfelsSpellTargetComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UEwigfelsSpellTargetComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UEwigfelsSpellTargetComponent, bBroken);
	DOREPLIFETIME(UEwigfelsSpellTargetComponent, bLocked);
	DOREPLIFETIME(UEwigfelsSpellTargetComponent, TargetScale);
}

void UEwigfelsSpellTargetComponent::BeginPlay()
{
	Super::BeginPlay();
	StartTransform = GetOwner()->GetActorTransform();
	USceneComponent* Root = GetOwner()->GetRootComponent();
	if (bResizable && Root)
	{
		Root->SetMobility(EComponentMobility::Movable);
	}
	if (GetOwner()->HasAuthority())
	{
		ReadSavedState();
		UGameInstance* GI = GetWorld()->GetGameInstance();
		if (UEwigfelsWorldStateSubsystem* State = GI && !ObjectId.IsNone() ? GI->GetSubsystem<UEwigfelsWorldStateSubsystem>() : nullptr)
		{
			State->OnStateReplaced.AddUObject(this, &UEwigfelsSpellTargetComponent::ReadSavedState);
		}
	}
	ShowParts();
}

void UEwigfelsSpellTargetComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorld()->GetTimerManager().ClearAllTimersForObject(this);
	Super::EndPlay(EndPlayReason);
}

void UEwigfelsSpellTargetComponent::ReadSavedState()
{
	const UGameInstance* GI = GetWorld()->GetGameInstance();
	const UEwigfelsWorldStateSubsystem* State = GI ? GI->GetSubsystem<UEwigfelsWorldStateSubsystem>() : nullptr;
	if (!State || ObjectId.IsNone())
	{
		return;
	}
	auto IsSet = [&](const TCHAR* Suffix) { return State->GetValue(EEwigfelsStateDomain::Flag, FName(*(ObjectId.ToString() + Suffix))) != 0; };
	if (bBroken && IsSet(TEXT("_repariert")))
	{
		SetBroken(false);
	}
	if (bLocked && IsSet(TEXT("_offen")))
	{
		bLocked = false;
		OnRep_Locked();
	}
}

void UEwigfelsSpellTargetComponent::Report(const TCHAR* FlagSuffix) const
{
	const UGameInstance* GI = GetWorld()->GetGameInstance();
	if (!GI || ObjectId.IsNone())
	{
		return;
	}
	if (UEwigfelsWorldStateSubsystem* State = FlagSuffix ? GI->GetSubsystem<UEwigfelsWorldStateSubsystem>() : nullptr)
	{
		State->SetFlag(FName(*(ObjectId.ToString() + FlagSuffix)));
	}
	if (UEwigfelsQuestSubsystem* Quests = GI->GetSubsystem<UEwigfelsQuestSubsystem>())
	{
		Quests->ReportEvent(TEXT("interact"), ObjectId.ToString());
	}
}

// ---------------------------------------------------------------------------
// Zielen

bool UEwigfelsSpellTargetComponent::Accepts(EEwigfelsSpellEffectType Type) const
{
	switch (Type)
	{
	case EEwigfelsSpellEffectType::Levitate: return bLevitates;
	case EEwigfelsSpellEffectType::Repair:   return bBroken && bRepairable;
	case EEwigfelsSpellEffectType::Unlock:   return bLocked;
	case EEwigfelsSpellEffectType::Resize:   return bResizable;
	case EEwigfelsSpellEffectType::Memory:   return !MemoryId.IsNone();
	case EEwigfelsSpellEffectType::Rewind:   return bBroken || bRewindable;
	default:                                 return false;
	}
}

UEwigfelsSpellTargetComponent* UEwigfelsSpellTargetComponent::FindAimed(const AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& Direction)
{
	UEwigfelsSpellTargetComponent* Best = nullptr;
	float BestScore = -1.f;
	for (TObjectIterator<UEwigfelsSpellTargetComponent> It; It; ++It)
	{
		if (It->GetWorld() != Caster->GetWorld() || !It->HasBegunPlay()
			|| !Spell.Effects.ContainsByPredicate([&](const FEwigfelsSpellEffect& E) { return It->Accepts(E.Type); }))
		{
			continue;
		}
		FVector Center;
		FVector Extent;
		It->GetOwner()->GetActorBounds(true, Center, Extent);
		if (Extent.IsNearlyZero())
		{
			Center = It->GetOwner()->GetActorLocation();
		}
		const FVector To = Center - Caster->GetActorLocation();
		const float Dist = FMath::Max(0.f, static_cast<float>(To.Size() - Extent.Size2D()));
		const float Facing = FVector::DotProduct(To.GetSafeNormal2D(), Direction.GetSafeNormal2D());
		// Direkt davor zählt die Blickrichtung kaum
		if (Dist > Spell.Delivery.Range || (Facing < 0.8f && Dist > 180.f))
		{
			continue;
		}
		const float Score = Facing + 1.f - Dist / FMath::Max(1.f, Spell.Delivery.Range) * 0.5f;
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = *It;
		}
	}
	return Best;
}

bool UEwigfelsSpellTargetComponent::Touch(AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& Direction, AActor* LockedTarget, FVector& OutEnd)
{
	const float Range = Spell.Delivery.Range;
	OutEnd = Caster->GetActorLocation() + Direction * Range * 0.5f;
	const bool bThrows = Spell.Effects.ContainsByPredicate([](const FEwigfelsSpellEffect& E) { return E.Type == EEwigfelsSpellEffectType::Levitate; });
	if (bThrows && AEwigfelsThrowable::ThrowHeld(Caster, Direction, LockedTarget, OutEnd))
	{
		return true;
	}
	AActor* Foe = LockedTarget && UEwigfelsCombatComponent::AreHostile(Caster, LockedTarget)
		&& FVector::Dist(Caster->GetActorLocation(), LockedTarget->GetActorLocation()) < Range ? LockedTarget : nullptr;
	// Angepeilter Gegner geht vor, wenn das Siegel mit Gegnern etwas anfangen kann
	const bool bHitsFoes = Spell.Effects.ContainsByPredicate([](const FEwigfelsSpellEffect& E)
	{
		return E.Type == EEwigfelsSpellEffectType::Rewind || E.Type == EEwigfelsSpellEffectType::Transform;
	});
	UEwigfelsSpellTargetComponent* Thing = Foe && bHitsFoes ? nullptr : FindAimed(Caster, Spell, Direction);
	if (Thing)
	{
		FVector Extent;
		Thing->GetOwner()->GetActorBounds(true, OutEnd, Extent);
		for (const FEwigfelsSpellEffect& Effect : Spell.Effects)
		{
			if (Thing->Accepts(Effect.Type))
			{
				Thing->Apply(Effect, Caster);
			}
		}
		Thing->Multicast_Glow(Spell.Visual.GlowColor);
		return true;
	}
	if (!bHitsFoes)
	{
		return false;
	}
	if (!Foe)
	{
		float Best = FLT_MAX;
		for (AActor* Candidate : EwigfelsSpellEffects::GatherCone(Caster, Caster->GetActorLocation(), Direction, Range, 40.f))
		{
			const float Dist = FVector::DistSquared(Caster->GetActorLocation(), Candidate->GetActorLocation());
			if (Dist < Best)
			{
				Best = Dist;
				Foe = Candidate;
			}
		}
	}
	if (!Foe)
	{
		return false;
	}
	OutEnd = Foe->GetActorLocation();
	FEwigfelsSpellHit Hit;
	Hit.Caster = Caster;
	Hit.Target = Foe;
	Hit.Location = OutEnd;
	Hit.Direction = Direction;
	EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit);
	return true;
}

// ---------------------------------------------------------------------------
// Wirken (Server)

void UEwigfelsSpellTargetComponent::Apply(const FEwigfelsSpellEffect& Effect, AActor* Caster)
{
	AActor* Owner = GetOwner();
	if (!Owner->HasAuthority())
	{
		return;
	}
	FTimerManager& Timers = GetWorld()->GetTimerManager();
	switch (Effect.Type)
	{
	case EEwigfelsSpellEffectType::Levitate:
		if (AEwigfelsThrowable* Object = Cast<AEwigfelsThrowable>(Owner); Object && !Object->IsBroken() && !Object->GetHolder())
		{
			Object->Grab(Caster);
		}
		break;

	case EEwigfelsSpellEffectType::Repair:
		Timers.ClearTimer(RewindTimer);
		SetBroken(false);
		Report(TEXT("_repariert"));
		break;

	case EEwigfelsSpellEffectType::Unlock:
		if (UEwigfelsSpellCasterComponent* Hands = Caster ? Caster->FindComponentByClass<UEwigfelsSpellCasterComponent>() : nullptr)
		{
			Hands->StartLock(this);
		}
		break;

	case EEwigfelsSpellEffectType::Resize:
		SetSizeStep((SizeStep + 1) % 3);
		if (SizeStep != 0)
		{
			Timers.SetTimer(SizeTimer, FTimerDelegate::CreateUObject(this, &UEwigfelsSpellTargetComponent::SetSizeStep, 0), FMath::Max(1.f, Effect.Duration), false);
		}
		break;

	case EEwigfelsSpellEffectType::Memory:
		Multicast_Memory();
		Report(nullptr);
		break;

	case EEwigfelsSpellEffectType::Rewind:
		if (bBroken)
		{
			SetBroken(false);
			Timers.SetTimer(RewindTimer, FTimerDelegate::CreateUObject(this, &UEwigfelsSpellTargetComponent::SetBroken, true), FMath::Max(1.f, Effect.Duration), false);
		}
		else
		{
			Owner->SetActorLocationAndRotation(StartTransform.GetLocation(), StartTransform.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
		}
		break;

	default:
		break;
	}
	Owner->ForceNetUpdate();
}

void UEwigfelsSpellTargetComponent::Unlock()
{
	if (GetOwner()->HasAuthority() && bLocked)
	{
		bLocked = false;
		OnRep_Locked();
		Report(TEXT("_offen"));
		GetOwner()->ForceNetUpdate();
	}
}

void UEwigfelsSpellTargetComponent::SetBroken(bool bNew)
{
	if (bBroken != bNew)
	{
		bBroken = bNew;
		OnRep_Broken();
	}
}

void UEwigfelsSpellTargetComponent::SetSizeStep(int32 Step)
{
	USceneComponent* Root = GetOwner()->GetRootComponent();
	if (!Root)
	{
		return;
	}
	if (TargetScale.IsZero())
	{
		BaseScale = Root->GetRelativeScale3D();
	}
	if (Step == 0)
	{
		GetWorld()->GetTimerManager().ClearTimer(SizeTimer);
	}
	SizeStep = Step;
	const FVector Wanted = BaseScale * (Step == 1 ? 0.5 : Step == 2 ? 2.0 : 1.0);
	const double Growth = Wanted.Z / FMath::Max(0.01, Root->GetRelativeScale3D().Z);
	if (Growth > 1.0 && Root->IsSimulatingPhysics())
	{
		// Liegt am Boden: erst anheben, sonst wächst es hinein und springt weg
		FVector Center;
		FVector Extent;
		GetOwner()->GetActorBounds(true, Center, Extent);
		GetOwner()->AddActorWorldOffset(FVector(0.0, 0.0, Extent.Z * (Growth - 1.0) + 4.0), false, nullptr, ETeleportType::TeleportPhysics);
	}
	TargetScale = Wanted;
	OnRep_Scale();
}

// ---------------------------------------------------------------------------
// Aussehen (jede Maschine)

void UEwigfelsSpellTargetComponent::OnRep_Scale()
{
	if (USceneComponent* Root = GetOwner() ? GetOwner()->GetRootComponent() : nullptr; Root && !TargetScale.IsZero())
	{
		Root->SetRelativeScale3D(TargetScale);
	}
}

void UEwigfelsSpellTargetComponent::OnRep_Broken()
{
	ShowParts();
	if (!bBroken)
	{
		OnRepaired.Broadcast();
	}
}

void UEwigfelsSpellTargetComponent::ShowParts()
{
	TInlineComponentArray<UPrimitiveComponent*> Parts(GetOwner());
	for (UPrimitiveComponent* Part : Parts)
	{
		const bool bWhole = Part->ComponentHasTag(TagWhole);
		if (bWhole || Part->ComponentHasTag(TagBroken))
		{
			const bool bShow = bWhole != bBroken;
			Part->SetVisibility(bShow);
			Part->SetCollisionEnabled(bShow ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		}
	}
}

void UEwigfelsSpellTargetComponent::OnRep_Locked()
{
	if (!bLocked)
	{
		OnUnlocked.Broadcast();
	}
}

void UEwigfelsSpellTargetComponent::Multicast_Glow_Implementation(FLinearColor Color)
{
	if (GetNetMode() != NM_DedicatedServer)
	{
		FVector Center;
		FVector Extent;
		GetOwner()->GetActorBounds(false, Center, Extent);
		const FVector Size(FMath::Clamp(Extent.Size() / 50.0, 0.4, 6.0));
		EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), Center, FRotator::ZeroRotator, Color, Size * 0.4, Size, 0.45f, 4000.f, 600.f);
	}
}

void UEwigfelsSpellTargetComponent::Multicast_Memory_Implementation()
{
	const FEwigfelsMemoryDef* Memory = FEwigfelsMemoryDef::Find(MemoryId);
	if (!Memory || GetNetMode() == NM_DedicatedServer || GetWorld()->GetTimerManager().IsTimerActive(MemoryTimer))
	{
		return;
	}
	const FTransform Place(FRotator(0.0, StartTransform.Rotator().Yaw, 0.0), StartTransform.GetLocation());
	const float Seconds = Memory->Lines.Num() * MemoryLineSeconds + 1.f;
	for (const FEwigfelsMemoryDef::FFigure& Figure : Memory->Figures)
	{
		if (AEwigfelsMemoryFigure* Ghost = GetWorld()->SpawnActor<AEwigfelsMemoryFigure>())
		{
			Ghost->Play(Place.TransformPosition(Figure.From), Place.TransformPosition(Figure.To), Figure.Height, Seconds);
		}
	}
	ShowMemoryLine(0);
}

void UEwigfelsSpellTargetComponent::ShowMemoryLine(int32 Index)
{
	const FEwigfelsMemoryDef* Memory = FEwigfelsMemoryDef::Find(MemoryId);
	if (!Memory || !Memory->Lines.IsValidIndex(Index))
	{
		return;
	}
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		AEwigfelsCharacter* Player = PC && PC->IsLocalController() ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (Player && FVector::Dist(Player->GetActorLocation(), StartTransform.GetLocation()) < 3000.f)
		{
			Player->ShowMessage(Memory->Lines[Index], FLinearColor(0.7f, 1.f, 0.8f), MemoryLineSeconds);
		}
	}
	GetWorld()->GetTimerManager().SetTimer(MemoryTimer,
		FTimerDelegate::CreateUObject(this, &UEwigfelsSpellTargetComponent::ShowMemoryLine, Index + 1), MemoryLineSeconds, false);
}
