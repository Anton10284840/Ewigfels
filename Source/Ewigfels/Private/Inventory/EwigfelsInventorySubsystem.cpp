// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Ewigfels.h"
#include "EwigfelsLanguage.h"
#include "Appearance/EwigfelsAppearanceSubsystem.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "WorldState/EwigfelsWorldStateSubsystem.h"
#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	const FName GoldKey(TEXT("Player_Gold"));
	const FName XpKey(TEXT("Player_XP"));
	FName ItemKey(FName Item) { return FName(*(TEXT("Item_") + Item.ToString())); }

	bool ReadList(const FString& Json, const TCHAR* Field, FString& OutError, TFunctionRef<void(const TSharedPtr<FJsonObject>&, FName)> Read)
	{
		TSharedPtr<FJsonObject> Root;
		const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid() || !Root->TryGetArrayField(Field, List))
		{
			OutError = FString::Printf(TEXT("kein lesbares JSON mit \"%s\""), Field);
			return false;
		}
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject>* Entry = nullptr;
			FString Id;
			if (!Value->TryGetObject(Entry) || !(*Entry)->TryGetStringField(TEXT("id"), Id) || Id.IsEmpty())
			{
				OutError = TEXT("Eintrag ohne id");
				return false;
			}
			Read(*Entry, FName(*Id));
		}
		return true;
	}
}

bool UEwigfelsInventorySubsystem::ParseItems(const FString& Json, TMap<FName, FEwigfelsItemDef>& Out, FString& OutError)
{
	Out.Reset();
	return ReadList(Json, TEXT("items"), OutError, [&Out](const TSharedPtr<FJsonObject>& O, FName Id)
	{
		FEwigfelsItemDef& D = Out.Add(Id);
		D.Id = Id;
		FString Kind;
		if (O->TryGetStringField(TEXT("kind"), Kind)) { D.Kind = FName(*Kind); }
		D.Name = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("name")));
		D.Description = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("text")));
		O->TryGetNumberField(TEXT("price"), D.Price);
		D.Price = FMath::Max(0, D.Price);
		double Number = 0.0;
		if (O->TryGetNumberField(TEXT("heal"), Number)) { D.Heal = static_cast<float>(Number); }
		if (O->TryGetNumberField(TEXT("atem"), Number)) { D.Atem = static_cast<float>(Number); }
	});
}

bool UEwigfelsInventorySubsystem::ParseShops(const FString& Json, TMap<FName, FEwigfelsShopDef>& Out, FString& OutError)
{
	Out.Reset();
	return ReadList(Json, TEXT("shops"), OutError, [&Out](const TSharedPtr<FJsonObject>& O, FName Id)
	{
		FEwigfelsShopDef& D = Out.Add(Id);
		D.Id = Id;
		D.Name = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("name")));
		D.Greeting = EwigfelsLanguage::TextFromJson(O->TryGetField(TEXT("greeting")));
		TArray<FString> Wares;
		O->TryGetStringArrayField(TEXT("wares"), Wares);
		for (const FString& Ware : Wares) { D.Wares.Add(FName(*Ware)); }
	});
}

void UEwigfelsInventorySubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Collection.InitializeDependency<UEwigfelsWorldStateSubsystem>();
	UEwigfelsQuestSubsystem* Quests = Collection.InitializeDependency<UEwigfelsQuestSubsystem>();
	UEwigfelsAppearanceSubsystem* Looks = Collection.InitializeDependency<UEwigfelsAppearanceSubsystem>();
	LoadData();
	if (Quests)
	{
		Quests->OnQuestRewarded.AddDynamic(this, &UEwigfelsInventorySubsystem::HandleQuestRewarded);
	}
	if (Looks)
	{
		Looks->PaymentHandler = [this](APawn*, const FEwigfelsLookShop& Shop, int32 Price)
		{
			const bool bNeedsItem = !Shop.PriceItem.IsNone() && Shop.PriceItemCount > 0;
			if (GetGold() < Price || (bNeedsItem && GetCount(Shop.PriceItem) < Shop.PriceItemCount))
			{
				return false;
			}
			if (bNeedsItem) { RemoveItem(Shop.PriceItem, Shop.PriceItemCount); }
			return SpendGold(Price);
		};
		Looks->MoneyQuery = [this](APawn*) { return IsClient() ? -1 : GetGold(); };
	}
}

void UEwigfelsInventorySubsystem::Deinitialize()
{
	if (UEwigfelsAppearanceSubsystem* Looks = GetGameInstance()->GetSubsystem<UEwigfelsAppearanceSubsystem>())
	{
		Looks->PaymentHandler = nullptr;
		Looks->MoneyQuery = nullptr;
	}
	Super::Deinitialize();
}

void UEwigfelsInventorySubsystem::LoadData()
{
	const FString Data = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"));
	FString Text, Error;
	if (!FFileHelper::LoadFileToString(Text, *(Data / TEXT("Items/Gegenstaende.json"))) || !ParseItems(Text, Items, Error))
	{
		UE_LOG(LogEwigfels, Warning, TEXT("Gegenstaende.json: %s"), *Error);
	}
	Text.Reset();
	if (!FFileHelper::LoadFileToString(Text, *(Data / TEXT("World/Laeden.json"))) || !ParseShops(Text, Shops, Error))
	{
		UE_LOG(LogEwigfels, Warning, TEXT("Laeden.json: %s"), *Error);
	}
}

UEwigfelsWorldStateSubsystem* UEwigfelsInventorySubsystem::GetState() const
{
	return GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsWorldStateSubsystem>() : nullptr;
}

bool UEwigfelsInventorySubsystem::IsClient() const
{
	const UWorld* World = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
	return World && World->GetNetMode() == NM_Client;
}

int32 UEwigfelsInventorySubsystem::GetGold() const
{
	const UEwigfelsWorldStateSubsystem* State = GetState();
	return State ? State->GetValue(EEwigfelsStateDomain::Flag, GoldKey) : 0;
}

void UEwigfelsInventorySubsystem::AddGold(int32 Amount)
{
	if (Amount <= 0 || !GetState() || IsClient())
	{
		return;
	}
	GetState()->AddValue(EEwigfelsStateDomain::Flag, GoldKey, Amount);
	const double Now = FPlatformTime::Seconds();
	RecentGain = Now - RecentGainTime < 3.0 ? RecentGain + Amount : Amount;
	RecentGainTime = Now;
}

bool UEwigfelsInventorySubsystem::SpendGold(int32 Amount)
{
	if (Amount < 0 || !GetState() || IsClient() || GetGold() < Amount)
	{
		return false;
	}
	GetState()->AddValue(EEwigfelsStateDomain::Flag, GoldKey, -Amount);
	return true;
}

int32 UEwigfelsInventorySubsystem::GetCount(FName Item) const
{
	const UEwigfelsWorldStateSubsystem* State = GetState();
	return State ? State->GetValue(EEwigfelsStateDomain::Flag, ItemKey(Item)) : 0;
}

void UEwigfelsInventorySubsystem::AddItem(FName Item, int32 Count)
{
	if (Count > 0 && !Item.IsNone() && GetState() && !IsClient())
	{
		GetState()->AddValue(EEwigfelsStateDomain::Flag, ItemKey(Item), Count);
	}
}

bool UEwigfelsInventorySubsystem::RemoveItem(FName Item, int32 Count)
{
	if (Count <= 0 || GetCount(Item) < Count || IsClient())
	{
		return false;
	}
	GetState()->AddValue(EEwigfelsStateDomain::Flag, ItemKey(Item), -Count);
	return true;
}

TArray<FName> UEwigfelsInventorySubsystem::GetOwned() const
{
	TArray<FName> Out;
	for (const TPair<FName, FEwigfelsItemDef>& Pair : Items)
	{
		if (GetCount(Pair.Key) > 0) { Out.Add(Pair.Key); }
	}
	return Out;
}

bool UEwigfelsInventorySubsystem::Buy(FName Item)
{
	const FEwigfelsItemDef* Def = FindItem(Item);
	if (!Def || Def->Price <= 0 || !SpendGold(Def->Price))
	{
		return false;
	}
	AddItem(Item);
	return true;
}

bool UEwigfelsInventorySubsystem::Sell(FName Item)
{
	const FEwigfelsItemDef* Def = FindItem(Item);
	if (!Def || Def->GetSellPrice() <= 0 || !RemoveItem(Item))
	{
		return false;
	}
	AddGold(Def->GetSellPrice());
	return true;
}

bool UEwigfelsInventorySubsystem::Use(FName Item, APawn* User)
{
	const FEwigfelsItemDef* Def = FindItem(Item);
	UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(User);
	UEwigfelsSpellCasterComponent* Caster = User ? User->FindComponentByClass<UEwigfelsSpellCasterComponent>() : nullptr;
	if (!Def || !Def->IsUsable() || !Combat || Combat->IsDead() || !User->HasAuthority() || GetCount(Item) <= 0)
	{
		return false;
	}
	const bool bHeals = Def->Heal > 0.f && Combat->GetHealth() < Combat->GetMaxHealth() - 0.5f;
	const bool bBreath = Def->Atem > 0.f && Caster && Caster->GetAtem() < Caster->GetMaxAtem() - 0.5f;
	if ((!bHeals && !bBreath) || !RemoveItem(Item))
	{
		return false;
	}
	if (bHeals)  { Combat->Heal(Def->Heal); }
	if (bBreath) { Caster->RestoreAtem(Def->Atem); }
	return true;
}

FText UEwigfelsInventorySubsystem::GetItemName(FName Id) const
{
	const FEwigfelsItemDef* Def = FindItem(Id);
	return Def && !Def->Name.IsEmpty() ? Def->Name : FText::FromString(Id.ToString().Replace(TEXT("_"), TEXT(" ")));
}

int32 UEwigfelsInventorySubsystem::CoinsFor(float MaxHealth, bool bBoss)
{
	return FMath::Max(1, FMath::RoundToInt(MaxHealth / 20.f)) + (bBoss ? 40 : 0);
}

void UEwigfelsInventorySubsystem::HandleQuestRewarded(FName QuestId, const FEwigfelsQuestRewards& Rewards)
{
	if (Rewards.Xp > 0 && GetState() && !IsClient())
	{
		GetState()->AddValue(EEwigfelsStateDomain::Flag, XpKey, Rewards.Xp);
	}
	AddGold(Rewards.Gold);
	for (const FName& Item : Rewards.Items)
	{
		AddItem(Item);
	}
}

// ---------------------------------------------------------------------------
// Konsole

namespace
{
	UEwigfelsInventorySubsystem* BagOf(const UWorld* World)
	{
		return World && World->GetGameInstance() ? World->GetGameInstance()->GetSubsystem<UEwigfelsInventorySubsystem>() : nullptr;
	}

	FAutoConsoleCommandWithWorldAndArgs GBagGold(TEXT("Ewigfels.Tasche.Geld"), TEXT("Kronen dazulegen: Ewigfels.Tasche.Geld 100"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (UEwigfelsInventorySubsystem* Bag = BagOf(World)) { Bag->AddGold(Args.IsEmpty() ? 100 : FCString::Atoi(*Args[0])); }
		}));

	FAutoConsoleCommandWithWorldAndArgs GBagGive(TEXT("Ewigfels.Tasche.Gib"), TEXT("Gegenstand in die Tasche: Ewigfels.Tasche.Gib Apfel 3"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			UEwigfelsInventorySubsystem* Bag = BagOf(World);
			if (Bag && !Args.IsEmpty() && Bag->FindItem(FName(*Args[0]))) { Bag->AddItem(FName(*Args[0]), Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1); }
		}));
}
