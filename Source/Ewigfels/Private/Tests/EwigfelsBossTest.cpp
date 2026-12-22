// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Boss-Phasen, Aufgeben, Untergrenze fürs Leben.

#include "Misc/AutomationTest.h"
#include "AI/EwigfelsBossComponent.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsBossPhaseTest, "Ewigfels.Combat.BossPhasen",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsBossPhaseTest::RunTest(const FString& Parameters)
{
	// Einlesen: gültige Phasen kommen an, falsche Reihenfolge wird gemeldet und übersprungen
	const FString Json = TEXT("{\"creatures\":[{\"id\":\"B\",\"name\":\"B\",\"behavior\":\"ranged\",\"spells\":[\"a\"],"
		"\"phases\":[{\"at\":0.6,\"name\":\"P1\",\"spells\":[\"a\",\"b\",\"c\"],\"speed_mult\":1.5,\"ward\":\"kraft\",\"summon\":{\"creature\":\"X\",\"count\":2,\"bound\":true}},"
		"{\"at\":0.9,\"name\":\"falsch\"},{\"at\":0.3,\"name\":\"P2\"}],"
		"\"surrender\":{\"at\":0.1,\"stay\":true},\"on_death_spawn\":{\"creature\":\"Y\",\"count\":5}}]}");
	TArray<FEwigfelsCreatureDef> Defs;
	TArray<FString> Errors;
	EwigfelsCreatures::ParseCreatureFile(Json, TEXT("Test"), Defs, Errors);
	TestEqual(TEXT("ein Fehler (Reihenfolge)"), Errors.Num(), 1);
	if (!TestEqual(TEXT("ein Gegner"), Defs.Num(), 1) || !TestEqual(TEXT("zwei Phasen"), Defs[0].Phases.Num(), 2))
	{
		return false;
	}
	const FEwigfelsCreatureDef& Def = Defs[0];
	TestEqual(TEXT("Spezialangriff da"), Def.Phases[0].Spells.Num(), 3);
	TestTrue(TEXT("Farbschild"), Def.Phases[0].Ward == EEwigfelsSpellCategory::Force);
	TestTrue(TEXT("Marionetten"), Def.Phases[0].Summon.bBound && Def.Phases[0].Summon.Count == 2);
	TestTrue(TEXT("bleibt knien"), Def.Surrender.bStay);
	TestEqual(TEXT("Brut"), Def.OnDeathSpawn.Count, 5);

	// Reihenfolge: eine Phase nach der anderen, auch bei einem riesigen Treffer
	using Boss = UEwigfelsBossComponent;
	TestEqual(TEXT("volles Leben: Startwerte"), Boss::NextPhase(Def.Phases, INDEX_NONE, 1.f), static_cast<int32>(INDEX_NONE));
	TestEqual(TEXT("60 %: Phase 1"), Boss::NextPhase(Def.Phases, INDEX_NONE, 0.6f), 0);
	TestEqual(TEXT("nie zwei auf einmal"), Boss::NextPhase(Def.Phases, INDEX_NONE, 0.05f), 0);
	TestEqual(TEXT("nach der letzten kommt nichts"), Boss::NextPhase(Def.Phases, 1, 0.f), 1);
	TestEqual(TEXT("Untergrenze am Anfang"), Boss::FloorFraction(Def, INDEX_NONE), 0.6f);
	TestEqual(TEXT("Untergrenze danach"), Boss::FloorFraction(Def, 0), 0.3f);
	TestEqual(TEXT("zuletzt: gibt auf statt zu sterben"), Boss::FloorFraction(Def, 1), 0.1f);

	// Untergrenze im echten Kampf
	UGameInstance* Game = NewObject<UGameInstance>(GEngine);
	Game->AddToRoot();
	Game->InitializeStandalone();
	AActor* Actor = Game->GetWorld()->SpawnActor<AActor>();
	USceneComponent* Root = NewObject<USceneComponent>(Actor);
	Actor->SetRootComponent(Root);
	Root->RegisterComponent();
	UEwigfelsCombatComponent* Combat = NewObject<UEwigfelsCombatComponent>(Actor, TEXT("Combat"));
	Combat->RegisterComponent();
	Combat->SetMaxHealth(100.f, true);
	Combat->SetHealthFloor(0.6f);
	FEwigfelsDamageInfo Hit;
	Hit.Amount = 500.f;
	Combat->ApplyDamage(Hit);
	TestEqual(TEXT("bleibt an der Grenze stehen"), Combat->GetHealth(), 60.f);
	TestFalse(TEXT("lebt"), Combat->IsDead());
	Combat->SetHealthFloor(0.f);
	Combat->ApplyDamage(Hit);
	TestTrue(TEXT("ohne Grenze tot"), Combat->IsDead());
	Game->Shutdown();
	Game->RemoveFromRoot();
	return true;
}

#endif
