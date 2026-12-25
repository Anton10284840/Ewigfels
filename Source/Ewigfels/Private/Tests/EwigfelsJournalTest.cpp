// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Misc/AutomationTest.h"
#include "UI/EwigfelsJournal.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsJournalTest, "Ewigfels.UI.Reisebuch", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsJournalTest::RunTest(const FString& Parameters)
{
	using M = FEwigfelsMapMath;
	// Norden = -Y, Osten = +X, wie im Dorfplan
	TestEqual(TEXT("Norden"), M::Heading(FVector(0.0, -1.0, 0.0)), 0.f, 0.01f);
	TestEqual(TEXT("Osten"), M::Heading(FVector(1.0, 0.0, 0.0)), 90.f, 0.01f);
	TestEqual(TEXT("Süden"), M::Heading(FVector(0.0, 1.0, 5.0)), 180.f, 0.01f);
	TestEqual(TEXT("Westen"), M::Heading(FVector(-1.0, 0.0, 0.0)), 270.f, 0.01f);

	const FVector2D Center(5000.0, -3000.0);
	TestTrue(TEXT("Mitte"), M::ToMap(FVector(5000.0, -3000.0, 80.0), Center, 20000.f).Equals(FVector2D(0.5, 0.5), 1e-6));
	const FVector2D NorthEast = M::ToMap(FVector(10000.0, -8000.0, 0.0), Center, 20000.f);
	TestTrue(TEXT("Nordosten liegt rechts oben"), NorthEast.X > 0.5 && NorthEast.Y < 0.5);
	TestTrue(TEXT("hin und zurück"), M::ToWorld(NorthEast, Center, 20000.f).Equals(FVector2D(10000.0, -8000.0), 0.01));

	// Ein hoher Klotz auf flachem Grund bekommt eine Tintenlinie an der Kante
	constexpr int32 Size = 64;
	TArray<FColor> Colors, Out;
	Colors.Init(FColor(120, 120, 110), Size * Size);
	TArray<float> Heights;
	Heights.Init(0.f, Size * Size);
	for (int32 Y = 24; Y < 40; ++Y) { for (int32 X = 24; X < 40; ++X) { Heights[Y * Size + X] = 800.f; } }
	M::Ink(Colors, Heights, Size, Out);
	TestEqual(TEXT("Bildgröße"), Out.Num(), Size * Size);
	TestTrue(TEXT("Kante ist dunkler als die Fläche"), Out[32 * Size + 24].R + 40 < Out[32 * Size + 32].R);

	// Nebel: Gesehenes bleibt, wie es ist, Unbekanntes wird verdeckt
	TSet<FIntPoint> Known;
	M::See(Known, FVector(-500.0, 200.0, 0.0));
	TestTrue(TEXT("eigener Platz bekannt"), M::IsKnown(Known, FVector(-500.0, 200.0, 0.0)));
	TestFalse(TEXT("ferner Platz unbekannt"), M::IsKnown(Known, FVector(9000.0, 200.0, 0.0)));
	TArray<FColor> Sheet;
	Sheet.Init(FColor(10, 200, 30), Size * Size);
	M::Fog(Sheet, Size, FVector2D::ZeroVector, 24000.f, Known);
	TestEqual(TEXT("Mitte frei"), Sheet[32 * Size + 31], FColor(10, 200, 30));
	TestTrue(TEXT("Rand im Nebel"), Sheet[32 * Size + 62].G < 200 && Sheet[32 * Size + 62].R > 60);
	return true;
}

#endif
