// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsSound.h"
#include "Ewigfels.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemy.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Settings/EwigfelsSettings.h"
#include "World/EwigfelsSky.h"
#include "Components/AudioComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/GameInstance.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

namespace
{
	/** Schritte weiter weg hört niemand. */
	constexpr float StepRange = 1800.f;
	const FName LoopRain(TEXT("Regen"));
	const FName LoopWind(TEXT("Wind"));
	const FName LoopCrickets(TEXT("Grillen"));
	const FName LoopBirds(TEXT("Voegel"));

	/** Tierrufe weiter weg hört niemand. */
	constexpr float VoiceRange = 4500.f;

	FString FirstPrefix(const TArray<TPair<FString, FString>>& List, const FString& Name)
	{
		for (const TPair<FString, FString>& P : List)
		{
			if (Name.StartsWith(P.Key))
			{
				return P.Value;
			}
		}
		return FString();
	}

	UEwigfelsSoundSubsystem* SoundsOf(const UWorld* World)
	{
		return World && World->GetNetMode() != NM_DedicatedServer ? World->GetSubsystem<UEwigfelsSoundSubsystem>() : nullptr;
	}

	FAutoConsoleCommandWithWorld GSoundReport(TEXT("Ewigfels.Klang.Bericht"), TEXT("Schreibt ins Log, welches Geräusch wie oft kam."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			if (const UEwigfelsSoundSubsystem* S = SoundsOf(World))
			{
				S->Report();
			}
		}));
}

FString FEwigfelsSoundData::FamilyFor(const FEwigfelsSpellDef& Spell) const
{
	const FString Own = FirstPrefix(Spells, Spell.Id.ToString());
	return !Own.IsEmpty() ? Own : Spell.Chord.Num() > 0 ? Spell.Chord[0].ToString() : FString(TEXT("Hall"));
}

FString FEwigfelsSoundData::VoiceFor(FName Creature) const
{
	return FirstPrefix(Voices, Creature.ToString());
}

bool FEwigfelsSoundData::Parse(const FString& JsonText, FEwigfelsSoundData& Out, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	const TSharedPtr<FJsonObject>* Sounds = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), Root) || !Root.IsValid() || !Root->TryGetObjectField(TEXT("sounds"), Sounds))
	{
		OutError = TEXT("kein gültiges JSON mit sounds");
		return false;
	}
	Out = FEwigfelsSoundData();
	for (const auto& Pair : (*Sounds)->Values)
	{
		const FString Name(Pair.Key);
		const TSharedPtr<FJsonObject>* O = nullptr;
		FString Group;
		if (!Pair.Value->TryGetObject(O) || !(*O)->TryGetStringField(TEXT("group"), Group))
		{
			OutError = FString::Printf(TEXT("%s: group fehlt"), *Name);
			return false;
		}
		FEwigfelsSoundDef& Def = Out.Sounds.Add(FName(*Name));
		if (Group == TEXT("umgebung")) { Def.Group = EEwigfelsSoundGroup::Ambience; }
		else if (Group == TEXT("oberflaeche")) { Def.Group = EEwigfelsSoundGroup::Interface; }
		else if (Group != TEXT("effekte"))
		{
			OutError = FString::Printf(TEXT("%s: group %s unbekannt"), *Name, *Group);
			return false;
		}
		auto Num = [O](const TCHAR* Field, float Default) { double V = Default; (*O)->TryGetNumberField(Field, V); return static_cast<float>(V); };
		Def.Volume = Num(TEXT("volume"), 1.f);
		Def.Pitch = Num(TEXT("pitch"), 0.f);
		Def.Near = Num(TEXT("near"), 4.f) * 100.f;
		Def.Far = FMath::Max(Num(TEXT("far"), 30.f) * 100.f, Def.Near + 100.f);
		Def.Gap = Num(TEXT("gap"), 0.05f);
		FString Base = FString::Printf(TEXT("/Game/Audio/SFX/S_%s_"), *Name);
		(*O)->TryGetStringField(TEXT("asset"), Base);
		const int32 Count = FMath::RoundToInt32(Num(TEXT("count"), 1.f));
		Def.bLoop = Count <= 0;
		auto Add = [&Def](const FString& Package) { Def.Assets.Add(FSoftObjectPath(Package + TEXT(".") + FPaths::GetCleanFilename(Package))); };
		if (Def.bLoop)
		{
			Add(Base.LeftChop(1));
		}
		for (int32 i = 1; i <= Count; ++i)
		{
			Add(FString::Printf(TEXT("%s%02d"), *Base, i));
		}
	}
	auto ReadPairs = [&Root](const TCHAR* Field, TArray<TPair<FString, FString>>& List)
	{
		const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
		if (!Root->TryGetArrayField(Field, Rows))
		{
			return;
		}
		for (const TSharedPtr<FJsonValue>& Row : *Rows)
		{
			const TArray<TSharedPtr<FJsonValue>>* Cells = nullptr;
			if (Row->TryGetArray(Cells) && Cells->Num() == 2)
			{
				List.Emplace((*Cells)[0]->AsString(), (*Cells)[1]->AsString());
			}
		}
	};
	ReadPairs(TEXT("spells"), Out.Spells);
	ReadPairs(TEXT("voices"), Out.Voices);
	const TSharedPtr<FJsonObject>* Surfaces = nullptr;
	if (Root->TryGetObjectField(TEXT("surfaces"), Surfaces))
	{
		for (const auto& Pair : (*Surfaces)->Values)
		{
			TArray<FString> Words;
			for (const TSharedPtr<FJsonValue>& V : Pair.Value->AsArray())
			{
				Words.Add(V->AsString());
			}
			Out.Surfaces.Emplace(FName(*FString(Pair.Key)), MoveTemp(Words));
		}
	}
	return true;
}

const FEwigfelsSoundData& FEwigfelsSoundData::Get()
{
	static const FEwigfelsSoundData Data = []()
	{
		FEwigfelsSoundData D;
		FString Text, Error;
		const FString File = FPaths::ProjectContentDir() / TEXT("Data/World/Klang.json");
		if (!FFileHelper::LoadFileToString(Text, *File) || !Parse(Text, D, Error))
		{
			UE_LOG(LogEwigfels, Error, TEXT("Klang.json: %s"), *Error);
		}
		return D;
	}();
	return Data;
}

FName FEwigfelsSoundData::StepFor(const FString& SurfaceName) const
{
	for (const TPair<FName, TArray<FString>>& S : Surfaces)
	{
		for (const FString& Word : S.Value)
		{
			if (SurfaceName.Contains(Word))
			{
				return S.Key;
			}
		}
	}
	return TEXT("SchrittStein");
}

float UEwigfelsSoundSubsystem::GetGroupVolume(EEwigfelsSoundGroup Group)
{
	const UEwigfelsSettings* S = UEwigfelsSettings::Get();
	switch (Group)
	{
	case EEwigfelsSoundGroup::Ambience: return S->VolumeMaster * S->VolumeAmbience;
	case EEwigfelsSoundGroup::Interface: return S->VolumeMaster * S->VolumeInterface;
	case EEwigfelsSoundGroup::Music: return S->VolumeMaster * S->VolumeMusic;
	default: return S->VolumeMaster * S->VolumeEffects;
	}
}

bool UEwigfelsSoundSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UEwigfelsSoundSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UEwigfelsSoundSubsystem, STATGROUP_Tickables);
}

void UEwigfelsSoundSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (InWorld.GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	// Alles vorab im Hintergrund laden, sonst hakt der erste Zauber
	TArray<FSoftObjectPath> Paths;
	for (const TPair<FName, FEwigfelsSoundDef>& Pair : FEwigfelsSoundData::Get().Sounds)
	{
		for (const FSoftObjectPath& Path : Pair.Value.Assets)
		{
			if (FPackageName::DoesPackageExist(Path.GetLongPackageName()))
			{
				Paths.Add(Path);
			}
		}
	}
	UE_LOG(LogEwigfels, Log, TEXT("Klang: %d Aufnahmen vorhanden"), Paths.Num());
	if (Paths.Num() > 0)
	{
		Loaded = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Paths));
	}
	if (UGameInstance* Game = InWorld.GetGameInstance())
	{
		if (UEwigfelsQuestSubsystem* Quests = Game->GetSubsystem<UEwigfelsQuestSubsystem>())
		{
			Quests->OnQuestEvent.AddUniqueDynamic(this, &UEwigfelsSoundSubsystem::HandleQuestEvent);
		}
	}
}

void UEwigfelsSoundSubsystem::Deinitialize()
{
	if (Counts.Num() > 0)
	{
		Report();
	}
	if (Loaded.IsValid())
	{
		Loaded->ReleaseHandle();
		Loaded.Reset();
	}
	Super::Deinitialize();
}

USoundBase* UEwigfelsSoundSubsystem::Prepare(FName Id, const FEwigfelsSoundDef*& OutDef, float& InOutVolume, float& InOutPitch)
{
	OutDef = FEwigfelsSoundData::Get().Sounds.Find(Id);
	if (!OutDef || OutDef->Assets.Num() == 0)
	{
		return nullptr;
	}
	const double Time = GetWorld()->GetRealTimeSeconds();
	double& Last = LastPlayed.FindOrAdd(Id, -100.0);
	if (Time - Last < OutDef->Gap)
	{
		return nullptr;
	}
	Last = Time;
	InOutVolume *= OutDef->Volume * GetGroupVolume(OutDef->Group);
	InOutPitch *= 1.f + FMath::FRandRange(-OutDef->Pitch, OutDef->Pitch);
	if (InOutVolume < 0.005f)
	{
		return nullptr;
	}
	USoundBase* Sound = Cast<USoundBase>(OutDef->Assets[FMath::RandHelper(OutDef->Assets.Num())].ResolveObject());
	if (Sound)
	{
		++Counts.FindOrAdd(Id);
	}
	return Sound;
}

USoundAttenuation* UEwigfelsSoundSubsystem::AttenuationFor(FName Id, const FEwigfelsSoundDef& Def)
{
	TObjectPtr<USoundAttenuation>& A = Attenuations.FindOrAdd(Id);
	if (!A)
	{
		A = NewObject<USoundAttenuation>(this);
		FSoundAttenuationSettings& S = A->Attenuation;
		S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
		S.dBAttenuationAtMax = -48.f;
		S.AttenuationShape = EAttenuationShape::Sphere;
		S.AttenuationShapeExtents = FVector(Def.Near);
		S.FalloffDistance = Def.Far - Def.Near;
		// In der Ferne gehen zuerst die Höhen verloren
		S.bAttenuateWithLPF = true;
		S.LPFRadiusMin = Def.Near;
		S.LPFRadiusMax = Def.Far;
		S.LPFFrequencyAtMin = 20000.f;
		S.LPFFrequencyAtMax = 3500.f;
	}
	return A;
}

void UEwigfelsSoundSubsystem::PlayAt(const UWorld* World, FName Id, const FVector& Location, float Volume, float Pitch)
{
	UEwigfelsSoundSubsystem* S = SoundsOf(World);
	const FEwigfelsSoundDef* Def = nullptr;
	if (USoundBase* Sound = S ? S->Prepare(Id, Def, Volume, Pitch) : nullptr)
	{
		UGameplayStatics::PlaySoundAtLocation(World, Sound, Location, FRotator::ZeroRotator, Volume, Pitch, 0.f, S->AttenuationFor(Id, *Def));
	}
}

void UEwigfelsSoundSubsystem::Play(const UWorld* World, FName Id, float Volume, float Pitch)
{
	UEwigfelsSoundSubsystem* S = SoundsOf(World);
	const FEwigfelsSoundDef* Def = nullptr;
	if (USoundBase* Sound = S ? S->Prepare(Id, Def, Volume, Pitch) : nullptr)
	{
		UGameplayStatics::PlaySound2D(World, Sound, Volume, Pitch, 0.f, nullptr, nullptr, Def->Group == EEwigfelsSoundGroup::Interface);
	}
}

void UEwigfelsSoundSubsystem::PlaySpell(const UWorld* World, const FEwigfelsSpellDef& Spell, bool bImpact, const FVector& Location, float Volume)
{
	const TCHAR* Part = bImpact ? TEXT("_Ein") : TEXT("_Los");
	const FString Family = FEwigfelsSoundData::Get().FamilyFor(Spell);
	PlayAt(World, FName(*(Family + Part)), Location, Volume);
	// Die zweite Grundrune färbt den Klang, so klingt jedes Gefüge anders
	if (Spell.Chord.Num() > 1 && Spell.Chord[1].ToString() != Family)
	{
		PlayAt(World, FName(*(Spell.Chord[1].ToString() + Part)), Location, Volume * 0.35f);
	}
}

void UEwigfelsSoundSubsystem::PlayHit(const AActor* Victim, EEwigfelsHitResult Result, const FVector& Location)
{
	const UWorld* World = Victim ? Victim->GetWorld() : nullptr;
	const APawn* Pawn = Cast<APawn>(Victim);
	const AEwigfelsEnemy* Enemy = Cast<AEwigfelsEnemy>(Victim);
	if (Enemy && (Result == EEwigfelsHitResult::Hit || Result == EEwigfelsHitResult::Killed))
	{
		const FString Voice = FEwigfelsSoundData::Get().VoiceFor(Enemy->GetCreatureId());
		if (!Voice.IsEmpty())
		{
			PlayAt(World, FName(*(Voice + TEXT("_Schmerz"))), Location, 1.f, Result == EEwigfelsHitResult::Killed ? 0.8f : 1.f);
		}
	}
	switch (Result)
	{
	case EEwigfelsHitResult::Hit:
		PlayAt(World, Pawn && Pawn->IsPlayerControlled() && Pawn->IsLocallyControlled() ? TEXT("HeldTreffer") : TEXT("Treffer"), Location);
		break;
	case EEwigfelsHitResult::Blocked: PlayAt(World, TEXT("Block"), Location); break;
	case EEwigfelsHitResult::Parried: PlayAt(World, TEXT("Parade"), Location); break;
	case EEwigfelsHitResult::Warded: PlayAt(World, TEXT("Abprall"), Location); break;
	case EEwigfelsHitResult::Killed:
		PlayAt(World, TEXT("Treffer"), Location);
		PlayAt(World, TEXT("Tod"), Location);
		break;
	default: break;
	}
}

void UEwigfelsSoundSubsystem::HandleQuestEvent(FName QuestId, EEwigfelsQuestEvent Event, FName StageOrObjective)
{
	if (Event == EEwigfelsQuestEvent::Started || Event == EEwigfelsQuestEvent::StageChanged)
	{
		Play(GetWorld(), TEXT("AuftragNeu"));
	}
	else if (Event == EEwigfelsQuestEvent::Completed)
	{
		Play(GetWorld(), TEXT("AuftragFertig"));
	}
}

void UEwigfelsSoundSubsystem::Thunder()
{
	ThunderAt.Add(GetWorld()->GetTimeSeconds() + FMath::FRandRange(0.7f, 4.f));
}

void UEwigfelsSoundSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (GetWorld()->GetNetMode() == NM_DedicatedServer || !PC || !PC->IsLocalController())
	{
		return;
	}
	FVector Ear;
	FRotator Unused;
	PC->GetPlayerViewPoint(Ear, Unused);
	UpdateSteps(Ear);
	UpdateVoices(Ear);
	UpdateAmbience(DeltaTime, Ear);
	for (int32 i = ThunderAt.Num() - 1; i >= 0; --i)
	{
		if (GetWorld()->GetTimeSeconds() >= ThunderAt[i])
		{
			ThunderAt.RemoveAtSwap(i);
			Play(GetWorld(), TEXT("Donner"), FMath::FRandRange(0.6f, 1.f) * (1.f - 0.4f * Muffle));
		}
	}
}

void UEwigfelsSoundSubsystem::UpdateSteps(const FVector& Ear)
{
	const AEwigfelsSky* Sky = AEwigfelsSky::Find(GetWorld());
	const float Wet = Sky ? Sky->GetWetness() : 0.f;
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
	{
		ACharacter* C = *It;
		const UCharacterMovementComponent* Move = C->GetCharacterMovement();
		const FVector At = C->GetActorLocation();
		if (!Move || C->IsHidden() || FVector::DistSquared(At, Ear) > FMath::Square(StepRange))
		{
			Walkers.Remove(C);
			continue;
		}
		FSteps* S = Walkers.Find(C);
		if (!S)
		{
			S = &Walkers.Add(C);
			S->Last = At;
			S->bGround = Move->IsMovingOnGround();
			continue;
		}
		const float Way = FVector::Dist2D(At, S->Last);
		S->Last = At;
		const bool bGround = Move->IsMovingOnGround();
		const FVector Feet = At - FVector(0.f, 0.f, C->GetSimpleCollisionHalfHeight());
		if (!bGround)
		{
			S->FallSpeed = FMath::Max(0.f, -C->GetVelocity().Z);
			S->bGround = false;
			continue;
		}
		if (!S->bGround)
		{
			S->bGround = true;
			S->Way = 0.f;
			if (S->FallSpeed > 250.f)
			{
				PlayAt(GetWorld(), TEXT("Aufkommen"), Feet, FMath::GetMappedRangeValueClamped(FVector2f(250.f, 1100.f), FVector2f(0.4f, 1.f), S->FallSpeed));
			}
			continue;
		}
		if (Way > 200.f) // versetzt, nicht gelaufen
		{
			S->Way = 0.f;
			continue;
		}
		S->Way += Way;
		const float Speed = C->GetVelocity().Size2D();
		if (Speed < 30.f)
		{
			S->Way = FMath::Min(S->Way, 40.f);
			continue;
		}
		if (S->Way < 45.f + 0.17f * Speed)
		{
			continue;
		}
		S->Way = 0.f;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsStep), true, C);
		GetWorld()->LineTraceSingleByChannel(Hit, Feet + FVector(0.f, 0.f, 30.f), Feet - FVector(0.f, 0.f, 40.f), ECC_Visibility, Params);
		FString Surface;
		if (const UPrimitiveComponent* Floor = Hit.GetComponent())
		{
			const UMaterialInterface* Material = Floor->GetMaterial(0);
			Surface = (Material ? Material->GetName() : FString()) + TEXT(" ") + GetNameSafe(Hit.GetActor());
		}
		const FName Step = FEwigfelsSoundData::Get().StepFor(Surface);
		if (UE_LOG_ACTIVE(LogEwigfels, Verbose))
		{
			UE_LOG(LogEwigfels, Verbose, TEXT("Schritt %s auf %s"), *Step.ToString(), *Surface);
		}
		// Schleichen leise, Rennen laut, andere Figuren etwas zurück
		const float Loud = FMath::GetMappedRangeValueClamped(FVector2f(120.f, 600.f), FVector2f(0.45f, 1.f), Speed) * (C->IsPlayerControlled() ? 1.f : 0.8f);
		PlayAt(GetWorld(), Step, Feet, Loud);
		if (Wet > 0.4f && !bRoof)
		{
			PlayAt(GetWorld(), TEXT("SchrittNass"), Feet, Loud * Wet);
		}
	}
	for (auto It = Walkers.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
}

void UEwigfelsSoundSubsystem::UpdateVoices(const FVector& Ear)
{
	const double Time = GetWorld()->GetTimeSeconds();
	for (TActorIterator<AEwigfelsEnemy> It(GetWorld()); It; ++It)
	{
		AEwigfelsEnemy* E = *It;
		const FEwigfelsCreatureDef* Def = E->GetCreatureDef();
		FString Voice;
		if (Def && Def->Behavior != EEwigfelsCreatureBehavior::Dummy && !E->IsHidden() && !E->IsDefeated()
			&& FVector::DistSquared(E->GetActorLocation(), Ear) < FMath::Square(VoiceRange))
		{
			Voice = FEwigfelsSoundData::Get().VoiceFor(E->GetCreatureId());
		}
		if (Voice.IsEmpty())
		{
			Animals.Remove(E);
			continue;
		}
		FVoice* V = Animals.Find(E);
		if (!V)
		{
			V = &Animals.Add(E);
			V->NextCall = Time + FMath::FRandRange(1.f, 8.f);
		}
		const bool bTelegraph = E->IsTelegraphing();
		const bool bStrikes = bTelegraph && !V->bTelegraph && FMath::FRand() < 0.6f;
		V->bTelegraph = bTelegraph;
		if (bStrikes || Time >= V->NextCall)
		{
			// Riesen klingen tiefer
			PlayAt(GetWorld(), FName(*(Voice + TEXT("_Ruf"))), E->GetActorLocation(), bStrikes ? 1.f : 0.7f, Def->Look.Height >= 2.5f ? 0.75f : 1.f);
			V->NextCall = Time + FMath::FRandRange(7.f, 18.f);
		}
	}
	for (auto It = Animals.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
}

void UEwigfelsSoundSubsystem::UpdateAmbience(float DeltaTime, const FVector& Ear)
{
	const float Time = GetWorld()->GetTimeSeconds();
	if (Time >= NextRoofCheck)
	{
		NextRoofCheck = Time + 0.4f;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsRoof), false);
		bRoof = GetWorld()->LineTraceSingleByChannel(Hit, Ear + FVector(0.f, 0.f, 20.f), Ear + FVector(0.f, 0.f, 2500.f), ECC_WorldStatic, Params);
	}
	Muffle = FMath::FInterpConstantTo(Muffle, bRoof ? 1.f : 0.f, DeltaTime, 1.4f);

	const AEwigfelsSky* Sky = AEwigfelsSky::Find(GetWorld());
	const float Rain = Sky ? Sky->GetRain() : 0.f;
	const float Hour = Sky ? Sky->GetShownHour() : 12.f;
	const float Dry = 1.f - FMath::Clamp(Rain * 2.f, 0.f, 1.f);
	// Grillen von der Dämmerung bis zum Morgengrauen, Vögel tagsüber, am Morgen am lautesten
	const float Crickets = FMath::Max(FMath::GetMappedRangeValueClamped(FVector2f(18.5f, 20.5f), FVector2f(0.f, 1.f), Hour),
		FMath::GetMappedRangeValueClamped(FVector2f(4.f, 5.5f), FVector2f(1.f, 0.f), Hour));
	const float Birds = FMath::GetMappedRangeValueClamped(FVector2f(4.8f, 6.f), FVector2f(0.f, 1.f), Hour)
		* FMath::GetMappedRangeValueClamped(FVector2f(9.f, 12.f), FVector2f(1.f, 0.55f), Hour) * FMath::GetMappedRangeValueClamped(FVector2f(18.f, 19.8f), FVector2f(1.f, 0.f), Hour);

	const float Nature = bPlaceSilent ? 0.f : Dry;
	TMap<FName, float> Wanted;
	for (const TPair<FName, float>& L : LoopVolume) // klingt noch vom letzten Ort: ausblenden
	{
		Wanted.Add(L.Key, 0.f);
	}
	Wanted.Append(PlaceLoops);
	Wanted.Add(LoopRain, Rain);
	Wanted.Add(LoopWind, 0.35f + 0.65f * (Sky ? Sky->GetWind() : 0.3f));
	Wanted.Add(LoopCrickets, Crickets * Nature);
	Wanted.Add(LoopBirds, Birds * Nature);
	for (const TPair<FName, float>& W : Wanted)
	{
		const FEwigfelsSoundDef* Def = FEwigfelsSoundData::Get().Sounds.Find(W.Key);
		if (!Def || !Def->bLoop)
		{
			continue;
		}
		float& Now = LoopVolume.FindOrAdd(W.Key);
		Now = FMath::FInterpConstantTo(Now, FMath::Clamp(W.Value, 0.f, 1.f), DeltaTime, 0.35f);
		const float Volume = Now * Def->Volume * GetGroupVolume(Def->Group) * (1.f - 0.55f * Muffle);
		TObjectPtr<UAudioComponent>& Comp = Loops.FindOrAdd(W.Key);
		if (!Comp)
		{
			USoundBase* Sound = Volume > 0.002f ? Cast<USoundBase>(Def->Assets[0].ResolveObject()) : nullptr;
			if (!Sound)
			{
				continue;
			}
			Comp = UGameplayStatics::CreateSound2D(this, Sound, 1.f, 1.f, 0.f, nullptr, false, false);
			if (!Comp)
			{
				continue;
			}
			Comp->bAllowSpatialization = false;
			Comp->SetLowPassFilterEnabled(true);
		}
		if (Volume <= 0.002f)
		{
			if (Comp->IsPlaying())
			{
				Comp->Stop();
			}
			continue;
		}
		if (!Comp->IsPlaying())
		{
			Comp->Play(FMath::FRandRange(0.f, 5.f));
			++Counts.FindOrAdd(W.Key);
		}
		Comp->SetVolumeMultiplier(Volume);
		Comp->SetLowPassFilterFrequency(FMath::Lerp(18000.f, 1100.f, Muffle));
	}
}

void UEwigfelsSoundSubsystem::Report() const
{
	TArray<FString> Lines;
	for (const TPair<FName, int32>& Pair : Counts)
	{
		Lines.Add(FString::Printf(TEXT("%s=%d"), *Pair.Key.ToString(), Pair.Value));
	}
	Lines.Sort();
	UE_LOG(LogEwigfels, Display, TEXT("[Klang] %s"), *FString::Join(Lines, TEXT(" ")));
	for (const TPair<FName, float>& Pair : LoopVolume)
	{
		UE_LOG(LogEwigfels, Display, TEXT("[Klang] Schleife %s: %.2f, Dach=%d"), *Pair.Key.ToString(), Pair.Value, bRoof ? 1 : 0);
	}
}
