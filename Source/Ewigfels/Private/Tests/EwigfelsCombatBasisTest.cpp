// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Kampf-Basis: unblockbare Angriffe (rotes Warnsymbol) gehen am Schild vorbei, Daten der Gegnerangriffe,
// Zauber-Sets (4 × 4) in fester Form.

#include "Misc/AutomationTest.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	struct FBasisTestGame
	{
		UGameInstance* GameInstance = nullptr;

		FBasisTestGame()
		{
			GameInstance = NewObject<UGameInstance>(GEngine);
			GameInstance->AddToRoot();
			GameInstance->InitializeStandalone();
		}

		~FBasisTestGame()
		{
			GameInstance->Shutdown();
			GameInstance->RemoveFromRoot();
		}

		UWorld* World() const { return GameInstance->GetWorld(); }

		UEwigfelsCombatComponent* SpawnFighter(EEwigfelsTeam Team)
		{
			AActor* Actor = World()->SpawnActor<AActor>();
			UEwigfelsCombatComponent* Combat = NewObject<UEwigfelsCombatComponent>(Actor, TEXT("Combat"));
			Combat->SetTeam(Team);
			Combat->RegisterComponent();
			Actor->AddInstanceComponent(Combat);
			Combat->SetMaxHealth(100.f, true);
			return Combat;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsUnblockableTest, "Ewigfels.Combat.Unblockable",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsUnblockableTest::RunTest(const FString& Parameters)
{
	FBasisTestGame Game;

	// Echte Daten: Ansturm und Fluchkreis sind rot (ausweichen), der normale Hieb ist blockbar
	if (const UEwigfelsSpellSubsystem* Spells = Game.GameInstance->GetSubsystem<UEwigfelsSpellSubsystem>())
	{
		const FEwigfelsSpellDef* Hieb = Spells->FindSpell(TEXT("novize_hieb"));
		const FEwigfelsSpellDef* Ansturm = Spells->FindSpell(TEXT("novize_ansturm"));
		const FEwigfelsSpellDef* Kreis = Spells->FindSpell(TEXT("fluch_kreis"));
		if (TestNotNull(TEXT("novize_hieb"), Hieb) && TestNotNull(TEXT("novize_ansturm"), Ansturm) && TestNotNull(TEXT("fluch_kreis"), Kreis))
		{
			TestFalse(TEXT("Hieb ist blockbar"), Hieb->bUnblockable);
			TestTrue(TEXT("Ansturm ist unblockbar"), Ansturm->bUnblockable);
			TestTrue(TEXT("Fluchkreis ist unblockbar"), Kreis->bUnblockable);
		}
	}

	UEwigfelsCombatComponent* Player = Game.SpawnFighter(EEwigfelsTeam::Player);
	UEwigfelsCombatComponent* Enemy = Game.SpawnFighter(EEwigfelsTeam::Enemy);
	if (!TestNotNull(TEXT("Spieler"), Player) || !TestNotNull(TEXT("Gegner"), Enemy))
	{
		return false;
	}
	// Stellvertreter für den Glockenschild: fängt alles ab (Parade)
	int32 InterceptCalls = 0;
	Player->DamageInterceptor.BindLambda([&InterceptCalls](FEwigfelsDamageInfo& Info)
	{
		++InterceptCalls;
		return EEwigfelsHitResult::Parried;
	});

	FEwigfelsSpellDef Spell;
	Spell.Id = TEXT("probe_angriff");
	FEwigfelsSpellEffect Damage;
	Damage.Type = EEwigfelsSpellEffectType::Damage;
	Damage.Amount = 20.f;
	Spell.Effects.Add(Damage);

	FEwigfelsSpellHit Hit;
	Hit.Caster = Enemy->GetOwner();
	Hit.Target = Player->GetOwner();
	Hit.Location = Player->GetOwner()->GetActorLocation();

	// Blockbar: Schild pariert, kein Schaden
	EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit, Enemy->GetOwner());
	TestEqual(TEXT("Schild gefragt"), InterceptCalls, 1);
	TestEqual(TEXT("pariert = kein Schaden"), Player->GetHealth(), 100.f);

	// Unblockbar: Schild wird gar nicht gefragt, voller Schaden
	Spell.bUnblockable = true;
	EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit, Enemy->GetOwner());
	TestEqual(TEXT("Schild übergangen"), InterceptCalls, 1);
	TestEqual(TEXT("voller Schaden"), Player->GetHealth(), 80.f);

	Player->DamageInterceptor.Unbind();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsSpellSetsTest, "Ewigfels.Magic.SpellSets",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsSpellSetsTest::RunTest(const FString& Parameters)
{
	using UCaster = UEwigfelsSpellCasterComponent;
	const FName Basic(TEXT("funkenstoss")), Shield(TEXT("glockenschild"));
	const int32 Full = 2 + UCaster::SetCount * UCaster::SlotsPerSet;

	// Alte 6er-Belegung (Schild mitten drin) → Basis, Schild, 6 Weisen in Set 1 und 2, Rest leer
	const TArray<FName> Old = { Basic, TEXT("a"), Shield, TEXT("b"), TEXT("c"), TEXT("d"), TEXT("e"), TEXT("f") };
	const TArray<FName> N = UCaster::NormalizeSetLoadout(Old, Basic, Shield);
	TestEqual(TEXT("feste Länge"), N.Num(), Full);
	TestEqual(TEXT("Basis vorn"), N[0], Basic);
	TestEqual(TEXT("Schild an 2. Stelle"), N[1], Shield);
	TestEqual(TEXT("Set 1 Platz 1"), N[2], FName(TEXT("a")));
	TestEqual(TEXT("Set 2 Platz 1 = 5. Weise"), N[6], FName(TEXT("e")));
	TestTrue(TEXT("Set 3 leer"), N[10].IsNone());

	// Leere Plätze in der Mitte bleiben leer (Positionen stimmen), Überlänge wird abgeschnitten
	TArray<FName> Gaps = { Basic, Shield, NAME_None, TEXT("x") };
	for (int32 i = 0; i < 30; ++i)
	{
		Gaps.Add(*FString::Printf(TEXT("w%d"), i));
	}
	const TArray<FName> G = UCaster::NormalizeSetLoadout(Gaps, Basic, Shield);
	TestEqual(TEXT("abgeschnitten"), G.Num(), Full);
	TestTrue(TEXT("Lücke bleibt"), G[2].IsNone());
	TestEqual(TEXT("danach weiter"), G[3], FName(TEXT("x")));

	// Echte Startbelegung: 4 volle Sets
	FBasisTestGame Game;
	if (const UEwigfelsSpellSubsystem* Spells = Game.GameInstance->GetSubsystem<UEwigfelsSpellSubsystem>())
	{
		const TArray<FName> Start = UCaster::NormalizeSetLoadout(Spells->GetDefaultLoadout(), Basic, Shield);
		for (int32 i = 2; i < Start.Num(); ++i)
		{
			TestFalse(*FString::Printf(TEXT("Startplatz %d belegt"), i - 1), Start[i].IsNone());
		}
	}
	return true;
}

#endif
