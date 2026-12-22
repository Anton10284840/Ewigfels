// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Zielhilfe: zieht zum Ziel, nie darüber hinaus, außerhalb des Kegels und bei Stärke 0 gar nicht.

#include "Misc/AutomationTest.h"
#include "Character/EwigfelsAimAssistComponent.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsAimAssistTest, "Ewigfels.Combat.Zielhilfe",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsAimAssistTest::RunTest(const FString& Parameters)
{
	using A = UEwigfelsAimAssistComponent;
	const FVector2D Off(4.0, 0.0);
	const FVector2D None = FVector2D::ZeroVector;
	TestTrue(TEXT("zieht zum Ziel"), A::Pull(Off, None, 11.f, 0.7f, 0.016f).X > 0.0);
	TestTrue(TEXT("nie darueber hinaus"), A::Pull(FVector2D(0.2, 0.0), None, 11.f, 1.f, 5.f).X <= 0.2);
	TestTrue(TEXT("ausserhalb nichts"), A::Pull(FVector2D(12.0, 0.0), FVector2D(1.0, 0.0), 11.f, 1.f, 0.016f).IsZero());
	TestTrue(TEXT("Staerke 0 = aus"), A::Pull(Off, FVector2D(1.0, 0.0), 11.f, 0.f, 0.016f).IsZero());
	TestTrue(TEXT("Maus schwaecher als Controller"), A::Pull(Off, None, 6.f, 0.25f, 0.016f).X < A::Pull(Off, None, 11.f, 0.7f, 0.016f).X);
	TestTrue(TEXT("geht nur teilweise mit"), A::Pull(None, FVector2D(1.0, 0.0), 11.f, 1.f, 0.016f).X < 1.0);
	// Unabhängig von der Bildrate: 1 Schritt oder 4 kleine ergeben ungefähr dasselbe
	FVector2D O = Off;
	for (int32 i = 0; i < 4; ++i) { O -= A::Pull(O, None, 11.f, 0.7f, 0.004f); }
	TestTrue(TEXT("bildratenfest"), FMath::Abs((Off.X - O.X) - A::Pull(Off, None, 11.f, 0.7f, 0.016f).X) < 0.02);
	TestEqual(TEXT("Reibung am Rand = frei"), A::Friction(11.f, 11.f, 1.f), 1.f);
	TestTrue(TEXT("Reibung in der Mitte"), A::Friction(0.f, 11.f, 1.f) < 0.5f && A::Friction(0.f, 11.f, 1.f) > 0.f);
	return true;
}

#endif
