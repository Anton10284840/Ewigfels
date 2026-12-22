// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Kampf-Basis: unblockbare Angriffe (rotes Warnsymbol) gehen am Schild vorbei, Daten der Gegnerangriffe,
// Zauber-Sets (4 × 6) in fester Form, Kombo-Zähler + Finisher-Leiste.

#include "Misc/AutomationTest.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsComboComponent.h"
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

	// Alte Belegung mit 7 Weisen (Schild mitten drin) → Basis, Schild, 6 Weisen in Set 1, 1 in Set 2, Rest leer
	const TArray<FName> Old = { Basic, TEXT("a"), Shield, TEXT("b"), TEXT("c"), TEXT("d"), TEXT("e"), TEXT("f"), TEXT("g") };
	const TArray<FName> N = UCaster::NormalizeSetLoadout(Old, Basic, Shield);
	TestEqual(TEXT("feste Länge"), N.Num(), Full);
	TestEqual(TEXT("Basis vorn"), N[0], Basic);
	TestEqual(TEXT("Schild an 2. Stelle"), N[1], Shield);
	TestEqual(TEXT("Set 1 Platz 1"), N[2], FName(TEXT("a")));
	TestEqual(TEXT("Set 2 Platz 1 = 7. Weise"), N[8], FName(TEXT("g")));
	TestTrue(TEXT("Set 3 leer"), N[14].IsNone());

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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsComboTest, "Ewigfels.Combat.Combo",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsComboTest::RunTest(const FString& Parameters)
{
	FBasisTestGame Game;
	UEwigfelsCombatComponent* Player = Game.SpawnFighter(EEwigfelsTeam::Player);
	UEwigfelsCombatComponent* Enemy = Game.SpawnFighter(EEwigfelsTeam::Enemy);
	if (!TestNotNull(TEXT("Spieler"), Player) || !TestNotNull(TEXT("Gegner"), Enemy))
	{
		return false;
	}
	Enemy->SetMaxHealth(10000.f, true);
	UEwigfelsComboComponent* Combo = NewObject<UEwigfelsComboComponent>(Player->GetOwner(), TEXT("Combo"));
	Combo->RegisterComponent();
	Player->GetOwner()->AddInstanceComponent(Combo);

	FEwigfelsDamageInfo Hit;
	Hit.Amount = 5.f;
	Hit.Instigator = Player->GetOwner();
	for (int32 I = 0; I < 12; ++I)
	{
		Enemy->ApplyDamage(Hit);
	}
	TestEqual(TEXT("12 Treffer gezählt"), Combo->GetComboCount(), 12);
	// 9 × 5 bei Faktor 1, ab dem 10. Treffer × 1.5
	TestEqual(TEXT("Finisher-Ladung"), Combo->GetFinisherEnergy(), 9 * 5.f + 3 * 7.5f);
	TestEqual(TEXT("Stufe ab 10"), UEwigfelsComboComponent::GetComboMultiplier(12), 1.5f);

	// Stiller Dauerschaden zählt nicht
	FEwigfelsDamageInfo Dot = Hit;
	Dot.bSilent = true;
	Enemy->ApplyDamage(Dot);
	TestEqual(TEXT("Dauerschaden zählt nicht"), Combo->GetComboCount(), 12);

	// Selbst getroffen → Kombo weg, Ladung bleibt
	FEwigfelsDamageInfo Ouch;
	Ouch.Amount = 1.f;
	Ouch.Instigator = Enemy->GetOwner();
	Player->ApplyDamage(Ouch);
	TestEqual(TEXT("Kombo gebrochen"), Combo->GetComboCount(), 0);
	TestEqual(TEXT("zuletzt 12"), Combo->GetLastBrokenCount(), 12);
	TestTrue(TEXT("Ladung bleibt"), Combo->GetFinisherEnergy() > 60.f);

	// Segmente: voll laden, eins verbrauchen
	for (int32 I = 0; I < 200; ++I)
	{
		Enemy->ApplyDamage(Hit);
	}
	TestEqual(TEXT("Leiste gedeckelt"), Combo->GetFinisherEnergy(), UEwigfelsComboComponent::SegmentCount * UEwigfelsComboComponent::SegmentSize);
	TestTrue(TEXT("Segment verbraucht"), Combo->TrySpendSegments(1));
	TestEqual(TEXT("2 Segmente übrig"), Combo->GetFullSegments(), 2);
	TestFalse(TEXT("nicht genug für 3"), Combo->TrySpendSegments(3));
	return true;
}

#endif
