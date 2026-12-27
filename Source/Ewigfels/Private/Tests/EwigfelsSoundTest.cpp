// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Klang.json: jeder Grundton der Weisen hat Klänge, alle fest eingebauten Namen gibt es, Böden finden ihre Schritte.

#include "Misc/AutomationTest.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "World/EwigfelsMusic.h"
#include "World/EwigfelsScenerySubsystem.h"
#include "World/EwigfelsSound.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsSoundTest, "Ewigfels.World.Klang",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsSoundTest::RunTest(const FString& Parameters)
{
	const FEwigfelsSoundData& Data = FEwigfelsSoundData::Get();
	for (const TCHAR* Tone : { TEXT("Glut"), TEXT("Firn"), TEXT("Strom"), TEXT("Hall"), TEXT("Grund"), TEXT("Quell"), TEXT("Wachs"), TEXT("Urton"), TEXT("Licht"), TEXT("Dunkel"), TEXT("Hieb") })
	{
		TestTrue(FString::Printf(TEXT("%s: Loslassen"), Tone), Data.Sounds.Contains(FName(*FString::Printf(TEXT("%s_Los"), Tone))));
		TestTrue(FString::Printf(TEXT("%s: Einschlag"), Tone), Data.Sounds.Contains(FName(*FString::Printf(TEXT("%s_Ein"), Tone))));
	}
	for (const TCHAR* Id : { TEXT("Donner"), TEXT("Laden"), TEXT("Treffer"), TEXT("HeldTreffer"), TEXT("Block"), TEXT("Parade"), TEXT("Abprall"), TEXT("Bruch"),
		TEXT("Tod"), TEXT("Ausweichen"), TEXT("Aufkommen"), TEXT("SchrittStein"), TEXT("SchrittNass"), TEXT("UiWechsel"), TEXT("UiOk"), TEXT("AuftragNeu"), TEXT("AuftragFertig"), TEXT("SchildAuf"), TEXT("SchildZu") })
	{
		const FEwigfelsSoundDef* Def = Data.Sounds.Find(Id);
		TestTrue(FString::Printf(TEXT("%s da"), Id), Def && Def->Assets.Num() > 0 && !Def->bLoop);
	}
	for (const TCHAR* Id : { TEXT("Regen"), TEXT("Wind"), TEXT("Grillen"), TEXT("Voegel") })
	{
		const FEwigfelsSoundDef* Def = Data.Sounds.Find(Id);
		TestTrue(FString::Printf(TEXT("%s ist eine Schleife"), Id), Def && Def->bLoop && Def->Group == EEwigfelsSoundGroup::Ambience);
	}
	TestEqual(TEXT("Gras"), Data.StepFor(TEXT("MI_Akad_Gras Hof")), FName(TEXT("SchrittGras")));
	TestEqual(TEXT("Holz"), Data.StepFor(TEXT("MI_Holz Steg")), FName(TEXT("SchrittHolz")));
	TestEqual(TEXT("sonst Stein"), Data.StepFor(TEXT("MI_Unbekannt")), FName(TEXT("SchrittStein")));

	TestEqual(TEXT("Waldboden"), Data.StepFor(TEXT("MI_Akad_Waldboden X")), FName(TEXT("SchrittLaub")));
	TestEqual(TEXT("Erde"), Data.StepFor(TEXT("MI_Akad_Erde X")), FName(TEXT("SchrittErde")));

	FEwigfelsSpellDef Spell;
	Spell.Id = TEXT("fluch_kugel");
	TestEqual(TEXT("Fluch klingt dunkel"), Data.FamilyFor(Spell), FString(TEXT("Dunkel")));
	Spell.Id = TEXT("unbekannt");
	TestEqual(TEXT("ohne Zuordnung Hall"), Data.FamilyFor(Spell), FString(TEXT("Hall")));
	TestTrue(TEXT("Menschen haben keine Tierstimme"), Data.VoiceFor(TEXT("Novize")).IsEmpty());
	for (const TPair<FString, FString>& P : Data.Spells)
	{
		TestTrue(P.Key + TEXT(": Familie da"), Data.Sounds.Contains(FName(*(P.Value + TEXT("_Los")))) && Data.Sounds.Contains(FName(*(P.Value + TEXT("_Ein")))));
	}
	for (const TPair<FString, FString>& P : Data.Voices)
	{
		TestTrue(P.Key + TEXT(": Stimme da"), Data.Sounds.Contains(FName(*(P.Value + TEXT("_Ruf")))) && Data.Sounds.Contains(FName(*(P.Value + TEXT("_Schmerz")))));
	}

	FEwigfelsSoundData Broken;
	FString Error;
	TestFalse(TEXT("unbekannte Gruppe wird abgelehnt"), FEwigfelsSoundData::Parse(TEXT("{\"sounds\":{\"X\":{\"group\":\"quatsch\"}}}"), Broken, Error));
	// Durch Gras, Laub und Efeu läuft man hindurch, an Mauern und Beeten nicht
	TestTrue(TEXT("Gras ist weich"), UEwigfelsScenerySubsystem::IsSoftPlant(TEXT("SM_Akad_Gras_A")));
	TestTrue(TEXT("Efeu ist weich"), UEwigfelsScenerySubsystem::IsSoftPlant(TEXT("SM_Akad_Efeu_B")));
	TestFalse(TEXT("Beet trägt"), UEwigfelsScenerySubsystem::IsSoftPlant(TEXT("SM_Akad_Beet")));
	TestFalse(TEXT("Mauer hält"), UEwigfelsScenerySubsystem::IsSoftPlant(TEXT("SM_Akad_Mauer")));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsMusicTest, "Ewigfels.World.Musik",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsMusicTest::RunTest(const FString& Parameters)
{
	const FEwigfelsMusicData& Data = FEwigfelsMusicData::Get();
	TestTrue(TEXT("Musik.json gelesen"), Data.Tracks.Num() > 0);
	for (const TArray<FEwigfelsMusicPlace>* List : { &Data.Missions, &Data.Zones, &Data.Maps })
	{
		for (const FEwigfelsMusicPlace& P : *List)
		{
			for (const TMap<FName, float>* Loops : { &P.Loops, &P.NightLoops })
			{
				for (const TPair<FName, float>& L : *Loops)
				{
					const FEwigfelsSoundDef* Def = FEwigfelsSoundData::Get().Sounds.Find(L.Key);
					TestTrue(L.Key.ToString() + TEXT(" ist eine Schleife"), Def && Def->bLoop);
				}
			}
		}
	}

	FEwigfelsMusicSituation S;
	S.Map = TEXT("L_Benchmark_Hof");
	TestEqual(TEXT("Hof am Tag"), Data.TrackFor(S), FName(TEXT("Schloss_Tag")));
	S.bNight = true;
	TestEqual(TEXT("Hof bei Nacht"), Data.TrackFor(S), FName(TEXT("Schloss_Nacht")));
	S.Zone = TEXT("Wald_Duester");
	TestEqual(TEXT("Zone vor Karte, ohne Nachtstück gilt der Tag"), Data.TrackFor(S), FName(TEXT("Wald_Duester")));
	S.Quest = TEXT("M101");
	S.Stage = TEXT("s2_lio");
	TestEqual(TEXT("Mission vor Zone"), Data.TrackFor(S), FName(TEXT("Prolog")));
	S.Stage = TEXT("s4_tor");
	TestEqual(TEXT("Etappe mit eigenem Stück"), Data.TrackFor(S), FName(TEXT("Schloss_Tag")));
	S.bCombat = true;
	TestEqual(TEXT("Kampf vor Mission"), Data.TrackFor(S), Data.Combat);
	S.bBoss = true;
	TestEqual(TEXT("Boss vor Kampf"), Data.TrackFor(S), Data.Boss);
	S.bTitle = true;
	TestEqual(TEXT("Startbildschirm vor allem"), Data.TrackFor(S), Data.Title);
	TestEqual(TEXT("unbekannte Karte bleibt still"), Data.TrackFor(FEwigfelsMusicSituation()), FName());

	FEwigfelsMusicData Broken;
	FString Error;
	TestFalse(TEXT("Tippfehler im Stück fällt auf"), FEwigfelsMusicData::Parse(TEXT("{\"tracks\":{\"A\":{}},\"combat\":\"B\"}"), Broken, Error));
	return true;
}

#endif
