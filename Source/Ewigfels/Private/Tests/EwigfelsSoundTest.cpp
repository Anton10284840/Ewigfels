// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Klang.json: jeder Grundton der Weisen hat Klänge, alle fest eingebauten Namen gibt es, Böden finden ihre Schritte.

#include "Misc/AutomationTest.h"
#include "World/EwigfelsScenerySubsystem.h"
#include "World/EwigfelsSound.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsSoundTest, "Ewigfels.World.Klang",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsSoundTest::RunTest(const FString& Parameters)
{
	const FEwigfelsSoundData& Data = FEwigfelsSoundData::Get();
	for (const TCHAR* Tone : { TEXT("Glut"), TEXT("Firn"), TEXT("Strom"), TEXT("Hall"), TEXT("Grund"), TEXT("Quell"), TEXT("Wachs"), TEXT("Urton") })
	{
		TestTrue(FString::Printf(TEXT("%s: Loslassen"), Tone), Data.Sounds.Contains(FName(*FString::Printf(TEXT("%s_Los"), Tone))));
		TestTrue(FString::Printf(TEXT("%s: Einschlag"), Tone), Data.Sounds.Contains(FName(*FString::Printf(TEXT("%s_Ein"), Tone))));
	}
	for (const TCHAR* Id : { TEXT("Donner"), TEXT("Laden"), TEXT("Treffer"), TEXT("HeldTreffer"), TEXT("Block"), TEXT("Parade"), TEXT("Abprall"), TEXT("Bruch"),
		TEXT("Tod"), TEXT("Ausweichen"), TEXT("Aufkommen"), TEXT("SchrittStein"), TEXT("SchrittNass"), TEXT("UiWechsel"), TEXT("UiOk"), TEXT("AuftragNeu"), TEXT("AuftragFertig") })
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

#endif
