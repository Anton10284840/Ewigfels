// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsMissionDirector.h"
#include "AI/EwigfelsEnemy.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Camera/EwigfelsDialogueCameraComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Dialogue/EwigfelsDialogueRunnerComponent.h"
#include "Ewigfels.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Save/EwigfelsSaveSubsystem.h"
#include "World/EwigfelsChatter.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsMissionProp.h"
#include "World/EwigfelsStoryNPC.h"
#include "World/EwigfelsTestArena.h"
#include "World/EwigfelsSky.h"
#include "WorldState/EwigfelsWorldStateSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UI/EwigfelsTitleMenu.h"
#include "Engine/LocalPlayer.h"

#define LOCTEXT_NAMESPACE "EwigfelsMission"

namespace
{
	constexpr float MissionUpdateRate = 0.1f;
	constexpr float MissionFadeOut = 0.5f;
	constexpr float MissionFadeIn = 0.9f;
	/** Nach dem letzten Ziel: Zeit für den Abschluss, bevor es zurück in den Hof geht. */
	constexpr float MissionEndDelay = 7.f;
	constexpr float MissionFogSeconds = 3.f;
	const FName MissionTutorial(TEXT("Tutorial_Movement"));
	const FLinearColor MissionSayColor(1.f, 0.9f, 0.62f);
}

AEwigfelsMissionDirector::AEwigfelsMissionDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}

void AEwigfelsMissionDirector::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AEwigfelsMissionDirector, MissionId);
	DOREPLIFETIME(AEwigfelsMissionDirector, StageId);
	DOREPLIFETIME(AEwigfelsMissionDirector, MetConditions);
}

void AEwigfelsMissionDirector::BeginPlay()
{
	Super::BeginPlay();
	if (!HasAuthority())
	{
		return;
	}
	if (UEwigfelsQuestSubsystem* Quests = GetQuests())
	{
		Quests->OnQuestEvent.AddDynamic(this, &AEwigfelsMissionDirector::HandleQuestEvent);
		Quests->OnQuestRewarded.AddDynamic(this, &AEwigfelsMissionDirector::HandleQuestRewarded);
	}
	GetWorldTimerManager().SetTimer(UpdateTimer, this, &AEwigfelsMissionDirector::Update, MissionUpdateRate, true, 0.f);
}

void AEwigfelsMissionDirector::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(UpdateTimer);
	GetWorldTimerManager().ClearTimer(FogTimer);
	if (UEwigfelsQuestSubsystem* Quests = GetQuests())
	{
		Quests->OnQuestEvent.RemoveAll(this);
		Quests->OnQuestRewarded.RemoveAll(this);
	}
	Super::EndPlay(EndPlayReason);
}

AEwigfelsMissionDirector* AEwigfelsMissionDirector::Find(const UWorld* World)
{
	if (World)
	{
		for (TActorIterator<AEwigfelsMissionDirector> It(World); It; ++It)
		{
			return *It;
		}
	}
	return nullptr;
}

UEwigfelsQuestSubsystem* AEwigfelsMissionDirector::GetQuests() const
{
	const UGameInstance* GI = GetGameInstance();
	return GI ? GI->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr;
}

const FEwigfelsQuestProgress* AEwigfelsMissionDirector::GetProgress() const
{
	const UEwigfelsQuestSubsystem* Quests = GetQuests();
	return Quests && HasAuthority() && IsMissionActive()
		? Quests->GetSaveData().Quests.FindByPredicate([this](const FEwigfelsQuestProgress& P) { return P.QuestId == MissionId; }) : nullptr;
}

TArray<AEwigfelsCharacter*> AEwigfelsMissionDirector::GetPlayers() const
{
	TArray<AEwigfelsCharacter*> Out;
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		if (AEwigfelsCharacter* Player = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr)
		{
			Out.Add(Player);
		}
	}
	return Out;
}

bool AEwigfelsMissionDirector::IsAnyPlayerBusy() const
{
	for (const AEwigfelsCharacter* Player : GetPlayers())
	{
		if (!Player->GetAppearance()->IsCreated() || Player->GetDialogueRunner()->IsActive() || Player->GetDialogueCamera()->IsDialogueActive()
			|| Player->GetCombat()->IsDead())
		{
			return true;
		}
	}
	return false;
}

// ---------------------------------------------------------------------------
// Start

bool AEwigfelsMissionDirector::Boot()
{
	if (GetPlayers().Num() == 0)
	{
		return false; // Figur kommt gleich; Laden braucht sie für Aussehen und Position
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const UEwigfelsTitleMenuSubsystem* Title = PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsTitleMenuSubsystem>() : nullptr;
	if (Title && Title->IsHoldingStory())
	{
		return false;
	}
	UEwigfelsQuestSubsystem* Quests = GetQuests();
	if (Title && Title->GetChoice() == EEwigfelsTitleChoice::Practice)
	{
		if (Quests)
		{
			Quests->HoldAutoQuests(); // sonst reißt der Prolog einen mit, sobald die Figur fertig ist
		}
		return true;
	}
	UEwigfelsSaveSubsystem* Save = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsSaveSubsystem>() : nullptr;
	const TCHAR* Cmd = FCommandLine::Get();
	// Werkzeug-Läufe (Fotos, Messungen) starten mit -ExecCmds und wollen den leeren Hof
	const bool bToolRun = FParse::Param(Cmd, TEXT("NoStory")) || FCString::Stristr(Cmd, TEXT("ExecCmds=")) != nullptr;
	if (!Quests || !Save || !bAutoStartStory || bToolRun || Quests->GetSaveData().Quests.Num() > 0)
	{
		if (Quests && bToolRun)
		{
			Quests->HoldAutoQuests();
		}
		return true;
	}
	if (!FParse::Param(Cmd, TEXT("NewGame")))
	{
		const FString Level = UWorld::RemovePIEPrefix(GetWorld()->GetPackage()->GetName());
		for (const FEwigfelsSlotInfo& Slot : Save->GetSlots()) // neueste zuerst
		{
			if (Slot.LevelName == Level && Save->LoadFromSlot(Slot.SlotName))
			{
				return true;
			}
		}
	}
	Save->StartNewGame();
	return true;
}

bool AEwigfelsMissionDirector::StartMission(FName QuestId, FName InStageId)
{
	UEwigfelsQuestSubsystem* Quests = GetQuests();
	if (!HasAuthority() || !Quests || !FEwigfelsMissionDef::Find(QuestId))
	{
		return false;
	}
	bBooted = true;
	// Alten Stand der Quest vergessen, dann frisch beginnen
	FEwigfelsQuestSaveData Data = Quests->GetSaveData();
	Data.Quests.RemoveAll([QuestId](const FEwigfelsQuestProgress& P) { return P.QuestId == QuestId; });
	Quests->LoadSaveData(Data);
	Quests->StartQuest(QuestId, true);
	Quests->SetTrackedQuest(QuestId);
	if (!InStageId.IsNone() && !Quests->SetStage(QuestId, InStageId))
	{
		UE_LOG(LogEwigfels, Warning, TEXT("Mission: Etappe '%s' gibt es in %s nicht"), *InStageId.ToString(), *QuestId.ToString());
	}
	StageId = NAME_None; // auch dieselbe Etappe neu aufbauen
	ChangeSeenAt = -1.f;
	return Quests->GetQuestStatus(QuestId) == EEwigfelsQuestStatus::Active;
}

void AEwigfelsMissionDirector::SkipStage()
{
	UEwigfelsQuestSubsystem* Quests = GetQuests();
	const FEwigfelsQuestProgress* Progress = GetProgress();
	const FEwigfelsStageDef* Stage = Progress ? Quest.FindStage(Progress->StageId) : nullptr;
	if (!Quests || !Stage)
	{
		return;
	}
	const FName From = Stage->Id;
	const FName QuestId = MissionId;
	for (const FEwigfelsObjectiveDef& Objective : Stage->Objectives)
	{
		const FEwigfelsQuestProgress* Now = GetProgress();
		if (!Now || Now->StageId != From)
		{
			return;
		}
		if (!Objective.bOptional && !IsObjectiveDone(Objective.Id))
		{
			Quests->CompleteObjective(QuestId, Objective.Id);
		}
	}
}

// ---------------------------------------------------------------------------
// Ablauf

void AEwigfelsMissionDirector::Update()
{
	if (!bBooted)
	{
		bBooted = Boot();
		return;
	}
	const UEwigfelsQuestSubsystem* Quests = GetQuests();
	if (!Quests || GetPlayers().Num() == 0)
	{
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();

	// Welche Mission soll hier laufen? Verfolgte Quest zuerst.
	const FString Map = FPackageName::GetShortName(UWorld::RemovePIEPrefix(GetWorld()->GetPackage()->GetName()));
	FName WantMission;
	FName WantStage;
	for (const FEwigfelsQuestProgress& Progress : Quests->GetSaveData().Quests)
	{
		const FEwigfelsMissionDef* Def = Progress.Status == EEwigfelsQuestStatus::Active ? FEwigfelsMissionDef::Find(Progress.QuestId) : nullptr;
		if (Def && (Def->Map.IsEmpty() || Def->Map == Map) && (WantMission.IsNone() || Progress.QuestId == Quests->GetTrackedQuest()))
		{
			WantMission = Progress.QuestId;
			WantStage = Progress.StageId;
		}
	}

	if (WantMission != MissionId || WantStage != StageId)
	{
		if ((!WantMission.IsNone() && WantStage.IsNone()) || IsAnyPlayerBusy())
		{
			return;
		}
		const FEwigfelsMissionDef* Def = FEwigfelsMissionDef::Find(WantMission);
		const FEwigfelsMissionStage* Stage = Def ? Def->Stages.Find(WantStage) : nullptr;
		if (ChangeSeenAt < 0.f)
		{
			ChangeSeenAt = Now;
		}
		// Beim ersten Aufbau (Spielstart, Laden) gibt es nichts, was nachwirken müsste
		// (die erste Etappe einer Folgemission wirkt mit ihrem delay auf die letzte Etappe davor)
		const float Delay = WantMission.IsNone() ? MissionEndDelay : (!MissionId.IsNone() && !StageId.IsNone() && Stage ? Stage->Delay : 0.f);
		if (Now - ChangeSeenAt < Delay)
		{
			return;
		}
		const bool bTeleport = !Def || MissionId != WantMission || StageId.IsNone() || (Stage && Stage->bHasSpawn && !Stage->bCheckpoint);
		if (bTeleport && !bFading)
		{
			bFading = true;
			SwitchAt = Now + MissionFadeOut + 0.1f;
			FadePlayers(true);
			return;
		}
		if (bFading && Now < SwitchAt)
		{
			return;
		}
		ApplyStage(WantMission, WantStage);
		return;
	}
	ChangeSeenAt = -1.f;

	if (const FEwigfelsMissionDef* Def = IsMissionActive() ? FEwigfelsMissionDef::Find(MissionId) : nullptr)
	{
		if (SayAt >= 0.f && Now >= SayAt && !IsAnyPlayerBusy())
		{
			SayAt = -1.f;
			Say(PendingSay, 5.f);
		}
		SyncPlayers(Def->Stages.Find(StageId));
		CheckRescue(*Def);
		CheckTutorial();
		SpawnProps(*Def);   // durch erledigte Ziele freigeschaltet
		SpawnEnemies(*Def); // nächste Welle
		CheckZones(*Def); // zuletzt: kann die Etappe weiterschalten
	}
}

void AEwigfelsMissionDirector::SyncPlayers(const FEwigfelsMissionStage* Stage)
{
	for (AEwigfelsCharacter* Player : GetPlayers())
	{
		if (UEwigfelsAppearanceComponent* Look = Player->FindComponentByClass<UEwigfelsAppearanceComponent>())
		{
			Look->SetFigureAuthority(Stage ? Stage->Figure : NAME_None);
		}
		if (UEwigfelsSpellCasterComponent* Caster = Player->FindComponentByClass<UEwigfelsSpellCasterComponent>())
		{
			Caster->SetWorldMagicOnly(Stage && !Stage->bMagic);
		}
	}
}

void AEwigfelsMissionDirector::ApplyStage(FName NewMission, FName NewStage)
{
	const bool bNewMission = NewMission != MissionId;
	const bool bRebuild = bNewMission || StageId.IsNone();
	const bool bLeave = NewMission.IsNone();
	if (bRebuild)
	{
		// Alles Alte weg, auch angezündete Laternen
		for (TMap<int32, TObjectPtr<AActor>>* List : { &Npcs, &Props, &Enemies })
		{
			for (const TPair<int32, TObjectPtr<AActor>>& Pair : *List)
			{
				if (IsValid(Pair.Value)) { Pair.Value->Destroy(); }
			}
			List->Reset();
		}
	}
	MissionId = NewMission;
	StageId = NewStage;
	ChangeSeenAt = -1.f;
	SayAt = -1.f;
	TutorialMask = 0;
	TutorialDistance = 0.f;
	LastLocations.Reset();
	FallenAt.Reset();
	ForceNetUpdate();
	Quest = FEwigfelsQuestDef();
	if (UEwigfelsQuestSubsystem* Quests = GetQuests())
	{
		Quests->GetQuestDefinition(MissionId, Quest);
	}
	CheckConditions(FEwigfelsMissionDef::Find(MissionId));
	SetArenaPaused(!bLeave); // vor den Missions-Gegnern: räumt den Platz
	OnRep_Stage();           // Boden zuerst, sonst fallen Figuren durch

	const FEwigfelsMissionDef* Def = FEwigfelsMissionDef::Find(MissionId);
	const FEwigfelsMissionStage* Stage = Def ? Def->Stages.Find(StageId) : nullptr;
	SyncPlayers(Stage);
	SpawnStageActors(Def);
	if (Def && (bRebuild || (Stage && Stage->bHasSpawn && !Stage->bCheckpoint)))
	{
		TeleportToStage(*Def, StageId);
	}
	else if (bLeave)
	{
		TeleportToPlayerStart();
	}
	if (bFading)
	{
		bFading = false;
		FadePlayers(false);
	}
	if (Stage && !Stage->Say.IsEmpty())
	{
		PendingSay = Stage->Say;
		SayAt = GetWorld()->GetTimeSeconds() + 1.5f;
	}
	if (bNewMission && !bLeave)
	{
		QueueMissionBanner(MissionId, false, nullptr);
	}
	if (UEwigfelsSaveSubsystem* Save = GetGameInstance()->GetSubsystem<UEwigfelsSaveSubsystem>())
	{
		Save->Autosave();
	}
	UE_LOG(LogEwigfels, Log, TEXT("Mission: %s Etappe %s aufgebaut"), *MissionId.ToString(), *StageId.ToString());
}

void AEwigfelsMissionDirector::SpawnStageActors(const FEwigfelsMissionDef* Def)
{
	// Was nicht mehr in die Etappe gehört, verschwindet; was bleibt, bleibt (Laternen brennen weiter)
	auto Prune = [this](TMap<int32, TObjectPtr<AActor>>& List, TFunctionRef<bool(int32)> Keep)
	{
		for (auto It = List.CreateIterator(); It; ++It)
		{
			if (!IsValid(It->Value) || !Keep(It->Key))
			{
				if (IsValid(It->Value)) { It->Value->Destroy(); }
				It.RemoveCurrent();
			}
		}
	};
	Prune(Npcs, [this, Def](int32 i) { return Def && Def->Npcs.IsValidIndex(i) && IsHere(Def->Npcs[i].Stages, Def->Npcs[i].If); });
	Prune(Props, [this, Def](int32 i) { return Def && Def->Props.IsValidIndex(i) && IsHere(Def->Props[i].Stages, Def->Props[i].If); });
	Prune(Enemies, [this, Def](int32 i) { return Def && Def->Enemies.IsValidIndex(i) && IsHere(Def->Enemies[i].Stages, Def->Enemies[i].If); });
	if (!Def)
	{
		return;
	}
	UWorld* World = GetWorld();
	constexpr ESpawnActorCollisionHandlingMethod Always = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	for (int32 i = 0; i < Def->Npcs.Num(); ++i)
	{
		const FEwigfelsMissionNpc& N = Def->Npcs[i];
		if (Npcs.Contains(i) || !IsHere(N.Stages, N.If))
		{
			continue;
		}
		const FVector Floor = N.bGround ? FindFloor(N.Location) : N.Location;
		const FTransform At(FRotator(0.f, N.Yaw, 0.f), Floor + FVector(0.f, 0.f, AEwigfelsStoryNPC::HalfHeightOf(N) + 3.f));
		if (AEwigfelsStoryNPC* Npc = World->SpawnActorDeferred<AEwigfelsStoryNPC>(AEwigfelsStoryNPC::StaticClass(), At, this, nullptr, Always))
		{
			Npc->Setup(MissionId, i);
			UGameplayStatics::FinishSpawningActor(Npc, At);
			Npcs.Add(i, Npc);
		}
	}
	SpawnProps(*Def);
	SpawnEnemies(*Def);
}

void AEwigfelsMissionDirector::SpawnProps(const FEwigfelsMissionDef& Def)
{
	for (int32 i = 0; i < Def.Props.Num(); ++i)
	{
		const FEwigfelsMissionProp& P = Def.Props[i];
		if (Props.Contains(i) || !IsHere(P.Stages, P.If) || !IsUnlocked(P.After))
		{
			continue;
		}
		// Schon erledigt (Spielstand mitten in der Etappe)? Dann nicht noch einmal hinstellen.
		const FEwigfelsStageDef* QuestStage = Quest.FindStage(StageId);
		const FEwigfelsObjectiveDef* Objective = QuestStage ? QuestStage->Objectives.FindByPredicate([&P](const FEwigfelsObjectiveDef& O)
			{ return O.Kind == P.Report && O.Target.Equals(P.Target, ESearchCase::IgnoreCase); }) : nullptr;
		if (Objective && IsObjectiveDone(Objective->Id))
		{
			continue;
		}
		const FTransform At(FRotator(0.f, P.Yaw, 0.f), P.bGround ? FindFloor(P.Spots[0]) : P.Spots[0]);
		if (AEwigfelsMissionProp* Prop = GetWorld()->SpawnActorDeferred<AEwigfelsMissionProp>(AEwigfelsMissionProp::StaticClass(), At, this, nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
		{
			Prop->Setup(MissionId, P.Id);
			UGameplayStatics::FinishSpawningActor(Prop, At);
			Props.Add(i, Prop);
		}
	}
}

void AEwigfelsMissionDirector::SpawnEnemies(const FEwigfelsMissionDef& Def)
{
	// Kleinste Welle, in der noch jemand steht oder noch nicht da ist
	int32 OpenWave = MAX_int32;
	bool bMissing = false;
	const float Now = GetWorld()->GetTimeSeconds();
	/** Darf dieser Gegner (noch) neu erscheinen? */
	auto MayAppear = [this](const FEwigfelsMissionEnemy& E)
	{
		return IsHere(E.Stages, E.If) && IsUnlocked(E.After) && (E.Until.IsNone() || !IsObjectiveDone(E.Until));
	};
	for (int32 i = 0; i < Def.Enemies.Num(); ++i)
	{
		const FEwigfelsMissionEnemy& E = Def.Enemies[i];
		const TObjectPtr<AActor>* Known = Enemies.Find(i);
		if (!Known && !MayAppear(E))
		{
			continue;
		}
		const AEwigfelsEnemy* Enemy = Known ? Cast<AEwigfelsEnemy>(Known->Get()) : nullptr;
		const bool bStanding = IsValid(Enemy) && !Enemy->IsDefeated();
		if (Known && !bStanding && !E.Until.IsNone() && MayAppear(E))
		{
			// Nachschub, bis das Ziel geschafft ist; die Pause zählt ab der Niederlage
			if (Now - FallenAt.FindOrAdd(i, Now) >= E.Respawn)
			{
				FallenAt.Remove(i);
				Enemies.Remove(i);
				Known = nullptr;
			}
		}
		bMissing |= !Known;
		if (!Known || bStanding)
		{
			OpenWave = FMath::Min(OpenWave, E.Wave);
		}
	}
	if (!bMissing)
	{
		return;
	}
	for (int32 i = 0; i < Def.Enemies.Num(); ++i)
	{
		const FEwigfelsMissionEnemy& E = Def.Enemies[i];
		if (Enemies.Contains(i) || E.Wave > OpenWave || !MayAppear(E))
		{
			continue;
		}
		const FTransform At(FRotator::ZeroRotator, FindFloor(E.Location) + FVector(0.f, 0.f, 100.f));
		if (AEwigfelsEnemy* Enemy = GetWorld()->SpawnActorDeferred<AEwigfelsEnemy>(AEwigfelsEnemy::StaticClass(), At, this, nullptr,
			ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn))
		{
			Enemy->SetCreatureId(E.Creature);
			EEwigfelsSpellCategory Ward = EEwigfelsSpellCategory::None;
			if (!E.Ward.IsEmpty() && EwigfelsSpells::ParseCategory(E.Ward, Ward)) { Enemy->SetStartWard(Ward); }
			UGameplayStatics::FinishSpawningActor(Enemy, At);
			Enemies.Add(i, Enemy);
		}
	}
}

bool AEwigfelsMissionDirector::IsHere(const TArray<FName>& Stages, const FString& If) const
{
	return FEwigfelsMissionDef::IsInStage(Stages, StageId) && (If.IsEmpty() || MetConditions.Contains(If));
}

void AEwigfelsMissionDirector::CheckConditions(const FEwigfelsMissionDef* Def)
{
	MetConditions.Reset();
	const UEwigfelsWorldStateSubsystem* State = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsWorldStateSubsystem>() : nullptr;
	if (!Def || !State)
	{
		return;
	}
	TSet<FString> Asked;
	auto Ask = [this, State, &Asked](const auto& List)
	{
		for (const auto& Item : List)
		{
			bool bKnown = Item.If.IsEmpty();
			if (!bKnown)
			{
				Asked.Add(Item.If, &bKnown);
			}
			if (!bKnown && State->CheckConditionText(Item.If))
			{
				MetConditions.Add(Item.If);
			}
		}
	};
	Ask(Def->Scenery);
	Ask(Def->Lights);
	Ask(Def->Npcs);
	Ask(Def->Props);
	Ask(Def->Zones);
	Ask(Def->Enemies);
}

void AEwigfelsMissionDirector::SetArenaPaused(bool bPaused)
{
	for (TActorIterator<AEwigfelsTestArena> It(GetWorld()); It; ++It)
	{
		It->SetPaused(bPaused);
	}
}

// ---------------------------------------------------------------------------
// Spieler setzen

void AEwigfelsMissionDirector::FadePlayers(bool bOut) const
{
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		if (APlayerController* PC = It->Get())
		{
			PC->ClientSetCameraFade(true, FColor::Black, bOut ? FVector2D(0.f, 1.f) : FVector2D(1.f, 0.f), bOut ? MissionFadeOut : MissionFadeIn, false, bOut);
		}
	}
}

FVector AEwigfelsMissionDirector::FindFloor(const FVector& Location) const
{
	FHitResult Hit;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsMissionFloor), true);
	const bool bHit = GetWorld()->LineTraceSingleByObjectType(Hit, Location + FVector(0.f, 0.f, 150.f), Location - FVector(0.f, 0.f, 400.f),
		FCollisionObjectQueryParams(ECC_WorldStatic), Params);
	return bHit ? Hit.ImpactPoint : Location;
}

void AEwigfelsMissionDirector::PlacePlayer(AEwigfelsCharacter* Player, const FVector& Floor, float Yaw, bool bGround, int32 Index) const
{
	const FRotator Facing(0.f, Yaw, 0.f);
	// Mitspieler nebeneinander: 0, +90, -90, +180 …
	const float SideStep = ((Index + 1) / 2) * 90.f * (Index % 2 ? 1.f : -1.f);
	FVector At = Floor + Facing.RotateVector(FVector(0.f, SideStep, 0.f));
	At = bGround ? FindFloor(At) : At;
	At.Z += Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.f;
	Player->GetCharacterMovement()->StopMovementImmediately();
	Player->SetActorLocationAndRotation(At, Facing, false, nullptr, ETeleportType::TeleportPhysics);
	if (APlayerController* PC = Cast<APlayerController>(Player->GetController()))
	{
		PC->SetControlRotation(Facing);
		PC->ClientSetRotation(Facing, true);
	}
	Player->ForceNetUpdate();
}

bool AEwigfelsMissionDirector::TeleportToStage(const FEwigfelsMissionDef& Def, FName InStageId)
{
	const FEwigfelsMissionStage* Spawn = nullptr;
	for (const FEwigfelsStageDef& S : Quest.Stages)
	{
		const FEwigfelsMissionStage* Candidate = Def.Stages.Find(S.Id);
		if (Candidate && Candidate->bHasSpawn)
		{
			Spawn = Candidate;
		}
		if (S.Id == InStageId)
		{
			break;
		}
	}
	if (!Spawn)
	{
		return false;
	}
	int32 Index = 0;
	for (AEwigfelsCharacter* Player : GetPlayers())
	{
		PlacePlayer(Player, Spawn->Spawn, Spawn->SpawnYaw, Spawn->bGround, Index++);
	}
	LastLocations.Reset();
	return true;
}

void AEwigfelsMissionDirector::TeleportToPlayerStart()
{
	AGameModeBase* GM = GetWorld()->GetAuthGameMode();
	int32 Index = 0;
	for (AEwigfelsCharacter* Player : GetPlayers())
	{
		if (const AActor* Start = GM ? GM->FindPlayerStart(Player->GetController()) : nullptr)
		{
			PlacePlayer(Player, Start->GetActorLocation(), Start->GetActorRotation().Yaw, true, Index++);
		}
	}
}

// ---------------------------------------------------------------------------
// Ziele

bool AEwigfelsMissionDirector::IsObjectiveDone(FName ObjectiveId) const
{
	const FEwigfelsQuestProgress* Progress = GetProgress();
	if (!Progress || Progress->StageId != StageId)
	{
		return true; // Etappe ist schon weiter
	}
	const FEwigfelsStageDef* Stage = Quest.FindStage(StageId);
	const FEwigfelsObjectiveDef* Objective = Stage
		? Stage->Objectives.FindByPredicate([ObjectiveId](const FEwigfelsObjectiveDef& O) { return O.Id == ObjectiveId; }) : nullptr;
	const int32* Count = Progress->ObjectiveCounts.Find(ObjectiveId);
	return Objective && Count && *Count >= Objective->Count;
}

bool AEwigfelsMissionDirector::HasOpenObjective(FName Kind, const FString& Target) const
{
	const FEwigfelsStageDef* Stage = IsMissionActive() ? Quest.FindStage(StageId) : nullptr;
	const FEwigfelsObjectiveDef* Objective = Stage ? Stage->Objectives.FindByPredicate([Kind, &Target](const FEwigfelsObjectiveDef& O)
		{ return O.Kind == Kind && O.Target.Equals(Target, ESearchCase::IgnoreCase); }) : nullptr;
	return Objective && !IsObjectiveDone(Objective->Id);
}

bool AEwigfelsMissionDirector::IsTutorialOpen() const
{
	return HasOpenObjective(TEXT("custom"), MissionTutorial.ToString());
}

void AEwigfelsMissionDirector::CheckZones(const FEwigfelsMissionDef& Def)
{
	for (const FEwigfelsMissionZone& Zone : Def.Zones)
	{
		if (!IsHere(Zone.Stages, Zone.If) || !IsUnlocked(Zone.After) || !HasOpenObjective(TEXT("reach"), Zone.Target))
		{
			continue;
		}
		for (const AEwigfelsCharacter* Player : GetPlayers())
		{
			const FVector To = Player->GetActorLocation() - Zone.Location;
			if (To.SizeSquared2D() < FMath::Square(Zone.Radius) && FMath::Abs(To.Z) < 500.f)
			{
				GetQuests()->ReportEvent(TEXT("reach"), Zone.Target);
				return; // Etappe kann gewechselt haben
			}
		}
	}
}

void AEwigfelsMissionDirector::CheckTutorial()
{
	if (!IsTutorialOpen())
	{
		return;
	}
	// Selbst zuschauen statt auf Tasten zu hören: gilt auch, wenn die Figur aus dem Blueprint gesteuert wird
	for (AEwigfelsCharacter* Player : GetPlayers())
	{
		const FVector Here = Player->GetActorLocation();
		if (const FVector* Last = LastLocations.Find(Player))
		{
			TutorialDistance += FMath::Min(FVector::Dist2D(Here, *Last), 150.f);
		}
		LastLocations.Add(Player, Here);
		if (TutorialDistance > 300.f)                                                          { TutorialMask |= 1; }
		if (Player->GetCharacterMovement()->IsFalling() && Player->GetVelocity().Z > 50.f)     { TutorialMask |= 2; }
		if (Player->IsDodging())                                                               { TutorialMask |= 4; }
	}
	if (TutorialMask == 7)
	{
		GetQuests()->ReportEvent(TEXT("custom"), MissionTutorial.ToString());
	}
}

void AEwigfelsMissionDirector::ReturnToStageStart()
{
	const FEwigfelsMissionDef* Def = FEwigfelsMissionDef::Find(MissionId);
	if (Def && TeleportToStage(*Def, StageId))
	{
		FadePlayers(false);
	}
}

void AEwigfelsMissionDirector::CheckRescue(const FEwigfelsMissionDef& Def)
{
	const FEwigfelsMissionStage* Stage = Def.Stages.Find(StageId);
	const float RescueZ = Stage ? Stage->RescueZ : -100000.f;
	bool bRescue = false;
	for (AEwigfelsCharacter* Player : GetPlayers())
	{
		if (Player->GetCombat()->IsDead())
		{
			DeadPlayers.Add(Player);
		}
		else if (DeadPlayers.Remove(Player) > 0 || Player->GetActorLocation().Z < RescueZ)
		{
			// Aufgestanden (die Figur setzt sich selbst in den Hof) oder ins Wasser gefallen
			bRescue = true;
		}
	}
	if (bRescue && TeleportToStage(Def, StageId))
	{
		FadePlayers(false);
	}
}

bool AEwigfelsMissionDirector::GetMarkerLocation(FName Marker, FVector& OutLocation) const
{
	const FEwigfelsMissionDef* Def = FEwigfelsMissionDef::Find(MissionId);
	if (!Def || Marker.IsNone())
	{
		return false;
	}
	const FString Name = Marker.ToString();
	for (const TPair<int32, TObjectPtr<AActor>>& Pair : Npcs)
	{
		if (IsValid(Pair.Value) && Def->Npcs.IsValidIndex(Pair.Key) && Name == TEXT("NPC_") + Def->Npcs[Pair.Key].Id.ToString())
		{
			OutLocation = Pair.Value->GetActorLocation() + FVector(0.f, 0.f, 90.f * Def->Npcs[Pair.Key].Height + 35.f);
			return true;
		}
	}
	for (const TPair<int32, TObjectPtr<AActor>>& Pair : Props)
	{
		if (IsValid(Pair.Value) && Def->Props.IsValidIndex(Pair.Key) && Def->Props[Pair.Key].Marker == Marker)
		{
			OutLocation = Pair.Value->GetActorLocation() + FVector(0.f, 0.f, Def->Props[Pair.Key].FlameHeight + 45.f);
			return true;
		}
	}
	for (const FEwigfelsMissionZone& Zone : Def->Zones)
	{
		if (Zone.Target == Name && IsHere(Zone.Stages, Zone.If))
		{
			OutLocation = Zone.Location + FVector(0.f, 0.f, 160.f);
			return true;
		}
	}
	return false;
}

// ---------------------------------------------------------------------------
// Kulisse (läuft auf jeder Maschine)

void AEwigfelsMissionDirector::OnRep_Stage()
{
	const FEwigfelsMissionDef* Def = FEwigfelsMissionDef::Find(MissionId);
	if (BuiltMission != MissionId)
	{
		for (UStaticMeshComponent* Part : SceneryParts) { if (Part) { Part->DestroyComponent(); } }
		for (UPointLightComponent* Part : LightParts)   { if (Part) { Part->DestroyComponent(); } }
		SceneryParts.Reset();
		LightParts.Reset();
		BuiltMission = MissionId;
	}
	if (Def)
	{
		SceneryParts.SetNum(Def->Scenery.Num());
		LightParts.SetNum(Def->Lights.Num());
		for (int32 i = 0; i < Def->Scenery.Num(); ++i)
		{
			const FEwigfelsMissionPart& P = Def->Scenery[i];
			const bool bWant = IsHere(P.Stages, P.If);
			if (!bWant && SceneryParts[i])
			{
				SceneryParts[i]->DestroyComponent();
				SceneryParts[i] = nullptr;
			}
			if (!bWant || SceneryParts[i])
			{
				continue;
			}
			UStaticMesh* Mesh = P.Mesh.IsNull() ? EwigfelsSpellVisuals::GetShape(P.Shape) : Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(P.Mesh));
			if (!Mesh)
			{
				continue; // Zierde ohne Modell weglassen
			}
			UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
			Part->SetMobility(EComponentMobility::Movable);
			Part->SetupAttachment(Root);
			Part->SetStaticMesh(Mesh);
			Part->SetRelativeTransform(P.Transform);
			Part->SetCollisionProfileName(P.bCollision ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
			Part->SetCanEverAffectNavigation(false);
			Part->SetCastShadow(P.bShadow);
			Part->RegisterComponent();
			if (UMaterialInterface* Material = Cast<UMaterialInterface>(EwigfelsSpellVisuals::LoadIfExists(P.Material)))
			{
				Part->SetMaterial(0, Material);
			}
			else if (P.Glow > 0.f)
			{
				EwigfelsSpellVisuals::ApplyGlow(Part, P.Color, P.Glow);
				Part->SetCastShadow(false);
			}
			else if (P.Mesh.IsNull())
			{
				EwigfelsSpellVisuals::ApplySolid(Part, P.Color, 0.75f);
			}
			SceneryParts[i] = Part;
		}
		for (int32 i = 0; i < Def->Lights.Num(); ++i)
		{
			const FEwigfelsMissionLight& L = Def->Lights[i];
			const bool bWant = IsHere(L.Stages, L.If);
			if (!bWant && LightParts[i])
			{
				LightParts[i]->DestroyComponent();
				LightParts[i] = nullptr;
			}
			if (!bWant || LightParts[i])
			{
				continue;
			}
			UPointLightComponent* Light;
			if (L.Cone > 0.f)
			{
				USpotLightComponent* Spot = NewObject<USpotLightComponent>(this);
				Spot->SetOuterConeAngle(L.Cone);
				Spot->SetInnerConeAngle(L.Cone * 0.7f);
				Light = Spot;
			}
			else
			{
				Light = NewObject<UPointLightComponent>(this);
			}
			Light->SetMobility(EComponentMobility::Movable);
			Light->SetupAttachment(Root);
			Light->SetRelativeLocationAndRotation(L.Location, L.Rotation);
			Light->SetIntensityUnits(ELightUnits::Lumens);
			Light->SetIntensity(L.Lumens);
			Light->SetLightColor(L.Color);
			Light->SetAttenuationRadius(L.Radius);
			Light->SetCastShadows(L.bShadow);
			Light->SetVolumetricScatteringIntensity(L.Haze);
			Light->SetSourceRadius(L.bShadow ? 6.f : 0.f); // weiche Schattenkanten
			Light->RegisterComponent();
			LightParts[i] = Light;
		}
	}
	bool bMoves = false;
	for (int32 i = 0; Def && i < SceneryParts.Num(); ++i)
	{
		bMoves |= SceneryParts[i] && Def->Scenery[i].Moves();
	}
	SetActorTickEnabled(bMoves);
	const FEwigfelsMissionStage* Stage = Def ? Def->Stages.Find(StageId) : nullptr;
	StartFog(Stage ? Stage->Fog : 1.f, Stage ? Stage->Hour : -1.f);
}

void AEwigfelsMissionDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const FEwigfelsMissionDef* Def = FEwigfelsMissionDef::Find(BuiltMission);
	const float T = GetWorld()->GetTimeSeconds();
	for (int32 i = 0; Def && i < SceneryParts.Num() && i < Def->Scenery.Num(); ++i)
	{
		const FEwigfelsMissionPart& P = Def->Scenery[i];
		if (!SceneryParts[i] || !P.Moves())
		{
			continue;
		}
		const float Turn = P.Phase + (P.Circle.Z > 0.f ? T / P.Circle.Z : 0.f);
		FVector At = P.Transform.GetLocation();
		if (P.Circle.Z > 0.f)
		{
			At += FVector(P.Circle.X * FMath::Cos(Turn * UE_TWO_PI), P.Circle.Y * FMath::Sin(Turn * UE_TWO_PI), 0.f);
		}
		At.Z += P.Bob * FMath::Sin(T * 1.3f + P.Phase * UE_TWO_PI * 3.f);
		const FQuat Rotation = FQuat(FVector::UpVector, FMath::DegreesToRadians(FMath::Fmod(P.Spin * T, 360.f))) * P.Transform.GetRotation();
		SceneryParts[i]->SetRelativeLocationAndRotation(At, Rotation);
	}
}

void AEwigfelsMissionDirector::StartFog(float Scale, float Hour)
{
	if (!FogActor.IsValid() || !FMath::IsNearlyEqual(Hour, LightHour))
	{
		TActorIterator<AExponentialHeightFog> It(GetWorld());
		if (!It)
		{
			return;
		}
		if (AEwigfelsSky* Sky = AEwigfelsSky::Find(GetWorld()))
		{
			Sky->ShowMapLight(Hour); // sonst wäre der Nebel von gerade eben der Grundwert
		}
		LightHour = Hour;
		FogActor = *It;
		FogBase = FogActor->GetComponent()->FogDensity;
		FogActor->GetComponent()->SetFogDensity(FogBase * FogScale);
	}
	if (FMath::IsNearlyEqual(FogTo, Scale))
	{
		return;
	}
	FogFrom = FogScale;
	FogTo = Scale;
	FogStart = GetWorld()->GetTimeSeconds();
	GetWorldTimerManager().SetTimer(FogTimer, this, &AEwigfelsMissionDirector::UpdateFog, 0.05f, true);
}

void AEwigfelsMissionDirector::UpdateFog()
{
	const float Alpha = FMath::Clamp((GetWorld()->GetTimeSeconds() - FogStart) / MissionFogSeconds, 0.f, 1.f);
	FogScale = FMath::Lerp(FogFrom, FogTo, FMath::SmoothStep(0.f, 1.f, Alpha));
	if (FogActor.IsValid())
	{
		FogActor->GetComponent()->SetFogDensity(FogBase * FogScale);
	}
	if (Alpha >= 1.f || !FogActor.IsValid())
	{
		GetWorldTimerManager().ClearTimer(FogTimer);
	}
}

// ---------------------------------------------------------------------------
// Hinweise, Einblendungen, Belohnung

void AEwigfelsMissionDirector::Say(const FText& Text, float Seconds)
{
	if (HasAuthority() && !Text.IsEmpty())
	{
		Multicast_Say(Text, Seconds);
	}
}

void AEwigfelsMissionDirector::Multicast_Say_Implementation(const FText& Text, float Seconds)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController(); // der eigene Spieler dieser Maschine
	if (AEwigfelsCharacter* Player = PC && PC->IsLocalController() ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr)
	{
		Player->ShowMessage(Text, MissionSayColor, Seconds);
	}
}

void AEwigfelsMissionDirector::QueueMissionBanner(FName QuestId, bool bComplete, const FEwigfelsQuestRewards* Rewards)
{
	FEwigfelsQuestDef Def;
	if (!GetQuests() || !GetQuests()->GetQuestDefinition(QuestId, Def))
	{
		return;
	}
	const FEwigfelsMissionDef* Mission = FEwigfelsMissionDef::Find(QuestId);
	FEwigfelsMissionBanner& Banner = Banners.AddDefaulted_GetRef();
	Banner.Title = Def.Title;
	Banner.bComplete = bComplete;
	Banner.Kicker = bComplete ? LOCTEXT("Done", "Mission geschafft") : LOCTEXT("New", "Neue Mission");
	Banner.Seconds = bComplete ? 9.f : 5.f;
	if (Rewards)
	{
		if (Rewards->Xp > 0)   { Banner.Lines.Add(FText::Format(LOCTEXT("Xp", "+{0} Erfahrung"), Rewards->Xp)); }
		if (Rewards->Gold > 0) { Banner.Lines.Add(FText::Format(LOCTEXT("Gold", "+{0} Gold"), Rewards->Gold)); }
		if (Mission)           { Banner.Lines.Append(Mission->RewardLines); }
	}
	else if (!Mission)
	{
		Banner.Lines.Add(LOCTEXT("Wip", "Diese Mission ist noch im Bau"));
	}
}

const FEwigfelsMissionBanner* AEwigfelsMissionDirector::GetBanner(float& OutAge)
{
	const float Now = GetWorld()->GetRealTimeSeconds();
	while (Banners.Num() > 0)
	{
		FEwigfelsMissionBanner& Banner = Banners[0];
		if (Banner.Start < 0.f)
		{
			Banner.Start = Now + 0.6f;
		}
		OutAge = Now - Banner.Start;
		if (OutAge < 0.f)
		{
			return nullptr;
		}
		if (OutAge < Banner.Seconds)
		{
			return &Banner;
		}
		Banners.RemoveAt(0);
	}
	return nullptr;
}

void AEwigfelsMissionDirector::HandleQuestEvent(FName QuestId, EEwigfelsQuestEvent Event, FName StageOrObjective)
{
	FEwigfelsQuestDef Def;
	if (Event == EEwigfelsQuestEvent::Started && !FEwigfelsMissionDef::Find(QuestId) && GetQuests()->GetQuestDefinition(QuestId, Def)
		&& Def.Type == EEwigfelsQuestType::Main)
	{
		QueueMissionBanner(QuestId, false, nullptr); // Folgemission ohne fertige Welt: ehrlich ansagen
	}
	// Kommt vor dem Etappenwechsel, darum stimmen Etappe und Zähler hier noch
	const FEwigfelsQuestProgress* Progress = Event == EEwigfelsQuestEvent::ObjectiveUpdated && QuestId == MissionId ? GetProgress() : nullptr;
	const FEwigfelsStageDef* Stage = Progress && Progress->StageId == StageId ? Quest.FindStage(StageId) : nullptr;
	const FEwigfelsObjectiveDef* Objective = Stage
		? Stage->Objectives.FindByPredicate([StageOrObjective](const FEwigfelsObjectiveDef& O) { return O.Id == StageOrObjective; }) : nullptr;
	if (!Objective || Progress->ObjectiveCounts.FindRef(Objective->Id) < Objective->Count)
	{
		return;
	}
	Multicast_ObjectiveDone(Objective->Id);
	UEwigfelsInventorySubsystem* Bag = Objective->Gold > 0 ? GetGameInstance()->GetSubsystem<UEwigfelsInventorySubsystem>() : nullptr;
	if (Bag)
	{
		Bag->AddGold(Objective->Gold);
		Multicast_Say(FText::Format(LOCTEXT("BonusDone", "Freiwilliges Ziel geschafft: +{0} Kronen"), Objective->Gold), 4.f);
	}
}

void AEwigfelsMissionDirector::Multicast_ObjectiveDone_Implementation(FName ObjectiveId)
{
	if (UEwigfelsChatterSubsystem* Chatter = GetWorld()->GetSubsystem<UEwigfelsChatterSubsystem>())
	{
		Chatter->ObjectiveDone(ObjectiveId);
	}
}

void AEwigfelsMissionDirector::HandleQuestRewarded(FName QuestId, const FEwigfelsQuestRewards& Rewards)
{
	// Geld, Erfahrung und Gegenstände verbucht UEwigfelsInventorySubsystem
	QueueMissionBanner(QuestId, true, &Rewards);
}

// ---------------------------------------------------------------------------
// Konsole

namespace
{
	AEwigfelsMissionDirector* FindServerDirector(const UWorld* World)
	{
		AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(World);
		return Director && Director->HasAuthority() ? Director : nullptr;
	}

	FAutoConsoleCommandWithWorldAndArgs GMissionStart(
		TEXT("Ewigfels.Mission.Start"),
		TEXT("Mission neu beginnen: Ewigfels.Mission.Start M101 [Etappe]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			AEwigfelsMissionDirector* Director = FindServerDirector(World);
			if (!Director || Args.Num() == 0 || !Director->StartMission(FName(*Args[0]), Args.Num() > 1 ? FName(*Args[1]) : NAME_None))
			{
				UE_LOG(LogEwigfels, Warning, TEXT("Mission: Start nicht moeglich (falsche Karte oder unbekannte Mission)"));
			}
		}));

	FAutoConsoleCommandWithWorld GMissionSkip(
		TEXT("Ewigfels.Mission.Skip"),
		TEXT("Pflichtziele der laufenden Etappe abhaken."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			if (AEwigfelsMissionDirector* Director = FindServerDirector(World))
			{
				Director->SkipStage();
			}
		}));
}

#undef LOCTEXT_NAMESPACE
