// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsChatter.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemy.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Dialogue/EwigfelsDialogueRunnerComponent.h"
#include "Ewigfels.h"
#include "EwigfelsLanguage.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "World/EwigfelsMissionDirector.h"
#include "World/EwigfelsPlaces.h"
#include "World/EwigfelsSky.h"
#include "Components/AudioComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Internationalization/TextInspector.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "EwigfelsChatter"

namespace
{
	constexpr float HeroPause = 11.f;
	/** Erst die Einblendung der Etappe lesen lassen, dann redet die Figur. */
	constexpr float HeroStageDelay = 4.f;
	constexpr float HeroFightRadius = 2500.f;
	constexpr int32 RecentLines = 12;
}

// ---------------------------------------------------------------------------
// Stimmen

UAudioComponent* EwigfelsVoice::Play(const AActor* Speaker, FName Id, FName Voice)
{
	if (!Speaker || !Speaker->GetRootComponent() || Id.IsNone() || Speaker->GetNetMode() == NM_DedicatedServer)
	{
		return nullptr;
	}
	auto Load = [](const FString& Name)
	{
		return Cast<USoundBase>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(FString::Printf(TEXT("/Game/Audio/Stimmen/%s/%s.%s"), *EwigfelsLanguage::Get(), *Name, *Name))));
	};
	USoundBase* Sound = Voice.IsNone() ? nullptr : Load(FString::Printf(TEXT("%s_%s"), *Id.ToString(), *Voice.ToString()));
	if (!Sound)
	{
		Sound = Load(Id.ToString());
	}
	return Sound ? UGameplayStatics::SpawnSoundAttached(Sound, Speaker->GetRootComponent()) : nullptr;
}

FName EwigfelsVoice::DialogueId(const FString& SpeakerId, const FText& Text)
{
	const FString* Source = FTextInspector::GetSourceString(Text);
	const FTCHARToUTF8 Bytes(Source ? **Source : *Text.ToString());
	FMD5 Hash;
	Hash.Update(reinterpret_cast<const uint8*>(Bytes.Get()), Bytes.Length());
	uint8 Digest[16];
	Hash.Final(Digest);
	return FName(*FString::Printf(TEXT("%s_%s"), *SpeakerId, *BytesToHex(Digest, 4).ToLower()));
}

float EwigfelsVoice::ReadSeconds(const FText& Text)
{
	return FMath::Clamp(1.1f + Text.ToString().Len() * 0.05f, 1.6f, 6.f);
}

// ---------------------------------------------------------------------------
// Daten

bool UEwigfelsChatterSubsystem::Parse(const FString& Json, TArray<FEwigfelsChatterLine>& Out, FString& OutError)
{
	Out.Reset();
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid() || !Root->TryGetArrayField(TEXT("lines"), List))
	{
		OutError = TEXT("kein lesbares JSON mit \"lines\"");
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *List)
	{
		const TSharedPtr<FJsonObject> O = Value->AsObject();
		if (!O.IsValid())
		{
			OutError = TEXT("lines: Eintrag ist kein Objekt");
			return false;
		}
		auto Name = [&O](const TCHAR* Field) { FString S; O->TryGetStringField(Field, S); return FName(*S); };
		auto Names = [&O](const TCHAR* Field)
		{
			TArray<FString> Strings;
			O->TryGetStringArrayField(Field, Strings);
			TArray<FName> Result;
			for (const FString& S : Strings) { Result.Add(FName(*S)); }
			return Result;
		};
		FEwigfelsChatterLine& Line = Out.AddDefaulted_GetRef();
		Line.Id = Name(TEXT("id"));
		Line.Kind = Name(TEXT("kind"));
		Line.Who = Names(TEXT("who"));
		Line.Where = Names(TEXT("where"));
		Line.Objective = Name(TEXT("objective"));
		Line.Time = Name(TEXT("time"));
		Line.Scene = Name(TEXT("scene"));
		Line.Text = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("text")));
		Line.Hero = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("hero")));
		if (Line.Id.IsNone() || Line.Kind.IsNone() || Line.Text.IsEmpty())
		{
			OutError = FString::Printf(TEXT("lines: '%s' braucht id, kind und text"), *Line.Id.ToString());
			return false;
		}
	}
	return true;
}

const TArray<FEwigfelsChatterLine>& UEwigfelsChatterSubsystem::All()
{
	static const TArray<FEwigfelsChatterLine> Lines = []()
	{
		TArray<FEwigfelsChatterLine> Result;
		FString Text, Error;
		if (!FFileHelper::LoadFileToString(Text, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data/World/Gerede.json"))) || !Parse(Text, Result, Error))
		{
			UE_LOG(LogEwigfels, Warning, TEXT("Gerede.json: %s"), *Error);
		}
		return Result;
	}();
	return Lines;
}

const FEwigfelsChatterLine* UEwigfelsChatterSubsystem::Find(FName Id)
{
	return All().FindByPredicate([Id](const FEwigfelsChatterLine& L) { return L.Id == Id; });
}

bool UEwigfelsChatterSubsystem::HasLines(FName NpcId, FName Role)
{
	return All().ContainsByPredicate([NpcId, Role](const FEwigfelsChatterLine& L) { return L.Scene.IsNone() && (L.Who.Contains(NpcId) || (!Role.IsNone() && L.Who.Contains(Role))); });
}

TArray<const FEwigfelsChatterLine*> UEwigfelsChatterSubsystem::SceneLines(FName Scene)
{
	TArray<const FEwigfelsChatterLine*> Result;
	for (const FEwigfelsChatterLine& L : All())
	{
		if (!Scene.IsNone() && L.Scene == Scene) { Result.Add(&L); }
	}
	return Result;
}

TArray<const FEwigfelsChatterLine*> UEwigfelsChatterSubsystem::Match(const TArray<FEwigfelsChatterLine>& Lines, FName Kind, FName NpcId, FName Role,
	const FEwigfelsChatterPlace& Place, bool bNarrow)
{
	const FName FullStage(*FString::Printf(TEXT("%s/%s"), *Place.Mission.ToString(), *Place.Stage.ToString()));
	TArray<const FEwigfelsChatterLine*> Result;
	int32 Best = 0;
	for (const FEwigfelsChatterLine& L : Lines)
	{
		if (L.Kind != Kind || (L.Who.Num() > 0 && !L.Who.Contains(NpcId) && (Role.IsNone() || !L.Who.Contains(Role))))
		{
			continue;
		}
		const int32 Fit = L.Where.IsEmpty() ? 0 : L.Where.Contains(FullStage) ? 3 : !Place.Mission.IsNone() && L.Where.Contains(Place.Mission) ? 2 : L.Where.Contains(Place.Map) ? 1 : -1;
		if (Fit < 0 || (!L.Time.IsNone() && (L.Time == TEXT("night")) != Place.bNight)
			|| (!L.Objective.IsNone() && Kind == TEXT("tip") && Place.IsDone && Place.IsDone(L.Objective)))
		{
			continue;
		}
		if (bNarrow && Fit > Best)
		{
			Result.Reset();
			Best = Fit;
		}
		if (!bNarrow || Fit == Best)
		{
			Result.Add(&L);
		}
	}
	return Result;
}

// ---------------------------------------------------------------------------
// Auswahl

bool UEwigfelsChatterSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UEwigfelsChatterSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (InWorld.GetNetMode() != NM_DedicatedServer)
	{
		InWorld.GetTimerManager().SetTimer(WatchTimer, this, &UEwigfelsChatterSubsystem::Watch, 0.5f, true, 2.f);
	}
}

FEwigfelsChatterPlace UEwigfelsChatterSubsystem::Here() const
{
	const UWorld* World = GetWorld();
	FEwigfelsChatterPlace Place;
	Place.Map = FEwigfelsPlaceDef::MapOf(*World);
	if (const AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(World))
	{
		Place.Mission = Director->GetMissionId();
		Place.Stage = Director->GetStageId();
		if (Director->IsMissionActive())
		{
			Place.IsDone = [Director](FName Objective) { return Director->IsObjectiveDone(Objective); };
		}
	}
	if (const AEwigfelsSky* Sky = AEwigfelsSky::Find(World))
	{
		const float Hour = Sky->GetShownHour();
		Place.bNight = Hour >= 20.f || Hour < 6.f;
	}
	return Place;
}

const FEwigfelsChatterLine* UEwigfelsChatterSubsystem::Pick(FName NpcId, FName Role, TArray<FName>& Used) const
{
	const FEwigfelsChatterPlace Place = Here();
	const TArray<const FEwigfelsChatterLine*> Tips = Match(All(), TEXT("tip"), NpcId, Role, Place, false);
	const TArray<const FEwigfelsChatterLine*> Talk = Match(All(), TEXT("talk"), NpcId, Role, Place, false);
	for (int32 Round = 0; Round < 2; ++Round)
	{
		for (const TArray<const FEwigfelsChatterLine*>* List : { &Tips, &Talk })
		{
			TArray<const FEwigfelsChatterLine*> Fresh = List->FilterByPredicate([&Used](const FEwigfelsChatterLine* L) { return !Used.Contains(L->Id); });
			// Was gerade ein anderer gesagt hat, hinten anstellen
			TArray<const FEwigfelsChatterLine*> Unheard = Fresh.FilterByPredicate([this](const FEwigfelsChatterLine* L) { return !Recent.Contains(L->Id); });
			if (Unheard.Num() > 0) { Fresh = MoveTemp(Unheard); }
			if (Fresh.Num() > 0)
			{
				const FEwigfelsChatterLine* Line = Fresh[FMath::RandRange(0, Fresh.Num() - 1)];
				Used.Add(Line->Id);
				Recent.Add(Line->Id);
				if (Recent.Num() > RecentLines) { Recent.RemoveAt(0); }
				return Line;
			}
		}
		// Alles schon gesagt: von vorn, aber nicht gleich dasselbe
		const FName Last = Used.Num() > 0 ? Used.Last() : NAME_None;
		Used.Reset();
		if (Tips.Num() + Talk.Num() > 1) { Used.Add(Last); }
	}
	return nullptr;
}

const FEwigfelsChatterLine* UEwigfelsChatterSubsystem::PickAny(FName Kind, FName NpcId, FName Role) const
{
	TArray<const FEwigfelsChatterLine*> Lines = Match(All(), Kind, NpcId, Role, Here(), true);
	const TArray<const FEwigfelsChatterLine*> Unheard = Lines.FilterByPredicate([this](const FEwigfelsChatterLine* L) { return !Recent.Contains(L->Id); });
	const TArray<const FEwigfelsChatterLine*>& From = Unheard.Num() > 0 ? Unheard : Lines;
	if (From.IsEmpty())
	{
		return nullptr;
	}
	const FEwigfelsChatterLine* Line = From[FMath::RandRange(0, From.Num() - 1)];
	Recent.Add(Line->Id);
	if (Recent.Num() > RecentLines) { Recent.RemoveAt(0); }
	return Line;
}

// ---------------------------------------------------------------------------
// Spielfigur

AEwigfelsCharacter* UEwigfelsChatterSubsystem::LocalPlayer() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController(); // der eigene Spieler dieser Maschine
	return PC && PC->IsLocalController() ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
}

void UEwigfelsChatterSubsystem::HeroLine(AEwigfelsCharacter& Player, FName VoiceId, const FText& Text)
{
	const UEwigfelsAppearanceComponent* Look = Player.FindComponentByClass<UEwigfelsAppearanceComponent>();
	const FString Name = Look ? Look->GetAppearance().Name : FString();
	Player.ShowBark(Name.IsEmpty() ? LOCTEXT("You", "Du") : FText::FromString(Name), Text, EwigfelsVoice::ReadSeconds(Text));
	EwigfelsVoice::Play(&Player, VoiceId, Look ? Look->GetVoice() : NAME_None);
}

void UEwigfelsChatterSubsystem::HeroSays(FName Kind, bool bForce)
{
	AEwigfelsCharacter* Player = LocalPlayer();
	const float Now = GetWorld()->GetTimeSeconds();
	if (!Player || Player->GetCombat()->IsDead() || (Player->GetDialogueRunner() && Player->GetDialogueRunner()->IsActive()))
	{
		return;
	}
	FText Speaker, Text;
	float Alpha = 0.f;
	if (!bForce && (Now < NextHero || Player->GetBark(Speaker, Text, Alpha)))
	{
		return;
	}
	if (const FEwigfelsChatterLine* Line = PickAny(Kind))
	{
		NextHero = Now + HeroPause;
		HeroLine(*Player, Line->Id, Line->Text);
	}
}

void UEwigfelsChatterSubsystem::ObjectiveDone(FName Objective)
{
	const TArray<const FEwigfelsChatterLine*> Lines = Match(All(), TEXT("hero_done"), NAME_None, NAME_None, Here(), true)
		.FilterByPredicate([Objective](const FEwigfelsChatterLine* L) { return L->Objective == Objective; });
	AEwigfelsCharacter* Player = Lines.Num() > 0 ? LocalPlayer() : nullptr;
	if (Player && !Player->GetCombat()->IsDead() && !(Player->GetDialogueRunner() && Player->GetDialogueRunner()->IsActive()))
	{
		const FEwigfelsChatterLine* Line = Lines[FMath::RandRange(0, Lines.Num() - 1)];
		NextHero = GetWorld()->GetTimeSeconds() + HeroPause;
		HeroLine(*Player, Line->Id, Line->Text);
	}
}

void UEwigfelsChatterSubsystem::Watch()
{
	const AEwigfelsCharacter* Player = LocalPlayer();
	if (!Player)
	{
		return;
	}
	WatchFight(*Player);

	const FEwigfelsChatterPlace Place = Here();
	const float Now = GetWorld()->GetTimeSeconds();
	const FName StageKey(*FString::Printf(TEXT("%s/%s"), *Place.Mission.ToString(), *Place.Stage.ToString()));
	if (StageKey != SeenStage)
	{
		SeenStage = StageKey;
		StageAt = Now;
		bStageSaid = Place.Stage.IsNone();
	}
	if (!bStageSaid && Now - StageAt > HeroStageDelay)
	{
		bStageSaid = true;
		if (Match(All(), TEXT("hero_stage"), NAME_None, NAME_None, Place, true).Num() > 0)
		{
			HeroSays(TEXT("hero_stage"), true);
		}
	}
}

void UEwigfelsChatterSubsystem::WatchFight(const AEwigfelsCharacter& Player)
{
	int32 Foes = 0;
	for (TActorIterator<AEwigfelsEnemy> It(GetWorld()); It; ++It)
	{
		const FEwigfelsCreatureDef* Def = It->GetCreatureDef();
		Foes += Def && Def->Behavior != EEwigfelsCreatureBehavior::Dummy && !It->IsDefeated() && UEwigfelsCombatComponent::AreHostile(&Player, *It)
			&& FVector::DistSquared(It->GetActorLocation(), Player.GetActorLocation()) < FMath::Square(HeroFightRadius);
	}
	const UEwigfelsCombatComponent* Combat = Player.GetCombat();
	const bool bLow = !Combat->IsDead() && Combat->GetHealth() < Combat->GetMaxHealth() * 0.3f;
	if (bLow && !bWasLow)
	{
		HeroSays(TEXT("hero_low"), true);
	}
	else if (Foes > 0 && LastFoes == 0)
	{
		HeroSays(TEXT("hero_fight"));
	}
	else if (Foes == 0 && LastFoes > 0)
	{
		HeroSays(TEXT("hero_won"));
	}
	else if (Foes < LastFoes && FMath::FRand() < 0.45f)
	{
		HeroSays(TEXT("hero_kill"));
	}
	bWasLow = bLow;
	LastFoes = Foes;
}

#undef LOCTEXT_NAMESPACE
