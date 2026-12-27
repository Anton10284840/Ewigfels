// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Missionen M101 bis M103: Welt-Daten lesbar, Ablauf von Anfang bis Ende mit den echten Quest-Daten.

#include "Misc/AutomationTest.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "Save/EwigfelsSaveSubsystem.h"
#include "World/EwigfelsMissionData.h"
#include "WorldState/EwigfelsWorldStateSubsystem.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace EwigfelsMissionTest
{
	struct FStep { const TCHAR* Kind; const TCHAR* Target; int32 Count = 1; };

	/** Spielt die Ziele einer Mission der Reihe nach durch. */
	bool Play(FAutomationTestBase& Test, UEwigfelsQuestSubsystem& Quests, FName Id, TConstArrayView<FStep> Steps)
	{
		Quests.StartQuest(Id, true);
		for (const FStep& Step : Steps)
		{
			for (int32 i = 0; i < Step.Count; ++i)
			{
				Test.TestEqual(FString::Printf(TEXT("%s %s zaehlt"), Step.Kind, Step.Target), Quests.ReportEvent(Step.Kind, Step.Target), 1);
			}
		}
		return Test.TestTrue(*FString::Printf(TEXT("%s fertig"), *Id.ToString()), Quests.GetQuestStatus(Id) == EEwigfelsQuestStatus::Completed);
	}
}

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
	TestTrue(TEXT("Anfang als Kind, noch ohne eigene Zauber"), First && First->Figure == TEXT("Kind") && !First->bMagic);
	const FEwigfelsMissionStage* Camp = World->Stages.Find(TEXT("s0d_lager"));
	TestTrue(TEXT("im Lager Teenager in Waldkleidung, mit Zaubern"), Camp && Camp->Figure == TEXT("Wald") && Camp->bMagic);

	FEwigfelsMissionDef Broken;
	FString Error;
	TestFalse(TEXT("Ding ohne Ort wird abgelehnt"), FEwigfelsMissionDef::Parse(TEXT("{\"quest\":\"X\",\"props\":[{\"id\":\"a\"}]}"), Broken, Error));
	TestFalse(TEXT("unbekannter Verbund wird abgelehnt"), FEwigfelsMissionDef::Parse(TEXT("{\"quest\":\"X\",\"props\":[{\"id\":\"a\",\"puzzle\":\"b\",\"spots\":[[0,0,0]]}]}"), Broken, Error));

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

	EwigfelsMissionTest::Play(*this, *Quests, TEXT("M101"), {
		{ TEXT("custom"), TEXT("Tutorial_Movement") }, { TEXT("interact"), TEXT("Kerzenfalter") }, { TEXT("dialogue"), TEXT("D_M101_Hanne") },
		{ TEXT("interact"), TEXT("Riss_Ausbruch") }, { TEXT("interact"), TEXT("Riss_Versagt") }, { TEXT("reach"), TEXT("M101_Haustuer") },
		{ TEXT("reach"), TEXT("M101_Wald_1") }, { TEXT("reach"), TEXT("M101_Wald_2") }, { TEXT("reach"), TEXT("M101_Wald_3") },
		{ TEXT("cast"), TEXT("A_Funkenschnipp") }, { TEXT("interact"), TEXT("Lagerkreis") }, { TEXT("defeat"), TEXT("Pilzbrut"), 8 },
		{ TEXT("defeat"), TEXT("Haescher"), 7 }, { TEXT("defeat"), TEXT("Haescher_Siegel"), 3 }, { TEXT("dialogue"), TEXT("D_M101_Wald") }, { TEXT("reach"), TEXT("M101_Steg") },
		{ TEXT("dialogue"), TEXT("D_M101_Lio") }, { TEXT("cast"), TEXT("A_Funkenschnipp") }, { TEXT("interact"), TEXT("Irrlichter") },
		{ TEXT("defeat"), TEXT("Haescher"), 5 }, { TEXT("defeat"), TEXT("Schildtraeger") }, { TEXT("reach"), TEXT("M101_Tor") }, { TEXT("interact"), TEXT("Torlaternen") },
		{ TEXT("defeat"), TEXT("Haescher_Kord") }, { TEXT("dialogue"), TEXT("D_M101_Edda") } });
	TestTrue(TEXT("Siegel gelernt"), State->HasFlag(TEXT("Weise_A_Funkenschnipp")));
	TestTrue(TEXT("Lio mag den Spieler"), State->GetValue(EEwigfelsStateDomain::Relationship, TEXT("Lio")) >= 5);

	Game->Shutdown();
	Game->RemoveFromRoot();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsMissionSchoolTest, "Ewigfels.Mission.M102_M103",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsMissionSchoolTest::RunTest(const FString& Parameters)
{
	using namespace EwigfelsMissionTest;
	const FEwigfelsMissionDef* Hall = FEwigfelsMissionDef::Find(TEXT("M102"));
	const FEwigfelsMissionDef* Lesson = FEwigfelsMissionDef::Find(TEXT("M103"));
	if (!TestNotNull(TEXT("Missions-Welt M102 geladen"), Hall) || !TestNotNull(TEXT("Missions-Welt M103 geladen"), Lesson))
	{
		return false;
	}
	TestTrue(TEXT("Teller schweben"), Hall->Scenery.ContainsByPredicate([](const FEwigfelsMissionPart& P) { return P.Moves() && P.Circle.Z > 0.f; }));
	int32 Bells = 0;
	for (const FEwigfelsMissionProp& P : Hall->Props)
	{
		Bells += P.Target == TEXT("Turmglocke") && P.If.StartsWith(TEXT("flag:Tower_"));
		if (P.Kind == TEXT("runes"))
		{
			TestEqual(TEXT("jede Platte hat ein Zeichen"), P.PlateMeshes.Num(), P.Spots.Num() + P.Wrong.Num());
		}
	}
	TestEqual(TEXT("vier Turmglocken, je Turm eine"), Bells, 4);
	int32 LastWave = 0;
	for (const FEwigfelsMissionEnemy& E : Lesson->Enemies)
	{
		LastWave = FMath::Max(LastWave, E.Wave);
	}
	TestEqual(TEXT("vier Wellen, zuletzt der Goliath"), LastWave, 3);

	UGameInstance* Game = NewObject<UGameInstance>(GEngine);
	Game->AddToRoot();
	Game->InitializeStandalone();
	UEwigfelsQuestSubsystem* Quests = Game->GetSubsystem<UEwigfelsQuestSubsystem>();
	UEwigfelsWorldStateSubsystem* State = Game->GetSubsystem<UEwigfelsWorldStateSubsystem>();
	Game->GetSubsystem<UEwigfelsSaveSubsystem>()->SetAutosaveInterval(0.f);
	Quests->ResetProgress();
	State->ReplaceData(FEwigfelsWorldStateData());
	Quests->HoldAutoQuests();

	Play(*this, *Quests, TEXT("M102"), {
		{ TEXT("reach"), TEXT("Grosse_Halle_Neue") }, { TEXT("cast"), TEXT("A_Tischlied") },
		{ TEXT("defeat"), TEXT("Tollteller"), 7 }, { TEXT("interact"), TEXT("Bannschalen") }, { TEXT("defeat"), TEXT("Geschirrgolem") }, { TEXT("dialogue"), TEXT("D_M102_Turmsprecher") },
		{ TEXT("interact"), TEXT("Turmglocke") }, { TEXT("custom"), TEXT("Notentreppe_Melodie") }, { TEXT("defeat"), TEXT("Tollteller"), 3 }, { TEXT("defeat"), TEXT("Siegelteller") }, { TEXT("cast"), TEXT("A_Turmmelodie") },
		{ TEXT("dialogue"), TEXT("D_M102_KesselKlaus") }, { TEXT("reach"), TEXT("Turmzimmer_Treppe") },
		{ TEXT("interact"), TEXT("Uniform_Bett") }, { TEXT("interact"), TEXT("Falter_Willkommen") } });
	TestTrue(TEXT("Uniform frei"), State->HasFlag(TEXT("Look_Uniform")));
	TestTrue(TEXT("Tischzauber gelernt"), State->HasFlag(TEXT("Weise_A_Tischlied")));

	Play(*this, *Quests, TEXT("M103"), {
		{ TEXT("dialogue"), TEXT("D_M103_Edda") }, { TEXT("cast"), TEXT("K_Stimmgabel") }, { TEXT("dialogue"), TEXT("D_M103_Edda_Griffel") },
		{ TEXT("interact"), TEXT("Tische_Herde") }, { TEXT("dialogue"), TEXT("D_M103_Probieren") }, { TEXT("interact"), TEXT("Graue_Kerzen") }, { TEXT("dialogue"), TEXT("D_M103_Grell") },
		{ TEXT("custom"), TEXT("Reinklang_Erfolg"), 3 }, { TEXT("defeat"), TEXT("Sandsackpuppe"), 5 }, { TEXT("defeat"), TEXT("Rammpuppe"), 5 },
		{ TEXT("defeat"), TEXT("Puppen_Goliath") }, { TEXT("dialogue"), TEXT("D_M103_Lio") }, { TEXT("interact"), TEXT("Grauer_Falter") } });
	TestTrue(TEXT("Leichtschein gelernt"), State->HasFlag(TEXT("Weise_K_Leichtlauf")));

	Game->Shutdown();
	Game->RemoveFromRoot();
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
