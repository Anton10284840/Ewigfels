// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Misc/AutomationTest.h"
#include "Settings/EwigfelsDifficulty.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsDifficultyTest, "Ewigfels.Combat.Schwierigkeit", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsDifficultyTest::RunTest(const FString& Parameters)
{
	const TArray<FEwigfelsDifficulty>& L = FEwigfelsDifficulty::GetLevels();
	if (!TestEqual(TEXT("vier Stufen"), L.Num(), 4))
	{
		return false;
	}
	TestTrue(TEXT("zweite Stufe ist Normal"), L[1].Id == TEXT("Normal") && L[1].EnemyDamage == 1.f && L[1].Parry == 1.f && L[1].MeleeAttackers == 2);
	for (int32 i = 1; i < L.Num(); ++i)
	{
		const FString Name = L[i].Id.ToString();
		TestTrue(Name + TEXT(": Gegner schlagen härter"), L[i].EnemyDamage > L[i - 1].EnemyDamage);
		TestTrue(Name + TEXT(": Gegner halten mehr aus"), L[i].EnemyHealth > L[i - 1].EnemyHealth && L[i].BossHealth > L[i - 1].BossHealth);
		TestTrue(Name + TEXT(": weniger Zeit"), L[i].Warning < L[i - 1].Warning && L[i].Pause < L[i - 1].Pause && L[i].Parry < L[i - 1].Parry);
		TestTrue(Name + TEXT(": nicht weniger Angreifer"), L[i].MeleeAttackers >= L[i - 1].MeleeAttackers);
	}
	TestEqual(TEXT("Boss holt in Geschichte doppelt so lang aus"), L[0].WarningFor(0.8f, true), 1.6f, 0.001f);
	TestEqual(TEXT("Ausholen bleibt lesbar"), L[3].WarningFor(0.45f, false), FEwigfelsDifficulty::MinWarning, 0.001f);
	TestEqual(TEXT("kurze Angriffe werden nicht länger"), L[3].WarningFor(0.2f, false), 0.2f, 0.001f);
	TestFalse(TEXT("Schwer ohne Meister-Angriffe"), L[2].bMasterSpells);
	TestTrue(TEXT("Meister mit Meister-Angriffen"), L[3].bMasterSpells);
	TestTrue(TEXT("Tests laufen auf Normal"), FEwigfelsDifficulty::Get().Id == TEXT("Normal"));

	TArray<FEwigfelsDifficulty> Out;
	FString Error;
	TestFalse(TEXT("kaputtes JSON"), FEwigfelsDifficulty::Parse(TEXT("{"), Out, Error));
	TestFalse(TEXT("leere Liste"), FEwigfelsDifficulty::Parse(TEXT("{\"levels\": []}"), Out, Error));
	return true;
}

#endif
