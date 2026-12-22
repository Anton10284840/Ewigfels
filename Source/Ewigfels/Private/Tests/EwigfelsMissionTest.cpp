// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Mission M101: Welt-Daten lesbar, Ablauf von Anfang bis Ende mit den echten Quest-Daten.

#include "Misc/AutomationTest.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Save/EwigfelsSaveSubsystem.h"
#include "World/EwigfelsMissionData.h"
#include "WorldState/EwigfelsWorldStateSubsystem.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsMissionM101Test, "Ewigfels.Mission.M101",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsMissionM101Test::RunTest(const FString& Parameters)
{
	const FEwigfelsMissionDef* World = FEwigfelsMissionDef::Find(TEXT("M101"));
	if (!TestNotNull(TEXT("Missions-Welt M101 geladen"), World))
	{
		return false;
	}
	TestTrue(TEXT("Kulisse da"), World->Scenery.Num() > 50);
	const FEwigfelsMissionStage* First = World->Stages.Find(TEXT("s0_falter"));
	TestTrue(TEXT("Startpunkt da"), First && First->bHasSpawn);

	FEwigfelsMissionDef Broken;
	FString Error;
	TestFalse(TEXT("Ding ohne Ort wird abgelehnt"), FEwigfelsMissionDef::Parse(TEXT("{\"quest\":\"X\",\"props\":[{\"id\":\"a\"}]}"), Broken, Error));

	UGameInstance* Game = NewObject<UGameInstance>(GEngine);
	Game->AddToRoot();
	Game->InitializeStandalone();
	UEwigfelsQuestSubsystem* Quests = Game->GetSubsystem<UEwigfelsQuestSubsystem>();
	UEwigfelsWorldStateSubsystem* State = Game->GetSubsystem<UEwigfelsWorldStateSubsystem>();
	Game->GetSubsystem<UEwigfelsSaveSubsystem>()->SetAutosaveInterval(0.f);
	Quests->ResetProgress();
	State->ReplaceData(FEwigfelsWorldStateData());
	// Übungshof: eine Änderung am Weltstatus (Figur fertig) darf den Prolog nicht starten, ein neues Spiel schon
	Quests->HoldAutoQuests();
	State->SetValue(EEwigfelsStateDomain::Flag, TEXT("Look_Created"), 1);
	TestTrue(TEXT("Übungshof bleibt ohne Prolog"), Quests->GetQuestStatus(TEXT("M101")) == EEwigfelsQuestStatus::NotStarted);
	Quests->StartAvailableAutoQuests();
	TestTrue(TEXT("neues Spiel startet M101"), Quests->GetQuestStatus(TEXT("M101")) == EEwigfelsQuestStatus::Active);

	Quests->StartQuest(TEXT("M101"), true); // evtl. schon per auto_start aktiv
	TestTrue(TEXT("M101 aktiv"), Quests->GetQuestStatus(TEXT("M101")) == EEwigfelsQuestStatus::Active);

	struct FStep { const TCHAR* Kind; const TCHAR* Target; };
	const FStep Steps[] = {
		{ TEXT("interact"), TEXT("Notenfalter_Einladung") }, { TEXT("dialogue"), TEXT("D_M101_Hanne") },
		{ TEXT("custom"), TEXT("Tutorial_Movement") }, { TEXT("reach"), TEXT("M101_Steg") },
		{ TEXT("dialogue"), TEXT("D_M101_Lio") }, { TEXT("cast"), TEXT("A_Funkenschnipp") },
		{ TEXT("reach"), TEXT("M101_Tor") }, { TEXT("dialogue"), TEXT("D_M101_Edda") },
	};
	for (const FStep& Step : Steps)
	{
		TestEqual(FString::Printf(TEXT("%s %s zaehlt"), Step.Kind, Step.Target), Quests->ReportEvent(Step.Kind, Step.Target), 1);
	}
	TestTrue(TEXT("M101 fertig"), Quests->GetQuestStatus(TEXT("M101")) == EEwigfelsQuestStatus::Completed);
	TestTrue(TEXT("Siegel gelernt"), State->HasFlag(TEXT("Weise_A_Funkenschnipp")));
	TestTrue(TEXT("Lio mag den Spieler"), State->GetValue(EEwigfelsStateDomain::Relationship, TEXT("Lio")) >= 5);

	Game->Shutdown();
	Game->RemoveFromRoot();
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
