// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Quest/EwigfelsQuestTypes.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "EwigfelsInventorySubsystem.generated.h"

class APawn;
class UEwigfelsWorldStateSubsystem;

/** Eintrag aus Content/Data/Items/Gegenstaende.json. */
struct EWIGFELS_API FEwigfelsItemDef
{
	FName Id;
	/** essen, kleidung, ring, siegel, rezept, kodex, reise, tier, andenken. */
	FName Kind = TEXT("andenken");
	FText Name;
	FText Description;
	/** Kaufpreis in Kronen. 0 = unverkäuflich (Belohnung aus der Geschichte). */
	int32 Price = 0;
	/** Beim Benutzen: Leben und Atem zurück. */
	float Heal = 0.f;
	float Atem = 0.f;

	bool IsUsable() const { return Heal > 0.f || Atem > 0.f; }
	int32 GetSellPrice() const { return Price / 2; }
};

/** Laden mit Waren aus Content/Data/World/Laeden.json. */
struct EWIGFELS_API FEwigfelsShopDef
{
	FName Id;
	FText Name;
	FText Greeting;
	TArray<FName> Wares;
};

/**
 * Geldbeutel und Tasche. Die Zahlen liegen im Weltstatus (Player_Gold, Item_<Id>) und werden mit ihm gespeichert.
 * Im Koop führt der Gastgeber die gemeinsame Kasse; Mitspieler können noch nicht selbst einkaufen.
 *
 * Konsole (~): Ewigfels.Tasche.Geld 100 · Ewigfels.Tasche.Gib Apfel 3
 */
UCLASS()
class EWIGFELS_API UEwigfelsInventorySubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	int32 GetGold() const;
	void AddGold(int32 Amount);
	/** false = zu wenig Geld, dann ändert sich nichts. */
	bool SpendGold(int32 Amount);

	int32 GetCount(FName Item) const;
	void AddItem(FName Item, int32 Count = 1);
	bool RemoveItem(FName Item, int32 Count = 1);
	/** Alles in der Tasche, in der Reihenfolge der Datei. */
	TArray<FName> GetOwned() const;

	bool Buy(FName Item);
	bool Sell(FName Item);
	/** Isst oder trinkt etwas. false = nicht da, nicht essbar oder es würde nichts bringen. */
	bool Use(FName Item, APawn* User);

	const FEwigfelsItemDef* FindItem(FName Id) const { return Items.Find(Id); }
	const FEwigfelsShopDef* FindShop(FName Id) const { return Shops.Find(Id); }
	/** Anzeigename, auch für Gegenstände ohne Eintrag. */
	FText GetItemName(FName Id) const;

	/** Kronen für einen besiegten Gegner. */
	static int32 CoinsFor(float MaxHealth, bool bBoss);

	/** Letzte Einnahme fürs HUD: Summe und Echtzeit. */
	int32 GetRecentGain() const { return RecentGain; }
	double GetRecentGainTime() const { return RecentGainTime; }

	static bool ParseItems(const FString& Json, TMap<FName, FEwigfelsItemDef>& Out, FString& OutError);
	static bool ParseShops(const FString& Json, TMap<FName, FEwigfelsShopDef>& Out, FString& OutError);

private:
	UFUNCTION()
	void HandleQuestRewarded(FName QuestId, const FEwigfelsQuestRewards& Rewards);
	void LoadData();
	UEwigfelsWorldStateSubsystem* GetState() const;
	bool IsClient() const;

	TMap<FName, FEwigfelsItemDef> Items;
	TMap<FName, FEwigfelsShopDef> Shops;
	int32 RecentGain = 0;
	double RecentGainTime = -100.0;
};
