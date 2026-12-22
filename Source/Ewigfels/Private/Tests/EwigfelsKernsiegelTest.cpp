// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Kernsiegel der Welt: Bewegung, Tarnung, Suche. Prüft die echten Daten aus Content/Data/Spells.

#include "Misc/AutomationTest.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "Magic/EwigfelsSpellTypes.h"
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

#endif
