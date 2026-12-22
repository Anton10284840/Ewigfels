// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Himmel.json: Stunden lückenlos (auch über Mitternacht), kein Sprung beim Tausch von Sonne und Mond, Wetter vollständig.

#include "Misc/AutomationTest.h"
#include "World/EwigfelsSky.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsSkyTest, "Ewigfels.World.Himmel",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsSkyTest::RunTest(const FString& Parameters)
{
	const FEwigfelsSkyData& Data = FEwigfelsSkyData::Get();
	if (!TestTrue(TEXT("Himmel.json geladen"), Data.Keys.Num() >= 2 && Data.Weather.Num() > 0))
	{
		return false;
	}
	auto SunAt = [&Data](float Hour)
	{
		const FEwigfelsSkyKey* A = nullptr;
		const FEwigfelsSkyKey* B = nullptr;
		float T = 0.f;
		Data.Around(Hour, A, B, T);
		return FMath::Lerp(A->Sun, B->Sun, T);
	};
	float Last = SunAt(0.f);
	for (float Hour = 0.05f; Hour < 24.f; Hour += 0.05f)
	{
		const float Sun = SunAt(Hour);
		TestTrue(FString::Printf(TEXT("kein Lichtsprung um %.2f Uhr"), Hour), FMath::Abs(Sun - Last) < 0.12f);
		Last = Sun;
	}
	TestTrue(TEXT("Mitternacht ohne Sprung"), FMath::Abs(SunAt(23.99f) - SunAt(0.f)) < 0.01f);
	TestTrue(TEXT("Licht aus, wenn der Mond kommt"), SunAt(Data.NightFrom) < 0.01f);
	TestTrue(TEXT("Licht aus, wenn der Mond geht"), SunAt(Data.NightTo) < 0.01f);
	TestEqual(TEXT("Kartenlicht unverändert"), SunAt(Data.MapHour), 1.f);
	for (const TCHAR* Id : { TEXT("klar"), TEXT("nebel"), TEXT("regen"), TEXT("gewitter") })
	{
		TestTrue(FString::Printf(TEXT("Wetter %s da"), Id), Data.Weather.ContainsByPredicate([Id](const FEwigfelsWeather& W) { return W.Id == FName(Id); }));
	}
	FEwigfelsSkyData Broken;
	FString Error;
	TestFalse(TEXT("Stunde ohne hour wird abgelehnt"), FEwigfelsSkyData::Parse(TEXT("{\"keys\":[{\"sun\":1}],\"weather\":[]}"), Broken, Error));
	return true;
}

#endif
