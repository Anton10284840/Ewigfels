// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Begleiter: Begleiter.json lesbar, jeder Zuruf da, Aussehen und Kampfwerte vorhanden.

#include "Misc/AutomationTest.h"
#include "AI/EwigfelsCompanion.h"
#include "World/EwigfelsMissionData.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsCompanionTest, "Ewigfels.AI.Begleiter",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsCompanionTest::RunTest(const FString& Parameters)
{
	const FEwigfelsCompanionDef* Lio = FEwigfelsCompanionDef::Find(TEXT("Lio"));
	if (!TestNotNull(TEXT("Lio geladen"), Lio))
	{
		return false;
	}
	for (int32 i = 0; i < static_cast<int32>(EEwigfelsBark::Count); ++i)
	{
		TestTrue(FString::Printf(TEXT("Zuruf %d hat mindestens zwei Sätze"), i), Lio->Barks[i].Num() >= 2);
	}
	const FEwigfelsMissionDef* Mission = FEwigfelsMissionDef::Find(Lio->LookMission);
	TestTrue(TEXT("Vorbild fürs Aussehen da"), Mission && Mission->Npcs.ContainsByPredicate([Lio](const FEwigfelsMissionNpc& N) { return N.Id == Lio->LookNpc; }));

	TArray<FEwigfelsCompanionDef> Out;
	FString Error;
	TestFalse(TEXT("Begleiter ohne creature wird abgelehnt"), FEwigfelsCompanionDef::Parse(TEXT("{\"companions\":[{\"id\":\"X\"}]}"), Out, Error));
	return true;
}

#endif
