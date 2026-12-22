// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Kampf-Basis: unblockbare Angriffe (rotes Warnsymbol) gehen am Schild vorbei, Daten der Gegnerangriffe.

#include "Misc/AutomationTest.h"
#include "Combat/EwigfelsCombatComponent.h"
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

#endif
