// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsMusic.h"
#include "Ewigfels.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemy.h"
#include "AI/EwigfelsEnemyController.h"
#include "UI/EwigfelsTitleMenu.h"
#include "World/EwigfelsMissionDirector.h"
#include "World/EwigfelsPlaces.h"
#include "World/EwigfelsSky.h"
#include "World/EwigfelsSound.h"
#include "Components/AudioComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"

namespace
{
	constexpr float LookEvery = 0.25f;
	constexpr float FadeOut = 2.5f;
	constexpr float CombatRange = 4000.f;
	/** So lange klingt der Kampf nach. */
	constexpr float CombatHold = 5.f;
	/** Kürzere Gefechte bekommen keine Fanfare. */
	constexpr float VictoryAfter = 8.f;

	FName NameField(const FJsonObject& O, const TCHAR* Field)
	{
		FString V;
		return O.TryGetStringField(Field, V) ? FName(*V) : NAME_None;
	}

	void ReadLoops(const FJsonObject& O, const TCHAR* Field, TMap<FName, float>& Out)
	{
		const TSharedPtr<FJsonObject>* Loops = nullptr;
		if (O.TryGetObjectField(Field, Loops))
		{
			for (const auto& Pair : (*Loops)->Values)
			{
				Out.Add(FName(*FString(Pair.Key)), static_cast<float>(Pair.Value->AsNumber()));
			}
		}
	}

	FEwigfelsMusicPlace ReadPlace(const FJsonObject& O, FName Id)
	{
		FEwigfelsMusicPlace P;
		P.Id = Id;
		O.TryGetStringField(TEXT("stage"), P.Stage);
		P.Day = NameField(O, TEXT("day"));
		P.Night = NameField(O, TEXT("night"));
		ReadLoops(O, TEXT("loops"), P.Loops);
		ReadLoops(O, TEXT("night_loops"), P.NightLoops);
		O.TryGetBoolField(TEXT("silent"), P.bSilent);
		return P;
	}

	FAutoConsoleCommandWithWorldAndArgs GMusic(TEXT("Ewigfels.Musik"), TEXT("Ohne Argument: was läuft. <Stück> = anhören, aus = wieder automatisch"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			UEwigfelsMusicSubsystem* M = World ? World->GetSubsystem<UEwigfelsMusicSubsystem>() : nullptr;
			if (!M)
			{
				return;
			}
			if (Args.Num() > 0)
			{
				M->SetForced(Args[0] == TEXT("aus") ? NAME_None : FName(*Args[0]));
			}
			UE_LOG(LogEwigfels, Display, TEXT("[Musik] läuft: %s"), *M->GetCurrentTrack().ToString());
		}));
}

bool FEwigfelsMusicData::Parse(const FString& JsonText, FEwigfelsMusicData& Out, FString& OutError)
{
	Out = FEwigfelsMusicData();
	TSharedPtr<FJsonObject> Root;
	const TSharedPtr<FJsonObject>* Tracks = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), Root) || !Root.IsValid() || !Root->TryGetObjectField(TEXT("tracks"), Tracks))
	{
		OutError = TEXT("kein gültiges JSON mit tracks");
		return false;
	}
	for (const auto& Pair : (*Tracks)->Values)
	{
		const FString Name(Pair.Key);
		const TSharedPtr<FJsonObject>* O = nullptr;
		if (!Pair.Value->TryGetObject(O))
		{
			OutError = FString::Printf(TEXT("%s: kein Objekt"), *Name);
			return false;
		}
		FEwigfelsMusicTrack& T = Out.Tracks.Add(FName(*Name));
		double Number = 0.0;
		if ((*O)->TryGetNumberField(TEXT("volume"), Number)) { T.Volume = static_cast<float>(Number); }
		if ((*O)->TryGetNumberField(TEXT("fade"), Number)) { T.Fade = static_cast<float>(Number); }
		(*O)->TryGetBoolField(TEXT("loop"), T.bLoop);
		T.Asset = FSoftObjectPath(FString::Printf(TEXT("/Game/Audio/Music/M_%s.M_%s"), *Name, *Name));
	}
	Out.Title = NameField(*Root, TEXT("title"));
	Out.Combat = NameField(*Root, TEXT("combat"));
	Out.Boss = NameField(*Root, TEXT("boss"));
	Out.Victory = NameField(*Root, TEXT("victory"));
	Out.Discovery = NameField(*Root, TEXT("discovery"));

	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (Root->TryGetArrayField(TEXT("missions"), Rows))
	{
		for (const TSharedPtr<FJsonValue>& Row : *Rows)
		{
			const TSharedPtr<FJsonObject>* O = nullptr;
			if (Row->TryGetObject(O))
			{
				Out.Missions.Add(ReadPlace(**O, NameField(**O, TEXT("quest"))));
			}
		}
	}
	auto ReadPlaces = [&Root](const TCHAR* Field, TArray<FEwigfelsMusicPlace>& List)
	{
		const TSharedPtr<FJsonObject>* Places = nullptr;
		if (Root->TryGetObjectField(Field, Places))
		{
			for (const auto& Pair : (*Places)->Values)
			{
				const TSharedPtr<FJsonObject>* O = nullptr;
				if (Pair.Value->TryGetObject(O))
				{
					List.Add(ReadPlace(**O, FName(*FString(Pair.Key))));
				}
			}
		}
	};
	ReadPlaces(TEXT("zones"), Out.Zones);
	ReadPlaces(TEXT("maps"), Out.Maps);

	// Tippfehler sofort melden, sonst bliebe es einfach still
	TArray<FName> Used = { Out.Title, Out.Combat, Out.Boss, Out.Victory, Out.Discovery };
	for (const TArray<FEwigfelsMusicPlace>* List : { &Out.Missions, &Out.Zones, &Out.Maps })
	{
		for (const FEwigfelsMusicPlace& P : *List)
		{
			Used.Add(P.Day);
			Used.Add(P.Night);
		}
	}
	for (const FName Track : Used)
	{
		if (!Track.IsNone() && !Out.Tracks.Contains(Track))
		{
			OutError = FString::Printf(TEXT("Stück %s fehlt in tracks"), *Track.ToString());
			return false;
		}
	}
	return true;
}

const FEwigfelsMusicData& FEwigfelsMusicData::Get()
{
	static const FEwigfelsMusicData Data = []()
	{
		FEwigfelsMusicData D;
		FString Text, Error;
		if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Data/World/Musik.json"))) || !Parse(Text, D, Error))
		{
			UE_LOG(LogEwigfels, Error, TEXT("Musik.json: %s"), *Error);
		}
		return D;
	}();
	return Data;
}

const FEwigfelsMusicPlace* FEwigfelsMusicData::PlaceFor(const FEwigfelsMusicSituation& S) const
{
	if (!S.Quest.IsNone())
	{
		for (const FEwigfelsMusicPlace& P : Missions)
		{
			if (P.Id == S.Quest && (P.Stage.IsEmpty() || S.Stage.StartsWith(P.Stage)))
			{
				return &P;
			}
		}
	}
	for (const FEwigfelsMusicPlace& P : Zones)
	{
		if (P.Id == S.Zone)
		{
			return &P;
		}
	}
	return Maps.FindByPredicate([&S](const FEwigfelsMusicPlace& P) { return S.Map.Contains(P.Id.ToString()); });
}

FName FEwigfelsMusicData::TrackFor(const FEwigfelsMusicSituation& S) const
{
	if (S.bTitle) { return Title; }
	if (S.bBoss) { return Boss; }
	if (S.bCombat) { return Combat; }
	const FEwigfelsMusicPlace* P = PlaceFor(S);
	return !P ? FName() : S.bNight && !P->Night.IsNone() ? P->Night : P->Day;
}

bool UEwigfelsMusicSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UEwigfelsMusicSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UEwigfelsMusicSubsystem, STATGROUP_Tickables);
}

void UEwigfelsMusicSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (InWorld.GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	TArray<FSoftObjectPath> Paths;
	for (const TPair<FName, FEwigfelsMusicTrack>& Pair : FEwigfelsMusicData::Get().Tracks)
	{
		if (FPackageName::DoesPackageExist(Pair.Value.Asset.GetLongPackageName()))
		{
			Paths.Add(Pair.Value.Asset);
		}
	}
	for (TActorIterator<AActor> It(&InWorld); It; ++It)
	{
		for (const FName& Tag : It->Tags)
		{
			FString Name = Tag.ToString();
			if (Name.RemoveFromStart(TEXT("Klang.")))
			{
				Zones.Add({ FName(*Name), It->GetComponentsBoundingBox(true) });
			}
		}
	}
	UE_LOG(LogEwigfels, Log, TEXT("Musik: %d Stücke vorhanden, %d Zonen"), Paths.Num(), Zones.Num());
	if (Paths.Num() > 0)
	{
		Loaded = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Paths));
	}
}

void UEwigfelsMusicSubsystem::Deinitialize()
{
	if (Loaded.IsValid())
	{
		Loaded->ReleaseHandle();
		Loaded.Reset();
	}
	Super::Deinitialize();
}

USoundBase* UEwigfelsMusicSubsystem::SoundFor(FName Track) const
{
	const FEwigfelsMusicTrack* T = FEwigfelsMusicData::Get().Tracks.Find(Track);
	return T ? Cast<USoundBase>(T->Asset.ResolveObject()) : nullptr;
}

void UEwigfelsMusicSubsystem::PlayOnce(FName Track)
{
	if (USoundBase* Sound = SoundFor(Track))
	{
		const float Volume = FEwigfelsMusicData::Get().Tracks[Track].Volume * UEwigfelsSoundSubsystem::GetGroupVolume(EEwigfelsSoundGroup::Music);
		UGameplayStatics::PlaySound2D(GetWorld(), Sound, Volume, 1.f, 0.f, nullptr, nullptr, true);
	}
}

void UEwigfelsMusicSubsystem::LookForCombat(const APawn* Pawn, FEwigfelsMusicSituation& S)
{
	const float Time = GetWorld()->GetTimeSeconds();
	for (TActorIterator<AEwigfelsEnemy> It(GetWorld()); Pawn && It; ++It)
	{
		const AEwigfelsEnemy* E = *It;
		const FEwigfelsCreatureDef* Def = E->GetCreatureDef();
		if (!Def || Def->Behavior == EEwigfelsCreatureBehavior::Dummy || E->GetMaster() || E->IsDefeated()
			|| FVector::DistSquared(E->GetActorLocation(), Pawn->GetActorLocation()) > FMath::Square(CombatRange))
		{
			continue;
		}
		// Die KI gibt es nur auf dem Server, Mitspieler erkennen den Kampf an Angriff und Treffern
		const AEwigfelsEnemyController* AI = Cast<AEwigfelsEnemyController>(E->GetController());
		const APawn* Goal = AI ? Cast<APawn>(AI->GetTarget()) : nullptr;
		if ((Goal && Goal->IsPlayerControlled()) || E->GetThreatTarget() == Pawn || Time - E->GetLastHitTime() < CombatHold)
		{
			CombatUntil = Time + CombatHold;
			if (Def->Phases.Num() > 0)
			{
				BossUntil = Time + CombatHold;
			}
		}
	}
	S.bCombat = Time < CombatUntil;
	S.bBoss = Time < BossUntil;
	if (S.bCombat && CombatSince < 0.f)
	{
		CombatSince = Time;
	}
	else if (!S.bCombat && CombatSince >= 0.f)
	{
		if (Pawn && CombatUntil - CombatHold - CombatSince > VictoryAfter)
		{
			PlayOnce(FEwigfelsMusicData::Get().Victory);
		}
		CombatSince = -1.f;
	}
}

void UEwigfelsMusicSubsystem::Look(const APlayerController* PC)
{
	const FEwigfelsMusicData& Data = FEwigfelsMusicData::Get();
	FEwigfelsMusicSituation S;
	const ULocalPlayer* Local = PC->GetLocalPlayer();
	const UEwigfelsTitleMenuSubsystem* Menu = Local ? Local->GetSubsystem<UEwigfelsTitleMenuSubsystem>() : nullptr;
	S.bTitle = Menu && Menu->IsHoldingStory();
	if (!S.bTitle)
	{
		LookForCombat(PC->GetPawn(), S);
	}
	S.Map = FEwigfelsPlaceDef::MapOf(*GetWorld()).ToString();
	const AEwigfelsSky* Sky = AEwigfelsSky::Find(GetWorld());
	const float Hour = Sky ? Sky->GetShownHour() : 12.f;
	S.bNight = Hour >= 20.f || Hour < 5.5f;
	const AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld());
	if (Director && Director->IsMissionActive())
	{
		S.Quest = Director->GetMissionId();
		S.Stage = Director->GetStageId().ToString();
	}
	if (const APawn* Pawn = PC->GetPawn())
	{
		// Liegen Zonen ineinander, zählt die kleinste
		double Smallest = TNumericLimits<double>::Max();
		for (const FZone& Z : Zones)
		{
			if (Z.Box.IsInsideOrOn(Pawn->GetActorLocation()) && Z.Box.GetVolume() < Smallest)
			{
				Smallest = Z.Box.GetVolume();
				S.Zone = Z.Id;
			}
		}
		if (!S.bTitle && !S.bCombat && !S.Zone.IsNone() && !KnownZones.Contains(S.Zone))
		{
			KnownZones.Add(S.Zone);
			PlayOnce(Data.Discovery);
		}
	}
	const FEwigfelsMusicPlace* Place = S.bTitle ? nullptr : Data.PlaceFor(S);
	if (UEwigfelsSoundSubsystem* Sounds = GetWorld()->GetSubsystem<UEwigfelsSoundSubsystem>())
	{
		static const TMap<FName, float> Nothing;
		Sounds->SetPlaceLoops(!Place ? Nothing : S.bNight && Place->NightLoops.Num() > 0 ? Place->NightLoops : Place->Loops, Place && Place->bSilent);
	}
	const FName Wanted = Forced.IsNone() ? Data.TrackFor(S) : Forced;
	if (Wanted != Current)
	{
		UE_LOG(LogEwigfels, Log, TEXT("Musik: %s → %s"), *Current.ToString(), *Wanted.ToString());
		Current = Wanted;
	}
}

void UEwigfelsMusicSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (GetWorld()->GetNetMode() == NM_DedicatedServer || !PC || !PC->IsLocalController())
	{
		return;
	}
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (Now >= NextLook)
	{
		NextLook = Now + LookEvery;
		Look(PC);
	}
	const FEwigfelsMusicData& Data = FEwigfelsMusicData::Get();
	if (!Current.IsNone() && !Players.Contains(Current))
	{
		if (USoundBase* Sound = SoundFor(Current))
		{
			UAudioComponent* C = UGameplayStatics::CreateSound2D(this, Sound, 1.f, 1.f, 0.f, nullptr, false, false);
			if (C)
			{
				C->bAllowSpatialization = false;
				C->bIsUISound = true; // läuft in der Pause weiter
				C->bIsMusic = true;
				Players.Add(Current, C);
				Loudness.Add(Current, 0.f);
			}
		}
	}
	const float Group = UEwigfelsSoundSubsystem::GetGroupVolume(EEwigfelsSoundGroup::Music);
	for (const TPair<FName, TObjectPtr<UAudioComponent>>& Pair : Players)
	{
		const FEwigfelsMusicTrack* T = Data.Tracks.Find(Pair.Key);
		if (!T || !Pair.Value)
		{
			continue;
		}
		const bool bOn = Pair.Key == Current;
		float& L = Loudness.FindOrAdd(Pair.Key);
		L = FMath::FInterpConstantTo(L, bOn ? 1.f : 0.f, FMath::Min(DeltaTime, 0.1f), 1.f / FMath::Max(bOn ? T->Fade : FadeOut, 0.05f));
		if (!bOn && L <= 0.f)
		{
			if (Pair.Value->IsPlaying())
			{
				Pair.Value->Stop();
			}
			continue;
		}
		// Gleiche Leistung beim Überblenden, sonst entsteht in der Mitte ein Loch. Nie ganz 0, sonst stoppt die Engine das Stück.
		Pair.Value->SetVolumeMultiplier(FMath::Max(FMath::Sin(L * UE_HALF_PI) * T->Volume * Group, 0.0001f));
		if (bOn && !Pair.Value->IsPlaying() && Group > 0.f)
		{
			Pair.Value->Play();
		}
	}
}
