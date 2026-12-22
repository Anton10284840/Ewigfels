// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Kernsiegel der Welt: Bewegung, Tarnung, Suche. Prüft die echten Daten aus Content/Data/Spells.

#include "Misc/AutomationTest.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellObject.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "UI/EwigfelsRuneLock.h"
#include "World/EwigfelsSpellTargetComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	struct FKernTestGame
	{
		UGameInstance* GameInstance = nullptr;

		FKernTestGame()
		{
			GameInstance = NewObject<UGameInstance>(GEngine);
			GameInstance->AddToRoot();
			GameInstance->InitializeStandalone();
		}

		~FKernTestGame()
		{
			GameInstance->Shutdown();
			GameInstance->RemoveFromRoot();
		}

		UEwigfelsCombatComponent* Fighter(EEwigfelsTeam Team, const FVector& Location)
		{
			AActor* Actor = GameInstance->GetWorld()->SpawnActor<AActor>();
			USceneComponent* Root = NewObject<USceneComponent>(Actor);
			Actor->SetRootComponent(Root);
			Root->RegisterComponent();
			Actor->SetActorLocation(Location);
			UEwigfelsCombatComponent* Combat = NewObject<UEwigfelsCombatComponent>(Actor, TEXT("Combat"));
			Combat->SetTeam(Team);
			Combat->RegisterComponent();
			Actor->AddInstanceComponent(Combat);
			Combat->SetMaxHealth(1000.f, true);
			return Combat;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsKernBewegungTest, "Ewigfels.Combat.KernsiegelBewegung",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsKernBewegungTest::RunTest(const FString& Parameters)
{
	FKernTestGame Game;
	const UEwigfelsSpellSubsystem* Spells = Game.GameInstance->GetSubsystem<UEwigfelsSpellSubsystem>();
	for (const TCHAR* Id : { TEXT("gleitschleier"), TEXT("laternenlicht"), TEXT("spurschein"), TEXT("schattensiegel"), TEXT("kletterhauch"), TEXT("nachbildschritt") })
	{
		TestNotNull(FString::Printf(TEXT("%s geladen"), Id), Spells->FindSpell(Id));
	}
	const FEwigfelsSpellDef* Step = Spells->FindSpell(TEXT("nachbildschritt"));
	TestTrue(TEXT("Nachbildschritt = Sprung über 8 m"), Step && Step->Effects.Num() == 1
		&& Step->Effects[0].Type == EEwigfelsSpellEffectType::Blink && Step->Effects[0].Amount == 800.f);

	UEwigfelsCombatComponent* Player = Game.Fighter(EEwigfelsTeam::Player, FVector::ZeroVector);
	TestFalse(TEXT("erst sichtbar"), Player->IsHidden());
	Player->ApplyStatus(TEXT("veiled"), 0.f, nullptr);
	TestTrue(TEXT("getarnt"), Player->IsHidden());
	FEwigfelsDamageInfo Hit;
	Hit.Amount = 5.f;
	Player->ApplyDamage(Hit);
	TestFalse(TEXT("ein Treffer enttarnt"), Player->IsHidden());

	TestEqual(TEXT("ohne Licht nichts sichtbar"), Player->GetRevealRadius(), 0.f);
	Player->ApplyStatus(TEXT("lantern"), 0.f, nullptr);
	Player->ApplyStatus(TEXT("tracing"), 0.f, nullptr);
	TestEqual(TEXT("größter Umkreis zählt"), Player->GetRevealRadius(), 3000.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsKernWeltTest, "Ewigfels.Combat.KernsiegelWelt",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsKernWeltTest::RunTest(const FString& Parameters)
{
	FKernTestGame Game;
	const UEwigfelsSpellSubsystem* Spells = Game.GameInstance->GetSubsystem<UEwigfelsSpellSubsystem>();
	auto KindOf = [&](const TCHAR* Id)
	{
		const FEwigfelsSpellDef* Spell = Spells->FindSpell(Id);
		TestTrue(FString::Printf(TEXT("%s stellt etwas hin"), Id), Spell && Spell->Delivery.Type == EEwigfelsSpellDelivery::Object);
		return Spell ? Spell->Delivery.Object : EEwigfelsSpellObject::Lure;
	};
	TestTrue(TEXT("Lichtwand"), KindOf(TEXT("lichtwand")) == EEwigfelsSpellObject::Wall);
	TestTrue(TEXT("Bannkreis"), KindOf(TEXT("bannkreis")) == EEwigfelsSpellObject::Ward);
	TestTrue(TEXT("Nebelsiegel"), KindOf(TEXT("nebelsiegel")) == EEwigfelsSpellObject::Mist);
	TestTrue(TEXT("Spiegelbild"), KindOf(TEXT("spiegelbild")) == EEwigfelsSpellObject::Double);
	TestTrue(TEXT("Belebung"), KindOf(TEXT("belebung")) == EEwigfelsSpellObject::Helper);

	// Nebel nimmt die Sicht, aber nicht aus nächster Nähe, und nur wo er liegt
	UWorld* World = Game.GameInstance->GetWorld();
	UEwigfelsCombatComponent* Player = Game.Fighter(EEwigfelsTeam::Player, FVector::ZeroVector);
	AEwigfelsSpellObject::Place(Player->GetOwner(), *Spells->FindSpell(TEXT("nebelsiegel")), FVector(1500.0, 0.0, 0.0));
	TestTrue(TEXT("quer durch den Nebel"), AEwigfelsSpellObject::IsInMist(World, FVector(0.0, 0.0, 90.0), FVector(3000.0, 0.0, 90.0)));
	TestFalse(TEXT("daran vorbei"), AEwigfelsSpellObject::IsInMist(World, FVector(0.0, 2000.0, 90.0), FVector(3000.0, 2000.0, 90.0)));
	TestFalse(TEXT("Nase an Nase"), AEwigfelsSpellObject::IsInMist(World, FVector(1500.0, 0.0, 90.0), FVector(1600.0, 0.0, 90.0)));

	// Fesselkanon: halber Schaden springt über, aber nicht zurück
	UEwigfelsCombatComponent* A = Game.Fighter(EEwigfelsTeam::Enemy, FVector(300.0, 0.0, 0.0));
	UEwigfelsCombatComponent* B = Game.Fighter(EEwigfelsTeam::Enemy, FVector(300.0, 400.0, 0.0));
	A->LinkWith(B, 0.5f, 10.f);
	FEwigfelsDamageInfo Hit;
	Hit.Amount = 100.f;
	A->ApplyDamage(Hit);
	TestEqual(TEXT("Getroffener"), A->GetHealth(), 900.f);
	TestEqual(TEXT("Gefesselter spürt die Hälfte"), B->GetHealth(), 950.f);

	Player->ApplyStatus(TEXT("guarded"), 0.f, nullptr);
	Player->ApplyDamage(Hit);
	TestEqual(TEXT("Schutzkreis lässt ein Fünftel durch"), Player->GetHealth(), 980.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsKernWandelTest, "Ewigfels.Combat.KernsiegelWandel",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsKernWandelTest::RunTest(const FString& Parameters)
{
	FKernTestGame Game;
	const UEwigfelsSpellSubsystem* Spells = Game.GameInstance->GetSubsystem<UEwigfelsSpellSubsystem>();
	for (const TCHAR* Id : { TEXT("leichtschein"), TEXT("wiederschein"), TEXT("klinkenzauber"), TEXT("schrumpfschein"), TEXT("formwandel"), TEXT("seelenecho"), TEXT("rueckschein") })
	{
		const FEwigfelsSpellDef* Spell = Spells->FindSpell(Id);
		TestTrue(FString::Printf(TEXT("%s ist ein touch-Siegel"), Id), Spell && Spell->Delivery.Type == EEwigfelsSpellDelivery::Touch && Spell->Effects.Num() == 1);
	}
	const FEwigfelsMemoryDef* Memory = FEwigfelsMemoryDef::Find(TEXT("Arena_Erste_Stunde"));
	TestTrue(TEXT("Erinnerung geladen"), Memory && Memory->Lines.Num() == 3 && Memory->Figures.Num() == 2);

	// Rune: zusammenhängend, kein Punkt doppelt, gleicher Seed = gleiche Rune
	for (int32 Seed = 0; Seed < 40; ++Seed)
	{
		FEwigfelsRunePuzzle Rune;
		Rune.Make(Seed, 9);
		TestEqual(TEXT("9 Striche"), Rune.Path.Num(), 10);
		TestEqual(TEXT("kein Punkt doppelt"), TSet<FIntPoint>(Rune.Path).Num(), 10);
		FEwigfelsRunePuzzle Again;
		Again.Make(Seed, 9);
		TestTrue(TEXT("gleiche Rune"), Again.Path == Rune.Path);
		for (int32 i = 1; i < Rune.Path.Num(); ++i)
		{
			TestTrue(TEXT("Strich passt"), Again.Stroke(Rune.Path[i] - Rune.Path[i - 1]));
		}
		TestTrue(TEXT("offen"), Again.IsSolved());
	}
	FEwigfelsRunePuzzle Wrong;
	Wrong.Make(1, 5);
	for (int32 i = 0; i < FEwigfelsRunePuzzle::MaxMistakes; ++i)
	{
		TestFalse(TEXT("falscher Strich"), Wrong.Stroke(FIntPoint(5, 5)));
	}
	TestTrue(TEXT("nach drei Fehlern zu"), Wrong.IsFailed());
	return true;
}

#endif
