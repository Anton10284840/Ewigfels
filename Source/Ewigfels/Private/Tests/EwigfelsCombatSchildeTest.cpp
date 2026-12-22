// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Farbschilde, Turmschild, Jonglieren, Wurfobjekte und Laufmischung der Gegner.

#include "Misc/AutomationTest.h"
#include "AI/EwigfelsCreatureAnim.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemy.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsForcedMotionComponent.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "World/EwigfelsThrowable.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	struct FShieldTestGame
	{
		UGameInstance* GameInstance = nullptr;

		FShieldTestGame()
		{
			GameInstance = NewObject<UGameInstance>(GEngine);
			GameInstance->AddToRoot();
			GameInstance->InitializeStandalone();
		}

		~FShieldTestGame()
		{
			GameInstance->Shutdown();
			GameInstance->RemoveFromRoot();
		}

		UEwigfelsCombatComponent* SpawnFighter(EEwigfelsTeam Team, const FVector& Location)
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
			Combat->SetMaxHealth(100.f, true);
			return Combat;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsWardTest, "Ewigfels.Combat.Farbschilde",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsWardTest::RunTest(const FString& Parameters)
{
	using K = EEwigfelsSpellCategory;
	using D = EEwigfelsDefense;
	FShieldTestGame Game;

	// Echte Daten: jede Art kommt vor, die Startweisen decken alle drei Farben ab
	const UEwigfelsSpellSubsystem* Spells = Game.GameInstance->GetSubsystem<UEwigfelsSpellSubsystem>();
	auto CategoryOf = [Spells](const TCHAR* Id)
	{
		const FEwigfelsSpellDef* Def = Spells ? Spells->FindSpell(Id) : nullptr;
		return Def ? Def->Category : K::None;
	};
	TestTrue(TEXT("Haltelied = Kontrolle"), CategoryOf(TEXT("haltelied")) == K::Control);
	TestTrue(TEXT("Ziehklang = Kraft"), CategoryOf(TEXT("ziehklang")) == K::Force);
	TestTrue(TEXT("Glutweise = Schaden"), CategoryOf(TEXT("glutweise")) == K::Damage);
	TestTrue(TEXT("Konter = alle"), CategoryOf(TEXT("reinklang_konter")) == K::Any);
	TestTrue(TEXT("Funkenstoss bricht nichts"), CategoryOf(TEXT("funkenstoss")) == K::None);

	UEwigfelsCombatComponent* Player = Game.SpawnFighter(EEwigfelsTeam::Player, FVector(300.0, 0.0, 0.0));
	UEwigfelsCombatComponent* Enemy = Game.SpawnFighter(EEwigfelsTeam::Enemy, FVector::ZeroVector); // schaut nach +X, zum Spieler
	AActor* Attacker = Player->GetOwner();

	FEwigfelsSpellDef Spell;
	Spell.Id = TEXT("probe");
	FEwigfelsSpellEffect Damage;
	Damage.Type = EEwigfelsSpellEffectType::Damage;
	Damage.Amount = 10.f;
	Spell.Effects.Add(Damage);
	FEwigfelsSpellHit Hit;
	Hit.Caster = Attacker;
	Hit.Target = Enemy->GetOwner();
	auto Strike = [&](K Category)
	{
		Spell.Category = Category;
		EwigfelsSpellEffects::ApplyEffects(Spell, Spell.Effects, Hit, Attacker);
		return Enemy->GetHealth();
	};

	Enemy->SetWard(K::Force);
	TestEqual(TEXT("Grundangriff prallt ab"), Strike(K::None), 100.f);
	TestEqual(TEXT("falsche Farbe prallt ab"), Strike(K::Damage), 100.f);
	TestTrue(TEXT("Schild steht noch"), Enemy->GetWard() == K::Force);
	TestEqual(TEXT("richtige Farbe bricht und trifft"), Strike(K::Force), 90.f);
	TestTrue(TEXT("Schild weg"), Enemy->GetWard() == K::None);
	TestTrue(TEXT("taumelt"), Enemy->IsStaggered());
	Enemy->SetWard(K::Control);
	TestTrue(TEXT("'alle' bricht jede Farbe"), Enemy->TestDefense(K::Any, Attacker, FVector::ZeroVector) == D::Broken);

	// Turmschild: vorn dicht, hinten offen, Kraft reißt ihn weg
	Enemy->SetGuard(true);
	TestTrue(TEXT("vorn: Schaden prallt ab"), Enemy->TestDefense(K::Damage, Attacker, FVector::ZeroVector) == D::Absorbed);
	Attacker->SetActorLocation(FVector(-300.0, 0.0, 0.0));
	TestTrue(TEXT("hinten: offen"), Enemy->TestDefense(K::Damage, Attacker, FVector::ZeroVector) == D::Open);
	Attacker->SetActorLocation(FVector(300.0, 0.0, 0.0));
	TestTrue(TEXT("vorn: Kraft bricht"), Enemy->TestDefense(K::Force, Attacker, FVector::ZeroVector) == D::Broken);
	TestFalse(TEXT("Turmschild weg"), Enemy->IsGuardUp());

	K Parsed = K::None;
	TestFalse(TEXT("unbekannte Art abgelehnt"), EwigfelsSpells::ParseCategory(TEXT("quatsch"), Parsed));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEwigfelsAirCombatTest, "Ewigfels.Combat.LuftUndWurf",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FEwigfelsAirCombatTest::RunTest(const FString& Parameters)
{
	// Jonglieren: jeder Treffer hebt etwas weniger, irgendwann ist Schluss
	float Last = MAX_flt;
	for (int32 i = 0; i < 9; ++i)
	{
		const float Up = UEwigfelsForcedMotionComponent::JuggleSpeed(i);
		TestTrue(TEXT("hebt an, aber weniger als vorher"), Up > 100.f && Up < Last);
		Last = Up;
	}
	TestEqual(TEXT("nach 9 Treffern fällt er"), UEwigfelsForcedMotionComponent::JuggleSpeed(9), 0.f);

	// Ragdoll nur bei echtem Schleudern, nicht beim Springen oder Laufen
	TestFalse(TEXT("Sprint"), AEwigfelsEnemy::IsFlingVelocity(FVector(600.0, 0.0, 420.0)));
	TestTrue(TEXT("Windstoss"), AEwigfelsEnemy::IsFlingVelocity(FVector(1200.0, 0.0, 300.0)));

	// Wurfbahn trifft den Zielpunkt
	const FVector From(0.0, 0.0, 200.0);
	const FVector To(1500.0, 400.0, 90.0);
	const float Speed = 2300.f;
	const FVector V = AEwigfelsThrowable::ThrowVelocity(From, To, Speed, 980.f);
	const float T = (To - From).Size() / Speed;
	TestTrue(TEXT("Wurf trifft"), (From + V * T - FVector(0.0, 0.0, 0.5 * 980.0 * T * T)).Equals(To, 1.0));
	TestTrue(TEXT("Fass und Kiste geladen"), FEwigfelsThrowableData::Get().Objects.Contains(TEXT("Fass")) && FEwigfelsThrowableData::Get().Objects.Contains(TEXT("Kiste")));
	TestTrue(TEXT("Plätze geladen"), FEwigfelsThrowableData::Get().Arena.Num() >= 4);
	FEwigfelsThrowableData Bad;
	FString Error;
	TestFalse(TEXT("Platz ohne Gegenstand abgelehnt"), FEwigfelsThrowableData::Parse(TEXT("{\"objects\":[],\"arena\":[{\"id\":\"X\",\"loc\":[0,0,0]}]}"), Bad, Error));

	// Laufmischung: Summe immer 1, Richtung stimmt
	using A = UEwigfelsCreatureAnim;
	float W[A::PoseCount];
	for (const FVector2D& Dir : { FVector2D(0.0, 0.0), FVector2D(400.0, 0.0), FVector2D(-50.0, 30.0), FVector2D(200.0, -200.0) })
	{
		A::MoveWeights(Dir, 160.f, W);
		float Sum = 0.f;
		for (float X : W) { Sum += X; }
		TestTrue(TEXT("Gewichte ergeben 1"), FMath::IsNearlyEqual(Sum, 1.f, 0.001f));
	}
	A::MoveWeights(FVector2D(200.0, -200.0), 160.f, W);
	TestTrue(TEXT("schräg vorn links"), W[A::Fwd] > 0.4f && W[A::Left] > 0.4f && W[A::Right] == 0.f);

	// Gegnerdaten: Schildträger mit Turmschild, Bewegungen gefunden
	FShieldTestGame Game;
	const UEwigfelsCreatureSubsystem* Creatures = Game.GameInstance->GetSubsystem<UEwigfelsCreatureSubsystem>();
	const FEwigfelsCreatureDef* Bearer = Creatures ? Creatures->FindCreature(TEXT("Schildtraeger")) : nullptr;
	if (TestNotNull(TEXT("Schildträger"), Bearer))
	{
		TestTrue(TEXT("hat Turmschild"), Bearer->bGuard);
		TestEqual(TEXT("vier Treffer-Clips"), Bearer->AnimSet.Hit.Num(), 4);
		TestTrue(TEXT("Zauber-Clips"), Bearer->AnimSet.Cast.Num() > 0 && Bearer->AnimSet.CastTwo.Num() > 0);
	}
	return true;
}

#endif
