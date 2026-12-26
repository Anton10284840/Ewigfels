// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Misc/AutomationTest.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "World/EwigfelsPlaces.h"
#include "Engine/GameInstance.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsInventoryTest, "Ewigfels.Welt.TascheUndLaeden", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsInventoryTest::RunTest(const FString& Parameters)
{
	UGameInstance* GI = NewObject<UGameInstance>(GEngine);
	GI->InitializeStandalone(TEXT("TascheTest"));
	UEwigfelsInventorySubsystem* Bag = GI->GetSubsystem<UEwigfelsInventorySubsystem>();
	const FName Bun(TEXT("Zimtschnecke"));
	const FEwigfelsItemDef* Def = Bag ? Bag->FindItem(Bun) : nullptr;
	if (!TestNotNull(TEXT("Zimtschnecke steht in den Daten"), Def))
	{
		GI->Shutdown();
		return false;
	}
	const int32 Before = Bag->GetGold();
	TestFalse(TEXT("ohne Geld kein Kauf"), Bag->SpendGold(Before + 1));
	Bag->AddGold(Def->Price);
	TestTrue(TEXT("Kauf"), Bag->Buy(Bun));
	TestEqual(TEXT("bezahlt"), Bag->GetGold(), Before);
	TestEqual(TEXT("in der Tasche"), Bag->GetCount(Bun), 1);
	TestTrue(TEXT("Verkauf"), Bag->Sell(Bun));
	TestEqual(TEXT("halber Preis zurück"), Bag->GetGold(), Before + Def->Price / 2);
	TestFalse(TEXT("nichts mehr zu verkaufen"), Bag->Sell(Bun));

	// Belohnungen kommen über das Auftragssystem an
	FEwigfelsQuestRewards Rewards;
	Rewards.Gold = 25;
	Rewards.Items = { TEXT("Schal_Hanne") };
	const int32 Gold = Bag->GetGold();
	GI->GetSubsystem<UEwigfelsQuestSubsystem>()->OnQuestRewarded.Broadcast(TEXT("M101"), Rewards);
	TestEqual(TEXT("Belohnung in Kronen"), Bag->GetGold(), Gold + 25);
	TestEqual(TEXT("Belohnung in der Tasche"), Bag->GetCount(TEXT("Schal_Hanne")), 1);
	TestFalse(TEXT("Andenken sind unverkäuflich"), Bag->Sell(TEXT("Schal_Hanne")));
	TestTrue(TEXT("Bosse zahlen mehr"), Bag->CoinsFor(400.f, true) > Bag->CoinsFor(400.f, false));

	const FEwigfelsPlaceDef* Village = FEwigfelsPlaceDef::Find(TEXT("L_Kesselbrunn"));
	const FEwigfelsPlaceDef* Castle = FEwigfelsPlaceDef::Find(TEXT("L_Benchmark_Hof"));
	TestTrue(TEXT("Händler und Spiegel im Dorf"), Village && Village->People.Num() >= 5 && Village->Mirrors.Num() >= 3);
	TestTrue(TEXT("Weg hin und zurück"), Village && Castle && Village->Signs.Num() >= 1 && Castle->Signs.Num() >= 1);
	for (const TCHAR* Forest : { TEXT("L_Wald_Froehlich"), TEXT("L_Wald_Duester") })
	{
		const FEwigfelsPlaceDef* Place = FEwigfelsPlaceDef::Find(Forest);
		TestTrue(TEXT("Rückweg aus dem Wald"), Place && Place->Signs.Num() == 1);
	}
	GI->Shutdown();
	return true;
}

#endif
