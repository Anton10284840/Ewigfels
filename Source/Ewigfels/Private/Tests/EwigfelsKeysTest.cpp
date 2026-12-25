// Copyright Ewigfels. Alle Rechte vorbehalten.

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/EwigfelsInputSetup.h"
#include "InputMappingContext.h"
#include "Misc/AutomationTest.h"
#include "Settings/EwigfelsSettings.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsKeysTest, "Ewigfels.Einstellungen.Tasten", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsKeysTest::RunTest(const FString&)
{
	UEwigfelsSettings* S = UEwigfelsSettings::Get();
	TGuardValue<TMap<FName, FKey>> Restore(S->Keys, {});
	TSet<FKey> Defaults;
	for (const FEwigfelsKeySlot& Slot : UEwigfelsSettings::KeySlots())
	{
		TestFalse(TEXT("Standardtaste doppelt: ") + Slot.Id.ToString(), Defaults.Contains(Slot.Default));
		Defaults.Add(Slot.Default);
	}
	UEwigfelsInputSetup* Setup = UEwigfelsInputSetup::Create(GetTransientPackage());
	auto Has = [Setup](const UInputAction* Action, const FKey& Key)
	{
		return Setup->Context->GetMappings().ContainsByPredicate([&](const FEnhancedActionKeyMapping& M) { return M.Action == Action && M.Key == Key; });
	};
	const int32 Before = Setup->Context->GetMappings().Num();
	TestTrue(TEXT("E spricht an"), Has(Setup->Interact, EKeys::E));

	TestTrue(TEXT("F ist frei"), S->SetKey(TEXT("Interact"), EKeys::F));
	UEwigfelsInputSetup::ReloadKeys();
	TestTrue(TEXT("F spricht an"), Has(Setup->Interact, EKeys::F));
	TestFalse(TEXT("F wird nicht mehr geschluckt"), Has(Setup->Swallow, EKeys::F));
	TestTrue(TEXT("E wird geschluckt"), Has(Setup->Swallow, EKeys::E));
	TestEqual(TEXT("nichts verloren oder doppelt"), Setup->Context->GetMappings().Num(), Before);

	TestTrue(TEXT("Tausch"), S->SetKey(TEXT("Jump"), EKeys::W));
	TestEqual(TEXT("Springen auf W"), S->KeyFor(TEXT("Jump")), FKey(EKeys::W));
	TestEqual(TEXT("Vorwärts auf Leertaste"), S->KeyFor(TEXT("Forward")), FKey(EKeys::SpaceBar));

	TestFalse(TEXT("Esc bleibt fest"), S->SetKey(TEXT("Jump"), EKeys::Escape));
	TestFalse(TEXT("Zaubertaste bleibt fest"), S->SetKey(TEXT("Jump"), EKeys::One));
	TestFalse(TEXT("Controller bleibt fest"), S->SetKey(TEXT("Jump"), EKeys::Gamepad_FaceButton_Top));

	S->Keys.Reset();
	UEwigfelsInputSetup::ReloadKeys();
	TestTrue(TEXT("zurückgesetzt"), Has(Setup->Interact, EKeys::E) && Has(Setup->Jump, EKeys::SpaceBar));
	return true;
}

#endif
