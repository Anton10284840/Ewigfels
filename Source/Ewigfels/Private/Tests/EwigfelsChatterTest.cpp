// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Kurze Sätze (Gerede.json): Auswahl nach Ort, Etappe, Ziel und Tageszeit, Kennungen der Tonaufnahmen.

#include "Misc/AutomationTest.h"
#include "World/EwigfelsActivity.h"
#include "World/EwigfelsChatter.h"
#include "World/EwigfelsPlaces.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsChatterTest, "Ewigfels.World.Gerede",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsChatterTest::RunTest(const FString& Parameters)
{
	using S = UEwigfelsChatterSubsystem;
	TArray<FEwigfelsChatterLine> Lines;
	FString Error;
	TestFalse(TEXT("Satz ohne id wird abgelehnt"), S::Parse(TEXT("{\"lines\":[{\"kind\":\"tip\",\"text\":\"a\"}]}"), Lines, Error));
	const FString Json = TEXT("{\"lines\":[")
		TEXT("{\"id\":\"tipp\",\"kind\":\"tip\",\"who\":[\"Lio\"],\"where\":[\"M1/s1\"],\"objective\":\"o1\",\"text\":\"a\"},")
		TEXT("{\"id\":\"tag\",\"kind\":\"talk\",\"who\":[\"buerger\"],\"where\":[\"L_Dorf\"],\"time\":\"day\",\"text\":\"a\"},")
		TEXT("{\"id\":\"nacht\",\"kind\":\"talk\",\"who\":[\"buerger\"],\"where\":[\"L_Dorf\"],\"time\":\"night\",\"text\":\"a\"},")
		TEXT("{\"id\":\"ruf\",\"kind\":\"hero_fight\",\"text\":\"a\"},")
		TEXT("{\"id\":\"ruf_m1\",\"kind\":\"hero_fight\",\"where\":[\"M1\"],\"text\":\"a\"}]}");
	if (!TestTrue(TEXT("Beispiel lesbar"), S::Parse(Json, Lines, Error)))
	{
		return false;
	}
	bool bDone = false;
	FEwigfelsChatterPlace Place;
	Place.Map = TEXT("L_Dorf");
	Place.Mission = TEXT("M1");
	Place.Stage = TEXT("s1");
	Place.IsDone = [&bDone](FName) { return bDone; };
	TestEqual(TEXT("Tipp zum offenen Ziel"), S::Match(Lines, TEXT("tip"), TEXT("Lio"), NAME_None, Place, false).Num(), 1);
	TestEqual(TEXT("nur die gemeinte Person"), S::Match(Lines, TEXT("tip"), TEXT("Edda"), NAME_None, Place, false).Num(), 0);
	bDone = true;
	TestEqual(TEXT("geschafft: kein Tipp mehr"), S::Match(Lines, TEXT("tip"), TEXT("Lio"), NAME_None, Place, false).Num(), 0);
	const TArray<const FEwigfelsChatterLine*> Day = S::Match(Lines, TEXT("talk"), TEXT("Marta"), TEXT("buerger"), Place, false);
	TestTrue(TEXT("am Tag der Tagessatz"), Day.Num() == 1 && Day[0]->Id == TEXT("tag"));
	Place.bNight = true;
	const TArray<const FEwigfelsChatterLine*> Night = S::Match(Lines, TEXT("talk"), TEXT("Marta"), TEXT("buerger"), Place, false);
	TestTrue(TEXT("nachts der Nachtsatz"), Night.Num() == 1 && Night[0]->Id == TEXT("nacht"));
	const TArray<const FEwigfelsChatterLine*> Calls = S::Match(Lines, TEXT("hero_fight"), NAME_None, NAME_None, Place, true);
	TestTrue(TEXT("genauer Ort schlägt überall"), Calls.Num() == 1 && Calls[0]->Id == TEXT("ruf_m1"));

	// Echte Daten: jeder in Dorf und Hof hat etwas zu sagen
	TestTrue(TEXT("Gerede.json geladen"), S::All().Num() > 200);
	for (const TCHAR* Map : { TEXT("L_Kesselbrunn"), TEXT("L_Benchmark_Hof") })
	{
		const FEwigfelsPlaceDef* Def = FEwigfelsPlaceDef::Find(Map);
		if (TestNotNull(Map, Def))
		{
			TestTrue(TEXT("Leute da"), Def->People.Num() >= 5);
			for (const FEwigfelsPlaceDef::FPerson& P : Def->People)
			{
				TestTrue(*FString::Printf(TEXT("%s hat etwas zu sagen"), *P.Npc.Id.ToString()), S::HasLines(P.Npc.Id, P.Npc.Role));
				TestTrue(*FString::Printf(TEXT("%s hat zu tun"), *P.Npc.Id.ToString()), P.Npc.Routine.Num() >= 3);
				for (const FEwigfelsNpcTask& Task : P.Npc.Routine)
				{
					TestTrue(*FString::Printf(TEXT("Tätigkeit %s bekannt"), *Task.Activity.ToString()), Task.Activity == FEwigfelsActivity::Home || FEwigfelsActivity::Find(Task.Activity));
					TestTrue(*FString::Printf(TEXT("Gespräch %s hat Sätze"), *Task.Scene.ToString()), Task.Scene.IsNone() || S::SceneLines(Task.Scene).Num() >= 2);
				}
			}
		}
	}

	// Gleiche Rechnung wie Scripts/Tools/stimmen_liste.py
	TestEqual(TEXT("Kennung einer Dialogzeile"), EwigfelsVoice::DialogueId(TEXT("Edda"), FText::FromString(TEXT("Nein. Gestern."))), FName(TEXT("Edda_fd3ccaf9")));
	TestEqual(TEXT("Kennung mit Umlauten"), EwigfelsVoice::DialogueId(TEXT("Edda"), FText::FromString(TEXT("Übung für Ä"))), FName(TEXT("Edda_d9738f7c")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
