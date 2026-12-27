// Copyright Ewigfels. Alle Rechte vorbehalten.

// Test-Befehl "Ewigfels.Test.Kampf [quit]": spielt Farbschild, Turmschild, Jonglieren, Wegschleudern, Aufstehen, Wurfobjekt
// und Tod einmal durch. Bilder nach Saved/Screenshots/Kampf, Messwerte im Log unter "[Kampf-Test]". Nur Entwicklungs-Builds.
// "Ewigfels.Test.Gefecht [quit] [boss=Id]": alle Arena-Wellen (oder nur dieser Boss) gegen die echte Gegner-KI, die Figur zaubert von selbst die passende Farbe.
// "Ewigfels.Test.Kreaturen <Id>[:<Status>] … [quit]": Nahaufnahme je Gegner nach Saved/Screenshots/Kreaturen.

#include "AI/EwigfelsBossComponent.h"
#include "Settings/EwigfelsSettings.h"
#include "Blueprint/AIBlueprintHelperLibrary.h"
#include "AI/EwigfelsCreatureBodyComponent.h"
#include "AI/EwigfelsEnemy.h"
#include "AI/EwigfelsEnemyController.h"
#include "Character/EwigfelsAimAssistComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "World/EwigfelsActivity.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsStoryNPC.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "World/EwigfelsTestArena.h"
#include "World/EwigfelsThrowable.h"
#include "Camera/CameraActor.h"
#include "Containers/Ticker.h"
#include "Appearance/EwigfelsAppearanceTypes.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING

namespace
{
	struct FKampfTest
	{
		TWeakObjectPtr<UWorld> World;
		TWeakObjectPtr<AEwigfelsCharacter> Hero;
		TWeakObjectPtr<AEwigfelsEnemy> Foe;
		TWeakObjectPtr<AEwigfelsThrowable> Barrel;

		void At(float Seconds, TFunction<void()> Fn) const
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(Fn)), Seconds, false);
		}

		static void Shot(const TCHAR* Name)
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Kampf") / (FString(Name) + TEXT(".png")), false, false);
		}

		FVector Ahead(float Forward, float Side = 0.f) const
		{
			const FRotator Yaw(0.0, Hero->GetControlRotation().Yaw, 0.0);
			return Hero->GetActorLocation() + Yaw.RotateVector(FVector(Forward, Side, 0.0));
		}

		AEwigfelsEnemy* Put(const TCHAR* Id, float Forward, float Side, EEwigfelsSpellCategory Ward = EEwigfelsSpellCategory::None) const
		{
			const FVector Loc = Ahead(Forward, Side) + FVector(0.0, 0.0, 15.0);
			const FTransform TM((Hero->GetActorLocation() - Loc).GetSafeNormal2D().Rotation(), Loc);
			AEwigfelsEnemy* Enemy = World->SpawnActorDeferred<AEwigfelsEnemy>(AEwigfelsEnemy::StaticClass(), TM, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			Enemy->SetCreatureId(Id);
			Enemy->SetStartWard(Ward);
			UGameplayStatics::FinishSpawningActor(Enemy, TM);
			if (Enemy->GetController())
			{
				Enemy->GetController()->SetActorTickEnabled(false); // steht still
			}
			return Enemy;
		}

		void Clear() const
		{
			for (TActorIterator<AEwigfelsEnemy> It(World.Get()); It; ++It)
			{
				It->Destroy();
			}
		}

		void Cast(const TCHAR* Spell, AActor* Target) const
		{
			Hero->GetCaster()->RestoreAtem(500.f);
			const FVector Point = Target ? Target->GetActorLocation() : Ahead(900.f, 120.f);
			const EEwigfelsCastFailReason Reason = Hero->GetCaster()->CastSpell(Spell, Point, Target);
			if (Reason != EEwigfelsCastFailReason::None)
			{
				UE_LOG(LogTemp, Warning, TEXT("[Kampf-Test] %s ging nicht: %d"), Spell, static_cast<int32>(Reason));
			}
		}

		void Log(const TCHAR* Label) const
		{
			const AEwigfelsEnemy* E = Foe.Get();
			if (!E)
			{
				UE_LOG(LogTemp, Display, TEXT("[Kampf-Test] %s: Gegner weg"), Label);
				return;
			}
			const UEwigfelsCombatComponent* C = E->GetCombat();
			UE_LOG(LogTemp, Display, TEXT("[Kampf-Test] %s: Leben=%.0f Farbschild=%d Turmschild=%d Hoehe=%.0f Tempo=%.0f Ragdoll=%d Abstand=%.0f"), Label, C->GetHealth(),
				static_cast<int32>(C->GetWard()), C->IsGuardUp(), E->GetActorLocation().Z - Hero->GetActorLocation().Z, E->GetVelocity().Size(), E->GetBody()->IsRagdoll(),
				FVector::Dist2D(E->GetActorLocation(), Hero->GetActorLocation()));
		}
	};

	/** Neues Spiel beginnt im Spiegel: Figur übernehmen, damit der Test spielen kann. */
	void CloseCreator(const APlayerController* PC)
	{
		if (UEwigfelsCreatorSubsystem* Creator = PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr; Creator && Creator->IsOpen())
		{
			Creator->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); });
			Creator->Confirm();
		}
	}

	void RunKampf(UWorld* World, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		if (!Hero || World->GetTimeSeconds() < 5.f)
		{
			FTimerHandle Retry;
			World->GetTimerManager().SetTimer(Retry, FTimerDelegate::CreateLambda([Weak = TWeakObjectPtr<UWorld>(World), bQuit]()
			{
				if (Weak.IsValid()) { RunKampf(Weak.Get(), bQuit); }
			}), 1.f, false);
			return;
		}
		CloseCreator(PC);
		for (TActorIterator<AEwigfelsTestArena> It(World); It; ++It)
		{
			World->GetTimerManager().ClearAllTimersForObject(*It); // keine Wellen dazwischen
		}
		TSharedRef<FKampfTest> T = MakeShared<FKampfTest>();
		T->World = World;
		T->Hero = Hero;
		Hero->GetCombat()->SetInvulnerableFor(120.f);
		using K = EEwigfelsSpellCategory;

		// 1) Aufstellung
		T->At(0.5f, [T]()
		{
			T->Clear();
			T->Put(TEXT("Novize"), 420.f, -260.f);
			T->Foe = T->Put(TEXT("Schildtraeger"), 420.f, -90.f);
			T->Put(TEXT("Fluchsaenger"), 420.f, 90.f, K::Force);
			T->Put(TEXT("Uebungspuppe"), 420.f, 260.f);
		});
		T->At(3.f, [T]() { T->Log(TEXT("Aufstellung")); T->Shot(TEXT("01_Aufstellung")); });

		// 2) Farbschild: falsche Farbe prallt ab, richtige bricht
		T->At(3.5f, [T]() { T->Clear(); T->Foe = T->Put(TEXT("Novize"), 480.f, 40.f, K::Damage); });
		T->At(5.0f, [T]() { T->Cast(TEXT("ziehklang"), T->Foe.Get()); });
		T->At(5.65f, [T]() { T->Log(TEXT("Rot, mit Kraft beschossen (soll halten)")); T->Shot(TEXT("02_Farbschild_haelt")); });
		T->At(6.6f, [T]() { T->Cast(TEXT("glutweise"), T->Foe.Get()); });
		T->At(7.35f, [T]() { T->Shot(TEXT("03_Farbschild_bricht")); });
		T->At(7.9f, [T]() { T->Log(TEXT("Rot, mit Schaden beschossen (soll weg sein)")); });

		// 3) Festhalten, dann wegschleudern, liegen, aufstehen
		T->At(8.5f, [T]() { T->Clear(); T->Foe = T->Put(TEXT("Novize"), 420.f, 40.f); });
		T->At(9.5f, [T]() { T->Cast(TEXT("haltelied"), T->Foe.Get()); });
		T->At(11.2f, [T]() { T->Log(TEXT("Haltelied")); T->Shot(TEXT("04_gehalten")); });
		T->At(11.4f, [T]() { T->Foe->GetCombat()->RemoveStatus(TEXT("lifted")); });
		T->At(11.55f, [T]() { T->Foe->GetCombat()->ApplyImpulse((T->Foe->GetActorLocation() - T->Hero->GetActorLocation()).GetSafeNormal2D() * 1300.f + FVector(0.0, 0.0, 420.0)); });
		T->At(11.8f, [T]() { T->Log(TEXT("geschleudert +0,25 s (Ragdoll soll an sein)")); T->Shot(TEXT("05_Ragdoll_Flug")); });
		T->At(12.9f, [T]() { T->Log(TEXT("gelandet")); T->Shot(TEXT("06_Ragdoll_liegt")); });
		T->At(13.6f, [T]() { T->Shot(TEXT("07_steht_auf")); });
		T->At(14.8f, [T]() { T->Log(TEXT("wieder auf den Beinen (Ragdoll soll aus sein)")); T->Shot(TEXT("08_steht")); });

		// 4) Jonglieren
		T->At(15.0f, [T]() { T->Clear(); T->Foe = T->Put(TEXT("Schildtraeger"), 380.f, 40.f); T->Foe->GetCombat()->SetMaxHealth(900.f, true); });
		T->At(16.0f, [T]() { T->Cast(TEXT("funkenstoss"), T->Foe.Get()); });
		T->At(16.5f, [T]() { T->Log(TEXT("Turmschild, Grundangriff (soll halten)")); T->Shot(TEXT("09_Turmschild_haelt")); });
		T->At(17.0f, [T]() { T->Cast(TEXT("ziehklang"), T->Foe.Get()); });
		T->At(17.75f, [T]() { T->Log(TEXT("Turmschild, Kraft (soll weg sein)")); T->Shot(TEXT("10_Turmschild_weg")); });
		T->At(18.6f, [T]() { T->Foe->GetCombat()->ApplyImpulse(FVector(0.0, 0.0, 590.0)); });
		for (int32 i = 0; i < 6; ++i)
		{
			T->At(18.75f + i * 0.5f, [T]() { T->Cast(TEXT("funkenstoss"), T->Foe.Get()); });
			T->At(19.0f + i * 0.5f, [T]() { T->Log(TEXT("Jonglieren (Hoehe soll ueber 60 bleiben)")); });
		}
		T->At(20.1f, [T]() { T->Shot(TEXT("11_jonglieren")); });

		// 5) Fass heranziehen und werfen
		T->At(24.0f, [T]()
		{
			T->Clear();
			T->Foe = T->Put(TEXT("Novize"), 900.f, 0.f);
			const FVector P = T->Ahead(420.f, 180.f);
			T->Barrel = AEwigfelsThrowable::Spawn(T->World.Get(), TEXT("Fass"), FTransform(FVector(P.X, P.Y, T->Hero->GetActorLocation().Z - 88.f)));
		});
		T->At(25.0f, [T]()
		{
			// Blick auf das Fass
			T->Hero->GetCaster()->RestoreAtem(500.f);
			T->Hero->GetCaster()->CastSpell(TEXT("ziehklang"), T->Barrel->GetActorLocation(), nullptr);
		});
		T->At(26.6f, [T]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Kampf-Test] Fass gegriffen=%d"), T->Barrel.IsValid() && T->Barrel->GetHolder() != nullptr);
			T->Shot(TEXT("12_Fass_schwebt"));
		});
		T->At(26.8f, [T]() { T->Log(TEXT("vor dem Wurf")); T->Cast(TEXT("funkenstoss"), T->Foe.Get()); });
		for (int32 i = 0; i < 5; ++i)
		{
			T->At(27.0f + i * 0.12f, [i]() { FKampfTest::Shot(*FString::Printf(TEXT("13_Wurf_%d"), i)); });
		}
		T->At(27.8f, [T]() { T->Log(TEXT("nach dem Wurf")); });

		for (float Time : { 26.95f, 27.1f, 27.3f, 27.5f, 27.7f })
		{
			T->At(Time, [T]()
			{
				if (const AEwigfelsThrowable* B = T->Barrel.Get())
				{
					UE_LOG(LogTemp, Display, TEXT("[Kampf-Test] Fass: Abstand=%.0f Hoehe=%.0f Tempo=%.0f zerbrochen=%d"), T->Foe.IsValid() ? FVector::Dist2D(B->GetActorLocation(), T->Foe->GetActorLocation()) : -1.f,
						B->GetActorLocation().Z - T->Hero->GetActorLocation().Z, B->GetVelocity().Size(), B->IsBroken());
				}
			});
		}
		T->At(28.6f, [T]() { T->Log(TEXT("nach dem Wurf, spaeter")); T->Shot(TEXT("13_Wurf_9")); });

		// 6) Tod
		T->At(29.0f, [T]() { T->Clear(); T->Foe = T->Put(TEXT("Fluchsaenger"), 260.f, 60.f); T->Put(TEXT("Novize"), 260.f, -150.f); T->Put(TEXT("Schildtraeger"), 260.f, 230.f); });
		T->At(30.0f, [T]()
		{
			FEwigfelsDamageInfo Info;
			Info.Amount = 500.f;
			Info.Instigator = T->Hero.Get();
			for (TActorIterator<AEwigfelsEnemy> It(T->World.Get()); It; ++It) { It->GetCombat()->ApplyDamage(Info); }
		});
		T->At(30.4f, [T]() { T->Shot(TEXT("14_Tod_1")); });
		T->At(31.0f, [T]() { T->Shot(TEXT("14_Tod_1b")); });
		T->At(32.5f, [T]() { T->Log(TEXT("tot")); T->Shot(TEXT("15_Tod_2")); });
		T->At(33.5f, [bQuit]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Kampf-Test] fertig"));
			if (bQuit) { FPlatformMisc::RequestExit(false); }
		});
	}

	struct FGefecht
	{
		TWeakObjectPtr<AEwigfelsCharacter> Hero;
		TWeakObjectPtr<AEwigfelsTestArena> Arena;
		FTimerHandle Timer;
		int32 Beat = 0;
		int32 MaxBeat = 500; // kürzer mit -GefechtSchlaege=
		int32 Wave = 0;
		int32 Hurt = 0;
		int32 Still = 0;
		FVector LastSpot = FVector::ZeroVector;
		float LastHealth = 0.f;
		float Lost = 0.f;
		bool bQuit = false;
		int32 Phase = INDEX_NONE;
		bool bGaveUp = false;
	};

	/** Alle 0,45 s ein Schlag: nächsten Gegner anschauen und passend zaubern; ist die Welle weg, kommt die nächste. */
	void StepGefecht(const TSharedRef<FGefecht>& G)
	{
		AEwigfelsCharacter* Hero = G->Hero.Get();
		AEwigfelsTestArena* Arena = G->Arena.Get();
		if (!Hero || !Arena)
		{
			return;
		}
		++G->Beat;
		UEwigfelsCombatComponent* Self = Hero->GetCombat();
		if (Self->GetHealth() < G->LastHealth)
		{
			++G->Hurt;
			G->Lost += G->LastHealth - Self->GetHealth();
		}
		Self->SetMaxHealth(Self->GetMaxHealth(), true);
		G->LastHealth = Self->GetHealth();

		AEwigfelsEnemy* Near = nullptr;
		int32 Alive = 0;
		for (TActorIterator<AEwigfelsEnemy> It(Hero->GetWorld()); It; ++It)
		{
			const FEwigfelsCreatureDef* Def = It->GetCreatureDef();
			if (It->IsDefeated() || !Def || Def->Spells.Num() == 0 || !UEwigfelsCombatComponent::AreHostile(Hero, *It))
			{
				continue;
			}
			++Alive;
			if (!Near || Hero->GetSquaredDistanceTo(*It) < Hero->GetSquaredDistanceTo(Near))
			{
				Near = *It;
			}
		}
		const bool bDone = !Near && G->Wave >= Arena->Waves.Num();
		if (bDone || G->Beat > G->MaxBeat || G->Still > 45)
		{
			UE_LOG(LogTemp, Display, TEXT("[Gefecht] fertig: %d Wellen, %d Schlaege, %d Treffer eingesteckt (%.0f Leben), geschafft=%d"), G->Wave, G->Beat, G->Hurt, G->Lost, bDone);
			Hero->GetWorldTimerManager().ClearTimer(G->Timer);
			if (G->bQuit) { FPlatformMisc::RequestExit(false); }
			return;
		}
		if (!Near)
		{
			++G->Wave;
			UE_LOG(LogTemp, Display, TEXT("[Gefecht] Welle %d nach %d Schlaegen"), G->Wave, G->Beat);
			Arena->SpawnNextWave();
			return;
		}
		const FVector To = Near->GetActorLocation() - Hero->GetActorLocation();
		if (AController* C = Hero->GetController())
		{
			C->SetControlRotation(FRotator(-8.0, To.Rotation().Yaw - 9.0, 0.0));
		}
		const UEwigfelsCombatComponent* Foe = Near->GetCombat();
		const EEwigfelsSpellCategory Need = Foe->GetWard() != EEwigfelsSpellCategory::None ? Foe->GetWard() : (Foe->IsGuardUp() ? EEwigfelsSpellCategory::Force : EEwigfelsSpellCategory::None);
		const TCHAR* Spell = Need == EEwigfelsSpellCategory::Control ? TEXT("haltelied") : Need == EEwigfelsSpellCategory::Force ? TEXT("ziehklang")
			: Need == EEwigfelsSpellCategory::Damage ? (To.Size() < 800.f ? TEXT("glutweise") : TEXT("donnerkeil")) : G->Beat % 7 == 0 ? TEXT("hammerton") : TEXT("funkenstoss");
		// Fernkämpfer halten Abstand: hinterhergehen, sonst endet der Kampf nie
		if (AController* C = Hero->GetController())
		{
			if (To.Size() > 1300.f) { UAIBlueprintHelperLibrary::SimpleMoveToActor(C, Near); }
			else { C->StopMovement(); }
		}
		if (To.Size() < 2200.f)
		{
			Hero->GetCaster()->RestoreAtem(500.f);
			if (Hero->GetCaster()->CastSpell(Spell, Near->GetActorLocation(), Near) != EEwigfelsCastFailReason::None && Need == EEwigfelsSpellCategory::None)
			{
				Hero->GetCaster()->CastSpell(TEXT("funkenstoss"), Near->GetActorLocation(), Near);
			}
		}
		// Wer lange an derselben Stelle steht und zu weit weg ist, hängt fest: sagen, woran
		G->Still = FVector::Dist2D(G->LastSpot, Near->GetActorLocation()) < 25.f && To.Size() > 1600.f ? G->Still + 1 : 0;
		G->LastSpot = Near->GetActorLocation();
		if (G->Still == 12)
		{
			TArray<FOverlapResult> Around;
			Hero->GetWorld()->OverlapMultiByObjectType(Around, Near->GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams::AllObjects, FCollisionShape::MakeCapsule(75.f, 110.f));
			for (const FOverlapResult& O : Around)
			{
				const UStaticMeshComponent* C = Cast<UStaticMeshComponent>(O.GetComponent());
				if (O.GetActor() == Near) { continue; }
				UE_LOG(LogTemp, Display, TEXT("[Gefecht] haengt an %s (%s) bei %s, Eingabe %s"), *GetNameSafe(O.GetActor()), C ? *GetNameSafe(C->GetStaticMesh()) : *GetNameSafe(O.GetComponent()),
					*Near->GetActorLocation().ToCompactString(), *Near->GetLastMovementInputVector().ToCompactString());
			}
		}
		for (TActorIterator<AEwigfelsEnemy> It(Hero->GetWorld()); It; ++It)
		{
			const UEwigfelsBossComponent* B = It->FindComponentByClass<UEwigfelsBossComponent>();
			if (B && (B->GetPhaseIndex() != G->Phase || B->HasSurrendered() != G->bGaveUp) && It->GetCreatureDef() && It->GetCreatureDef()->Phases.Num() > 0)
			{
				G->Phase = B->GetPhaseIndex();
				G->bGaveUp = B->HasSurrendered();
				UE_LOG(LogTemp, Display, TEXT("[Gefecht] Boss Phase=%d aufgegeben=%d Leben=%.0f, Gegner=%d"), G->Phase, G->bGaveUp, It->GetCombat()->GetHealth(), Alive);
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/Kampf/boss_%d.png"), G->Phase), false, false);
			}
		}
		if (G->Beat % 6 == 0)
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/Kampf/g_%03d.png"), G->Beat), false, false);
			UE_LOG(LogTemp, Display, TEXT("[Gefecht] Welle %d: %d Gegner, naechster %s Leben=%.0f Abstand=%.0f Held=(%.0f %.0f) Gegner=(%.0f %.0f %.0f) Modus=%d Flug=%d Zustand=%d"), G->Wave, Alive, *GetNameSafe(Near), Foe->GetHealth(), To.Size(), Hero->GetActorLocation().X, Hero->GetActorLocation().Y, Near->GetActorLocation().X, Near->GetActorLocation().Y, Near->GetActorLocation().Z,
				static_cast<int32>(Near->GetCharacterMovement()->MovementMode), Near->IsFlung(), Cast<AEwigfelsEnemyController>(Near->GetController()) ? static_cast<int32>(Cast<AEwigfelsEnemyController>(Near->GetController())->GetState()) : -1);
		}
	}

	void RunGefecht(UWorld* World, bool bQuit, FName Boss)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		TActorIterator<AEwigfelsTestArena> Arena(World);
		if (!Hero || !Arena || World->GetTimeSeconds() < 5.f)
		{
			FTimerHandle Retry;
			World->GetTimerManager().SetTimer(Retry, FTimerDelegate::CreateLambda([Weak = TWeakObjectPtr<UWorld>(World), bQuit, Boss]()
			{
				if (Weak.IsValid()) { RunGefecht(Weak.Get(), bQuit, Boss); }
			}), 1.f, false);
			return;
		}
		CloseCreator(PC);
		World->GetTimerManager().ClearAllTimersForObject(*Arena);
		if (!Boss.IsNone())
		{
			FEwigfelsArenaWave Wave;
			Wave.Creatures.Add(Boss);
			Arena->ClearEnemies();
			Arena->Waves = { Wave };
		}
		TSharedRef<FGefecht> G = MakeShared<FGefecht>();
		G->Hero = Hero;
		G->Arena = *Arena;
		G->bQuit = bQuit;
		FParse::Value(FCommandLine::Get(), TEXT("GefechtSchlaege="), G->MaxBeat);
		World->GetTimerManager().SetTimer(G->Timer, FTimerDelegate::CreateLambda([G]() { StepGefecht(G); }), 0.45f, true);
	}

	FAutoConsoleCommandWithWorldAndArgs GGefechtTest(TEXT("Ewigfels.Test.Gefecht"), TEXT("Alle Arena-Wellen oder einen Boss von selbst durchkaempfen [quit] [boss=Id] [stufe=0-3]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			FName Boss;
			for (const FString& Arg : Args)
			{
				FParse::Value(*Arg, TEXT("stufe="), UEwigfelsSettings::Get()->Difficulty); // nur für diesen Lauf, wird nicht gespeichert
			}
			for (const FString& A : Args)
			{
				if (A.StartsWith(TEXT("boss="))) { Boss = *A.RightChop(5); }
			}
			RunGefecht(World, Args.Contains(TEXT("quit")), Boss);
		}));

	/** Stellt einen Gegner nach dem anderen vor eine eigene Kamera. */
	void RunKreaturen(UWorld* World, TArray<FString> Ids, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		FTimerHandle Handle;
		if (!Hero || World->GetTimeSeconds() < 8.f)
		{
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(World, [World, Ids, bQuit]() { RunKreaturen(World, Ids, bQuit); }), 1.f, false);
			return;
		}
		if (Ids.Num() == 0)
		{
			if (bQuit) { FPlatformMisc::RequestExit(false); }
			return;
		}
		FKampfTest T;
		T.World = World;
		T.Hero = Hero;
		FString Id = Ids[0], Status;
		Ids[0].Split(TEXT(":"), &Id, &Status);
		AEwigfelsEnemy* Foe = T.Put(*Id, 700.f, 0.f);
		const float Size = 1.8f * 100.f * (Foe->GetCreatureDef() ? Foe->GetCreatureDef()->Look.Height : 1.f);
		const FVector Mid = T.Ahead(700.f) + FVector(0.0, 0.0, Size * 0.5f - 90.f);
		const FVector Eye = Mid + (Hero->GetActorLocation() - T.Ahead(700.f)).GetSafeNormal2D().RotateAngleAxis(28.0, FVector::UpVector) * (Size * 1.7f + 60.f) + FVector(0.0, 0.0, Size * 0.2f);
		ACameraActor* Cam = World->SpawnActor<ACameraActor>(Eye, (Mid - Eye).Rotation());
		Cam->GetCameraComponent()->SetFieldOfView(60.f);
		Hero->SetActorHiddenInGame(true);
		PC->SetViewTarget(Cam);
		if (!Status.IsEmpty())
		{
			Foe->GetCombat()->ApplyStatus(*Status, 8.f, Hero);
		}
		T.At(2.2f, [Id, Status]()
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Kreaturen") / (Id + Status + TEXT(".png")), false, false);
		});
		Ids.RemoveAt(0);
		T.At(2.7f, [World, Ids, bQuit, WeakFoe = TWeakObjectPtr<AActor>(Foe), WeakCam = TWeakObjectPtr<AActor>(Cam)]()
		{
			if (WeakFoe.IsValid()) { WeakFoe->Destroy(); }
			RunKreaturen(World, Ids, bQuit);
			if (WeakCam.IsValid()) { WeakCam->Destroy(); }
		});
	}

	FAutoConsoleCommandWithWorldAndArgs GKreaturenTest(TEXT("Ewigfels.Test.Kreaturen"), TEXT("Nahaufnahme je Gegner <Id>[:<Status>] … [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<FString> Ids = Args;
			const bool bQuit = Ids.Remove(TEXT("quit")) > 0;
			RunKreaturen(World, Ids, bQuit);
		}));

	/** Je acht Tätigkeiten nebeneinander, drei Bilder nach Saved/Screenshots/Leute. */
	void RunLeute(UWorld* World, TArray<FString> Ids, bool bQuit, int32 Row)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		if (!Hero || World->GetTimeSeconds() < 8.f)
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(World, [=]() { RunLeute(World, Ids, bQuit, Row); }), 1.f, false);
			return;
		}
		if (Ids.IsEmpty())
		{
			if (bQuit) { FPlatformMisc::RequestExit(false); }
			return;
		}
		FKampfTest T;
		T.World = World;
		T.Hero = Hero;
		Hero->SetActorHiddenInGame(true);
		static const TPair<const TCHAR*, int32> Cast[] = { { TEXT("M101"), 0 }, { TEXT("M101"), 1 }, { TEXT("M102"), 4 }, { TEXT("M102"), 7 }, { TEXT("M101"), 4 }, { TEXT("M101"), 5 }, { TEXT("M102"), 6 }, { TEXT("M101"), 9 } };
		TArray<TWeakObjectPtr<AActor>> People;
		const FVector Eye = T.Ahead(-150.f) + FVector(0.0, 0.0, 70.0);
		for (int32 i = 0; i < 8 && Ids.Num() > 0; ++i)
		{
			const FVector Loc = T.Ahead(480.f, (i - 3.5f) * 135.f) + FVector(0.0, 0.0, 5.0);
			const FTransform TM(FRotator(0.0, (Hero->GetActorLocation() - T.Ahead(480.f)).Rotation().Yaw + 25.0, 0.0), Loc);
			AEwigfelsStoryNPC* Npc = World->SpawnActorDeferred<AEwigfelsStoryNPC>(AEwigfelsStoryNPC::StaticClass(), TM, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			Npc->Setup(Cast[i].Key, Cast[i].Value);
			UGameplayStatics::FinishSpawningActor(Npc, TM);
			Npc->SetActorTickEnabled(false);
			Npc->SetActivity(*Ids[0]);
			UE_LOG(LogTemp, Display, TEXT("[Leute] Reihe %d Platz %d: %s"), Row, i, *Ids[0]);
			Ids.RemoveAt(0);
			People.Add(Npc);
		}
		ACameraActor* Cam = World->SpawnActor<ACameraActor>(Eye, (T.Ahead(480.f) - Eye).Rotation());
		Cam->GetCameraComponent()->SetFieldOfView(80.f);
		PC->SetViewTarget(Cam);
		for (int32 Shot = 0; Shot < 3; ++Shot)
		{
			T.At(2.5f + 0.9f * Shot, [Row, Shot]()
			{
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/Leute/%d_%d.png"), Row, Shot), false, false);
			});
		}
		T.At(5.2f, [=]()
		{
			for (const TWeakObjectPtr<AActor>& P : People) { if (P.IsValid()) { P->Destroy(); } }
			RunLeute(World, Ids, bQuit, Row + 1);
		});
	}

	/** Geht jeden Weg der Tagesabläufe mit der Kapsel ab und stellt jede Person an jeden Arbeitsplatz: "[Ablauf]" im Log, Bilder nach Saved/Screenshots/Ablauf. */
	void RunAblauf(UWorld* World, TArray<FString> Ids, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		if (!World)
		{
			return;
		}
		if (!PC || !PC->GetPawn() || World->GetTimeSeconds() < 8.f)
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(World, [=]() { RunAblauf(World, Ids, bQuit); }), 1.f, false);
			return;
		}
		FKampfTest T;
		T.World = World;
		PC->GetPawn()->SetActorHiddenInGame(true);
		ACameraActor* Cam = World->SpawnActor<ACameraActor>();
		Cam->GetCameraComponent()->SetFieldOfView(70.f);
		PC->SetViewTarget(Cam);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsAblauf), false);
		for (TActorIterator<APawn> It(World); It; ++It) { Params.AddIgnoredActor(*It); }
		auto Floor = [World, Params](FVector P)
		{
			FHitResult Hit;
			return World->LineTraceSingleByChannel(Hit, P + FVector(0.0, 0.0, 150.0), P - FVector(0.0, 0.0, 300.0), ECC_Pawn, Params) ? Hit.ImpactPoint : P;
		};
		float Time = 1.f;
		for (TActorIterator<AEwigfelsStoryNPC> It(World); It; ++It)
		{
			AEwigfelsStoryNPC* Npc = *It;
			const FEwigfelsMissionNpc* Def = Npc->GetDef();
			if (!Def || Def->Routine.IsEmpty() || (Ids.Num() > 0 && !Ids.Contains(Npc->GetNpcId().ToString())))
			{
				continue;
			}
			Npc->SetActorTickEnabled(false);
			Npc->GetCharacterMovement()->DisableMovement();
			const float Half = Npc->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(), Radius = Npc->GetCapsuleComponent()->GetScaledCapsuleRadius();
			FVector At = Def->Routine.Last().Path.IsEmpty() ? Npc->GetActorLocation() - FVector(0.0, 0.0, Half) : Def->Routine.Last().Path.Last();
			for (int32 i = 0; i < Def->Routine.Num(); ++i)
			{
				const FEwigfelsNpcTask Task = Def->Routine[i];
				for (const FVector& Point : Task.Path)
				{
					TArray<FVector> Route = AEwigfelsStoryNPC::RouteTo(World, At, Point);
					if (Route.IsEmpty() || (&Point == &Task.Path.Last() && FVector::Dist2D(Route.Last(), Point) > AEwigfelsStoryNPC::SettleDistance))
					{
						UE_LOG(LogTemp, Display, TEXT("[Ablauf] KEIN WEG %s Aufgabe %d (%s) nach %.0f/%.0f, Ende %s"), *Npc->GetNpcId().ToString(), i, *Task.Activity.ToString(), Point.X, Point.Y,
							Route.IsEmpty() ? TEXT("-") : *Route.Last().ToCompactString());
					}
					FVector Last = Route.IsEmpty() ? Floor(At) : Floor(Route[0]);
					for (const FVector& Corner : Route)
					{
						const FVector Begin = Last;
						const int32 Steps = FMath::Max(1, FMath::CeilToInt32(FVector::Dist2D(Begin, Corner) / 25.0));
						for (int32 s = 1; s <= Steps; ++s)
						{
							const FVector P = Floor(FVector(FMath::Lerp(Begin.X, Corner.X, double(s) / Steps), FMath::Lerp(Begin.Y, Corner.Y, double(s) / Steps), Last.Z));
							FHitResult Hit;
							const FVector Up(0.0, 0.0, Half + 25.0); // Bordsteine steigt die Bewegung hinauf
							if (World->SweepSingleByChannel(Hit, Last + Up, P + Up, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius - 5.f, Half - 20.f), Params) || FMath::Abs(P.Z - Last.Z) > 45.0)
							{
								const UStaticMeshComponent* Block = Cast<UStaticMeshComponent>(Hit.GetComponent());
								UE_LOG(LogTemp, Display, TEXT("[Ablauf] SPERRT %s Aufgabe %d (%s) bei %.0f/%.0f/%.0f: %s Stufe %.0f"), *Npc->GetNpcId().ToString(), i, *Task.Activity.ToString(), P.X, P.Y, P.Z,
									*GetNameSafe(Block ? Cast<UObject>(Block->GetStaticMesh()) : Cast<UObject>(Hit.GetComponent())), P.Z - Last.Z);
								break;
							}
							Last = P;
						}
						Last = Floor(Corner);
					}
					At = Point;
				}
				if (Task.Activity == FEwigfelsActivity::Home)
				{
					continue;
				}
				const FVector Place = Floor(At);
				const float Yaw = Task.bTurn ? Task.Yaw : 0.f;
				T.At(Time, [Npc, Place, Yaw, Task, Half, Cam, World, Params]()
				{
					Npc->SetActorHiddenInGame(false);
					Npc->SetActorLocationAndRotation(Place + FVector(0.0, 0.0, Half + 2.0), FRotator(0.f, Yaw, 0.f));
					Npc->SetActivity(NAME_None);
					Npc->SetActivity(Task.Activity);
					// Freie Sicht suchen: schräg vorn, sonst weiter herum
					const FVector Look = Place + FVector(0.0, 0.0, 95.0);
					for (const float Side : { 40.f, -40.f, 85.f, -85.f, 130.f, -130.f, 180.f })
					{
						const FVector Eye = Look + FRotator(12.f, Yaw + Side, 0.f).Vector() * 330.0;
						FHitResult Hit;
						Cam->SetActorLocationAndRotation(Eye, (Look - Eye).Rotation());
						if (!World->LineTraceSingleByChannel(Hit, Look + FRotator(0.f, Yaw + Side, 0.f).Vector() * 45.0, Eye, ECC_Visibility, Params)) { break; }
					}
				});
				T.At(Time + 1.3f, [Npc, i, Task]()
				{
					FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/Ablauf/%s_%02d_%s.png"), *Npc->GetNpcId().ToString(), i, *Task.Activity.ToString()), false, false);
				});
				T.At(Time + 1.45f, [Npc]() { Npc->SetActorHiddenInGame(true); });
				Time += 1.5f;
			}
			Npc->SetActorHiddenInGame(true);
		}
		UE_LOG(LogTemp, Display, TEXT("[Ablauf] %.0f Arbeitsplätze"), (Time - 1.f) / 1.5f);
		if (bQuit) { T.At(Time + 1.f, []() { FPlatformMisc::RequestExit(false); }); }
	}

	FAutoConsoleCommandWithWorldAndArgs GAblaufTest(TEXT("Ewigfels.Test.Ablauf"), TEXT("Wege und Arbeitsplätze der Leute prüfen: [Id …] [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<FString> Ids = Args;
			const bool bQuit = Ids.Remove(TEXT("quit")) > 0;
			RunAblauf(World, Ids, bQuit);
		}));

	FAutoConsoleCommandWithWorldAndArgs GLeuteTest(TEXT("Ewigfels.Test.Leute"), TEXT("Bewegungen der Leute nebeneinander <Taetigkeit> … [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<FString> Ids = Args;
			const bool bQuit = Ids.Remove(TEXT("quit")) > 0;
			RunLeute(World, Ids, bQuit, 0);
		}));

	/** Filmt Zauber Bild für Bild (mit -UseFixedTimeStep -FPS=30 ruckelfrei), je Zauber einmal aus der Spielkamera und einmal von der Seite. */
	void RunFilm(UWorld* World, TArray<FString> Ids, bool bQuit, bool bSide)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		if (!Hero || World->GetTimeSeconds() < 10.f)
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(World, [World, Ids, bQuit, bSide]() { RunFilm(World, Ids, bQuit, bSide); }), 1.f, false);
			return;
		}
		if (Ids.Num() == 0)
		{
			if (bQuit) { FPlatformMisc::RequestExit(false); }
			return;
		}
		CloseCreator(PC);
		constexpr float Dauer = 4.6f;
		FKampfTest T;
		T.World = World;
		T.Hero = Hero;
		const FName Id(*Ids[0]);
		const bool bShield = Id == Hero->GetCaster()->ShieldSpell;
		T.Clear();
		AEwigfelsEnemy* Foe = T.Put(TEXT("Wilderer"), 650.f, 60.f);
		ACameraActor* Cam = nullptr;
		if (bSide)
		{
			const FVector Eye = T.Ahead(330.f, 300.f) + FVector(0.0, 0.0, 30.0);
			Cam = World->SpawnActor<ACameraActor>(Eye, (T.Ahead(40.f) + FVector(0.0, 0.0, 20.0) - Eye).Rotation());
			Cam->GetCameraComponent()->SetFieldOfView(70.f);
			PC->SetViewTarget(Cam);
		}
		UEwigfelsSpellCasterComponent* Caster = Hero->GetCaster();
		Caster->LearnSpell(Id);
		Caster->RequestSelectSet(0);
		Caster->RequestSetSlot(0, 1, Id);
		Caster->RestoreAtem(1000.f);
		T.At(0.7f, [T, Id, bShield]()
		{
			if (!T.Hero.IsValid())
			{
				return;
			}
			if (bShield)
			{
				T.Hero->GetCaster()->RequestShield(true);
				return;
			}
			T.Hero->TestCastSlot(T.Hero->GetCaster()->GetSlotSpell(1) == Id ? 1 : 0);
		});
		if (bShield)
		{
			T.At(1.8f, [T]() { if (T.Hero.IsValid()) { T.Hero->GetCaster()->OnParried.Broadcast(nullptr, T.Hero->GetActorLocation()); } });
			T.At(2.9f, [T]() { if (T.Hero.IsValid()) { T.Hero->GetCaster()->RequestShield(false); } });
		}
		const TSharedRef<int32> Bild = MakeShared<int32>(0);
		const FString Ordner = FPaths::ProjectSavedDir() / TEXT("Film") / (Ids[0] + (bSide ? TEXT("_seite") : TEXT("_spiel")));
		const double Ende = World->GetTimeSeconds() + Dauer;
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Bild, Ordner, Ende, WeakWorld = TWeakObjectPtr<UWorld>(World)](float)
		{
			if (!WeakWorld.IsValid() || WeakWorld->GetTimeSeconds() > Ende)
			{
				return false;
			}
			FScreenshotRequest::RequestScreenshot(Ordner / FString::Printf(TEXT("%04d.png"), (*Bild)++), false, false);
			return true;
		}));
		if (bSide)
		{
			Ids.RemoveAt(0);
		}
		T.At(Dauer + 2.f, [World, PC, Hero, Ids, bQuit, bSide, WeakFoe = TWeakObjectPtr<AActor>(Foe), WeakCam = TWeakObjectPtr<AActor>(Cam)]()
		{
			if (WeakFoe.IsValid()) { WeakFoe->Destroy(); }
			PC->SetViewTarget(Hero);
			if (WeakCam.IsValid()) { WeakCam->Destroy(); }
			RunFilm(World, Ids, bQuit, !bSide);
		});
	}

	FAutoConsoleCommandWithWorldAndArgs GFilm(TEXT("Ewigfels.Test.Film"), TEXT("Zauber als Bildfolge nach Saved/Film/<id>_spiel|_seite: <id> … [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<FString> Ids = Args;
			const bool bQuit = Ids.Remove(TEXT("quit")) > 0;
			RunFilm(World, Ids, bQuit, false);
		}));

	/** Filmt Gegner auf einer Kreisbahn: stehen, gehen, rennen, angreifen, getroffen werden, fallen. Bilder nach Saved/Film/<id>. */
	void RunLauf(UWorld* World, TArray<FString> Ids, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		if (!Hero || World->GetTimeSeconds() < 10.f)
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(World, [World, Ids, bQuit]() { RunLauf(World, Ids, bQuit); }), 1.f, false);
			return;
		}
		if (Ids.Num() == 0)
		{
			if (bQuit) { FPlatformMisc::RequestExit(false); }
			return;
		}
		FKampfTest T;
		T.World = World;
		T.Hero = Hero;
		T.Clear();
		for (TActorIterator<AEwigfelsTestArena> It(World); It; ++It) { World->GetTimerManager().ClearAllTimersForObject(*It); }
		AEwigfelsEnemy* Foe = T.Put(*Ids[0], -230.f, 0.f);
		const FEwigfelsCreatureDef* Def = Foe->GetCreatureDef();
		const float Size = 180.f * (Def ? Def->Look.Height : 1.f);
		const FVector2D Walk(Def ? Def->WalkSpeed : 200.f, Def ? Def->RunSpeed : 400.f);
		const FVector Mitte = T.Ahead(60.f);
		ACameraActor* Cam = World->SpawnActor<ACameraActor>(Mitte + FVector(0.0, 0.0, 40.0) - (T.Ahead(1000.f) - T.Ahead(0.f)).GetSafeNormal() * (380.0 + Size * 1.6), FRotator::ZeroRotator);
		Cam->GetCameraComponent()->SetFieldOfView(46.f);
		Hero->SetActorHiddenInGame(true);
		PC->SetViewTarget(Cam);
		for (const float Zeit : { 6.6f, 8.6f })
		{
			T.At(Zeit, [WeakFoe = TWeakObjectPtr<AEwigfelsEnemy>(Foe)]() { if (WeakFoe.IsValid()) { WeakFoe->GetBody()->PlayCast(0.7f, 0, false, FLinearColor(0.4f, 0.8f, 1.f)); } });
			T.At(Zeit + 0.7f, [WeakFoe = TWeakObjectPtr<AEwigfelsEnemy>(Foe)]() { if (WeakFoe.IsValid()) { WeakFoe->GetBody()->EndCast(true); } });
		}
		T.At(10.6f, [WeakFoe = TWeakObjectPtr<AEwigfelsEnemy>(Foe)]() { if (WeakFoe.IsValid()) { WeakFoe->GetBody()->PlayHit(WeakFoe->GetActorForwardVector()); } });
		T.At(11.8f, [WeakFoe = TWeakObjectPtr<AEwigfelsEnemy>(Foe), Hero]()
		{
			FEwigfelsDamageInfo Info;
			Info.Amount = 9999.f;
			Info.Instigator = Hero;
			if (WeakFoe.IsValid()) { WeakFoe->GetCombat()->ApplyDamage(Info); }
		});
		const TSharedRef<int32> Bild = MakeShared<int32>(0);
		const FString Ordner = FPaths::ProjectSavedDir() / TEXT("Film") / Ids[0];
		const double Start = World->GetTimeSeconds();
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([=, WeakFoe = TWeakObjectPtr<AEwigfelsEnemy>(Foe), WeakCam = TWeakObjectPtr<ACameraActor>(Cam), WeakWorld = TWeakObjectPtr<UWorld>(World)](float)
		{
			const double Zeit = WeakWorld.IsValid() ? WeakWorld->GetTimeSeconds() - Start : 99.0;
			if (Zeit > 13.6 || !WeakFoe.IsValid() || !WeakCam.IsValid())
			{
				return false;
			}
			const FVector Aussen = (WeakFoe->GetActorLocation() - Mitte).GetSafeNormal2D();
			if (Zeit > 1.4 && Zeit < 6.0)
			{
				const FVector Vor = (FVector(-Aussen.Y, Aussen.X, 0.0) + Aussen * (290.0 - FVector::Dist2D(WeakFoe->GetActorLocation(), Mitte)) * 0.005).GetSafeNormal2D();
				float& Tempo = WeakFoe->GetCharacterMovement()->MaxWalkSpeed;
				Tempo = Zeit < 1.45 ? 40.f : FMath::FInterpConstantTo(Tempo, Zeit < 3.6 ? Walk.X : Walk.Y, 1.f / 30.f, 420.f);
				WeakFoe->SetActorRotation(FMath::RInterpTo(WeakFoe->GetActorRotation(), Vor.Rotation(), 1.f / 30.f, 7.f));
				WeakFoe->AddMovementInput(Vor);
			}
			// Kamera steht fest wie auf einem Stativ und schwenkt träge mit
			const FVector Ziel = WeakFoe->GetActorLocation() + FVector(0.0, 0.0, Size * 0.42 - WeakFoe->GetSimpleCollisionHalfHeight());
			const FRotator Hin = (Ziel - WeakCam->GetActorLocation()).Rotation();
			WeakCam->SetActorRotation(*Bild == 0 ? Hin : FMath::RInterpTo(WeakCam->GetActorRotation(), Hin, 1.f / 30.f, 3.5f));
			if (Zeit > 0.4)
			{
				FScreenshotRequest::RequestScreenshot(Ordner / FString::Printf(TEXT("%04d.png"), (*Bild)++), false, false);
			}
			return true;
		}));
		Ids.RemoveAt(0);
		T.At(15.f, [World, Ids, bQuit, WeakCam = TWeakObjectPtr<AActor>(Cam)]()
		{
			RunLauf(World, Ids, bQuit);
			if (WeakCam.IsValid()) { WeakCam->Destroy(); }
		});
	}

	FAutoConsoleCommandWithWorldAndArgs GLauf(TEXT("Ewigfels.Test.Lauf"), TEXT("Gegner in Bewegung als Bildfolge nach Saved/Film/<Id>: <Id> … [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<FString> Ids = Args;
			const bool bQuit = Ids.Remove(TEXT("quit")) > 0;
			RunLauf(World, Ids, bQuit);
		}));

	/** Filmt das Spielgefühl aus der Spielkamera: Umsehen, laufen, rollen, zaubern, Schild. Bilder nach Saved/Film/Gefuehl, Messwerte unter "[Gefuehl]". */
	void RunGefuehl(UWorld* World, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		if (!Hero || World->GetTimeSeconds() < 10.f)
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(World, [World, bQuit]() { RunGefuehl(World, bQuit); }), 1.f, false);
			return;
		}
		CloseCreator(PC);
		TSharedRef<FKampfTest> T = MakeShared<FKampfTest>();
		T->World = World;
		T->Hero = Hero;
		T->Clear();
		for (TActorIterator<AEwigfelsTestArena> It(World); It; ++It) { World->GetTimerManager().ClearAllTimersForObject(*It); }
		auto Taste = [T, WeakPC = TWeakObjectPtr<APlayerController>(PC)](float Zeit, FKey K, float Dauer)
		{
			auto Sende = [WeakPC, K](EInputEvent E) { if (WeakPC.IsValid()) { WeakPC->InputKey(FInputKeyEventArgs::CreateSimulated(K, E, E == IE_Pressed ? 1.f : 0.f)); } };
			T->At(Zeit, [Sende]() { Sende(IE_Pressed); });
			T->At(Zeit + Dauer, [Sende]() { Sende(IE_Released); });
		};
		// Laufen in alle Richtungen
		Taste(3.2f, EKeys::W, 1.6f);
		Taste(4.8f, EKeys::D, 1.0f);
		Taste(5.8f, EKeys::S, 1.4f);
		Taste(7.2f, EKeys::A, 1.0f);
		// Rollen: vor, links, zurück, rechts, ohne Richtung
		const FKey Richtungen[] = { EKeys::W, EKeys::A, EKeys::S, EKeys::D };
		for (int32 i = 0; i < 5; ++i)
		{
			if (i < 4) { Taste(9.f + i * 1.3f, Richtungen[i], 0.5f); }
			Taste(9.1f + i * 1.3f, EKeys::C, 0.1f);
		}
		// Zaubern auf einen Gegner weit neben der Bildmitte, danach Schild
		T->At(16.f, [T]() { T->Foe = T->Put(TEXT("Schildtraeger"), 750.f, -420.f); });
		for (int32 i = 0; i < 3; ++i) { Taste(17.f + i * 0.9f, EKeys::LeftMouseButton, 0.1f); }
		for (const float Zeit : { 16.9f, 17.8f, 18.7f, 19.9f }) { T->At(Zeit, [T]() { T->Log(TEXT("Basiszauber")); }); }
		Taste(20.6f, EKeys::RightMouseButton, 2.8f);
		const TSharedRef<int32> Bild = MakeShared<int32>(0);
		const double Start = World->GetTimeSeconds();
		const double Yaw = 180.0; // vom Brunnen weg, freier Hof
		PC->SetControlRotation(FRotator(-8.0, Yaw, 0.0));
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([=, WeakPC = TWeakObjectPtr<APlayerController>(PC), WeakWorld = TWeakObjectPtr<UWorld>(World)](float)
		{
			const double Zeit = WeakWorld.IsValid() ? WeakWorld->GetTimeSeconds() - Start : 99.0;
			if (Zeit > 24.0 || !WeakPC.IsValid() || !T->Hero.IsValid())
			{
				if (bQuit) { FPlatformMisc::RequestExit(false); }
				return false;
			}
			// Kamera: im Stand einmal herum, beim Laufen leichter Schwenk, im Schild halb herum und zurück
			const double Dreh = Zeit < 3.0 ? 360.0 * FMath::SmoothStep(0.3, 2.8, Zeit) : Zeit > 21.0 ? 100.0 * FMath::Sin(FMath::Clamp((Zeit - 21.0) / 2.2, 0.0, 1.0) * PI) : 0.0;
			WeakPC->SetControlRotation(FRotator(-8.0, Yaw + Dreh, 0.0));
			if (*Bild % 6 == 0)
			{
				const AEwigfelsCharacter* H = T->Hero.Get();
				UE_LOG(LogTemp, Display, TEXT("[Gefuehl] %d t=%.1f Blick=%.0f Figur=%.0f Tempo=%.0f Ort=%s Huefte=%.0f"), *Bild, Zeit, FRotator::NormalizeAxis(Yaw + Dreh), H->GetActorRotation().Yaw,
					H->GetVelocity().Size2D(), *H->GetActorLocation().ToCompactString(), FVector::Dist2D(H->GetMesh()->GetSocketLocation(TEXT("pelvis")), H->GetActorLocation()));
			}
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Film/Gefuehl") / FString::Printf(TEXT("%04d.png"), (*Bild)++), false, false);
			return true;
		}));
	}

	FAutoConsoleCommandWithWorldAndArgs GGefuehl(TEXT("Ewigfels.Test.Gefuehl"), TEXT("Umsehen, laufen, rollen, zaubern, Schild aus der Spielkamera als Bildfolge nach Saved/Film/Gefuehl [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunGefuehl(World, Args.Contains(TEXT("quit")));
		}));

	/** Filmt echte Gegnertreffer aus der Spielkamera: wuchtig von vorn und hinten, leicht von vorn, Ansturm eines Bären. Bilder nach Saved/Film/Treffer. */
	void RunTreffer(UWorld* World, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		if (!Hero || World->GetTimeSeconds() < 10.f)
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(World, [World, bQuit]() { RunTreffer(World, bQuit); }), 1.f, false);
			return;
		}
		CloseCreator(PC);
		TSharedRef<FKampfTest> T = MakeShared<FKampfTest>();
		T->World = World;
		T->Hero = Hero;
		T->Clear();
		for (TActorIterator<AEwigfelsTestArena> It(World); It; ++It) { World->GetTimerManager().ClearAllTimersForObject(*It); }
		struct FFall { const TCHAR* Gegner; const TCHAR* Zauber; float Abstand; };
		const FFall Faelle[] = { { TEXT("Novize"), TEXT("novize_ansturm"), 360.f }, { TEXT("Novize"), TEXT("novize_ansturm"), -360.f },
			{ TEXT("Fluchsaenger"), TEXT("fluch_kugel"), 800.f }, { TEXT("Borkenbaer"), TEXT("baer_ansturm"), 420.f } };
		const FVector Ort = Hero->GetActorLocation();
		for (int32 i = 0; i < UE_ARRAY_COUNT(Faelle); ++i)
		{
			const FFall Fall = Faelle[i];
			T->At(1.f + i * 6.5f, [T, Fall, Ort, WeakPC = TWeakObjectPtr<APlayerController>(PC)]()
			{
				if (!WeakPC.IsValid() || !T->Hero.IsValid()) { return; }
				T->Clear();
				T->Hero->GetCombat()->Heal(500.f);
				T->Hero->TeleportTo(Ort, FRotator(0.0, 180.0, 0.0));
				WeakPC->SetControlRotation(FRotator(-10.0, 180.0, 0.0));
				T->Foe = T->Put(Fall.Gegner, Fall.Abstand, 0.f);
			});
			T->At(2.f + i * 6.5f, [T, Fall]()
			{
				if (T->Foe.IsValid() && T->Hero.IsValid())
				{
					const EEwigfelsCastFailReason Reason = T->Foe->GetCaster()->CastSpell(Fall.Zauber, T->Hero->GetActorLocation(), T->Hero.Get());
					UE_LOG(LogTemp, Display, TEXT("[Treffer] %s %s"), Fall.Zauber, *UEnum::GetValueAsString(Reason));
				}
			});
		}
		const TSharedRef<int32> Bild = MakeShared<int32>(0);
		const double Start = World->GetTimeSeconds();
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([=, WeakWorld = TWeakObjectPtr<UWorld>(World)](float)
		{
			const double Zeit = WeakWorld.IsValid() ? WeakWorld->GetTimeSeconds() - Start : 99.0;
			if (Zeit > 27.0 || !T->Hero.IsValid())
			{
				if (bQuit) { FPlatformMisc::RequestExit(false); }
				return false;
			}
			if (Zeit > 1.0)
			{
				const AEwigfelsCharacter* H = T->Hero.Get();
				auto Hoch = [H](const TCHAR* Knochen) { return H->GetMesh()->GetSocketLocation(Knochen).Z - H->GetMesh()->GetComponentLocation().Z; };
				UE_LOG(LogTemp, Display, TEXT("[Treffer] %d t=%.2f Weg=%.0f Hoehe=%.0f frei=%d Leben=%.0f Huefte=%.0f Kopf=%.0f Fuss=%.0f/%.0f Liegt=%.2f"), *Bild, Zeit, FVector::Dist2D(H->GetActorLocation(), Ort), H->GetActorLocation().Z - Ort.Z,
					H->GetCombat()->CanAct(), H->GetCombat()->GetHealth(), Hoch(TEXT("pelvis")), Hoch(TEXT("head")), Hoch(TEXT("foot_l")), Hoch(TEXT("foot_r")), H->GetMesh()->GetAnimInstance()->GetCurveValue(TEXT("EwigfelsLiegt")));
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Film/Treffer") / FString::Printf(TEXT("%04d.png"), (*Bild)++), false, false);
			}
			return true;
		}));
	}

	FAutoConsoleCommandWithWorldAndArgs GTreffer(TEXT("Ewigfels.Test.Treffer"), TEXT("Spielfigur wird von echten Gegnerzaubern getroffen, Bildfolge nach Saved/Film/Treffer [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunTreffer(World, Args.Contains(TEXT("quit")));
		}));

	/** Filmt die Kampfkamera mit zwei angreifenden Gegnern: hinsehen, umkreisen, selbst wegsehen, nächster Gegner nach einem Sieg. Bilder nach Saved/Film/Kampfblick. */
	void RunKampfblick(UWorld* World, TArray<FString> Ids, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		if (!Hero || World->GetTimeSeconds() < 10.f)
		{
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(World, [World, Ids, bQuit]() { RunKampfblick(World, Ids, bQuit); }), 1.f, false);
			return;
		}
		CloseCreator(PC);
		TSharedRef<FKampfTest> T = MakeShared<FKampfTest>();
		T->World = World;
		T->Hero = Hero;
		T->Clear();
		for (TActorIterator<AEwigfelsTestArena> It(World); It; ++It) { World->GetTimerManager().ClearAllTimersForObject(*It); }
		PC->SetControlRotation(FRotator(-8.0, 180.0, 0.0));
		auto Sende = [WeakPC = TWeakObjectPtr<APlayerController>(PC)](FKey K, EInputEvent E, float Wert)
		{
			if (WeakPC.IsValid()) { WeakPC->InputKey(FInputKeyEventArgs::CreateSimulated(K, E, Wert)); }
		};
		auto Taste = [T, Sende](float Zeit, FKey K, float Dauer)
		{
			T->At(Zeit, [=]() { Sende(K, IE_Pressed, 1.f); });
			T->At(Zeit + Dauer, [=]() { Sende(K, IE_Released, 0.f); });
		};
		T->At(1.5f, [T, Ids]()
		{
			AEwigfelsEnemy* Erster = T->Put(Ids.IsValidIndex(1) ? *Ids[1] : TEXT("Schildtraeger"), 800.f, -750.f);
			T->Foe = T->Put(Ids.IsValidIndex(0) ? *Ids[0] : TEXT("Wildererhund"), 100.f, 1300.f);
			for (AEwigfelsEnemy* E : { Erster, T->Foe.Get() }) { E->SetHunting(true); E->GetController()->SetActorTickEnabled(true); }
		});
		for (int32 i = 0; i < 3; ++i) { Taste(3.5f + i * 0.9f, EKeys::LeftMouseButton, 0.1f); }
		Taste(4.f, EKeys::D, 2.f);
		T->At(7.5f, [T]()
		{
			FEwigfelsDamageInfo Info;
			Info.Amount = 9999.f;
			Info.Instigator = T->Hero.Get();
			if (UEwigfelsCombatComponent* Ziel = UEwigfelsCombatComponent::Find(T->Hero->GetAimAssist()->GetTarget())) { Ziel->ApplyDamage(Info); }
		});
		const TSharedRef<int32> Bild = MakeShared<int32>(0);
		const TSharedRef<double> Rutsch = MakeShared<double>(0.0);
		const TSharedRef<TArray<FVector>> Alt = MakeShared<TArray<FVector>>();
		Alt->Init(FVector::ZeroVector, 2);
		const double Start = World->GetTimeSeconds();
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([=, WeakPC = TWeakObjectPtr<APlayerController>(PC), WeakWorld = TWeakObjectPtr<UWorld>(World)](float)
		{
			const double Zeit = WeakWorld.IsValid() ? WeakWorld->GetTimeSeconds() - Start : 99.0;
			if (Zeit > 13.0 || !WeakPC.IsValid() || !T->Hero.IsValid())
			{
				if (bQuit) { FPlatformMisc::RequestExit(false); }
				return false;
			}
			// Rutscht der Fuß, der gerade am Boden ist? Mittel über sechs Bilder
			if (const ACharacter* Laeufer = Cast<ACharacter>(T->Hero->GetAimAssist()->GetTarget()))
			{
				const FVector Fuss[2] = { Laeufer->GetMesh()->GetSocketLocation(TEXT("foot_l")), Laeufer->GetMesh()->GetSocketLocation(TEXT("foot_r")) };
				const int32 Unten = Fuss[0].Z < Fuss[1].Z ? 0 : 1;
				*Rutsch += FVector::Dist2D(Fuss[Unten], (*Alt)[Unten]) * 30.0 / 6.0;
				(*Alt)[0] = Fuss[0];
				(*Alt)[1] = Fuss[1];
			}
			if (Zeit > 10.0 && Zeit < 10.5) { Sende(EKeys::MouseX, IE_Axis, 40.f); } // selbst wegsehen
			if (*Bild % 6 == 0)
			{
				const UEwigfelsAimAssistComponent* Aim = T->Hero->GetAimAssist();
				const AActor* Ziel = Aim->GetTarget();
				FVector Ort;
				FRotator Blick;
				WeakPC->GetPlayerViewPoint(Ort, Blick);
				// Wohin der sichtbare Körper zeigt: quer zur Linie zwischen den Oberschenkeln
				const auto Koerper = [T]()
				{
					const FVector Quer = T->Hero->GetMesh()->GetSocketLocation(TEXT("thigh_r")) - T->Hero->GetMesh()->GetSocketLocation(TEXT("thigh_l"));
					return FRotator::NormalizeAxis(Quer.Rotation().Yaw - 90.0);
				};
				UE_LOG(LogTemp, Display, TEXT("[Kampfblick] %d t=%.1f Blick=%.0f/%.0f Kampf=%d Ziel=%s Figur=%.0f Becken=%.0f daneben=%.0f Abstand=%.0f Zieltempo=%.0f Laufwinkel=%.0f Rutsch=%.0f"), *Bild, Zeit, Blick.Yaw, Blick.Pitch, Aim->IsFighting(), *GetNameSafe(Ziel), T->Hero->GetActorRotation().Yaw, Koerper(),
					Ziel ? FRotator::NormalizeAxis((Ziel->GetActorLocation() - Ort).Rotation().Yaw - Blick.Yaw) : 0.0, Ziel ? FVector::Dist2D(Ziel->GetActorLocation(), T->Hero->GetActorLocation()) : 0.0,
					Ziel ? Ziel->GetVelocity().Size2D() : 0.0, Ziel ? FRotator::NormalizeAxis(Ziel->GetVelocity().Rotation().Yaw - Ziel->GetActorRotation().Yaw) : 0.0, *Rutsch);
				*Rutsch = 0.0;
			}
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Film/Kampfblick") / FString::Printf(TEXT("%04d.png"), (*Bild)++), true, false);
			return true;
		}));
	}

	FAutoConsoleCommandWithWorldAndArgs GKampfblick(TEXT("Ewigfels.Test.Kampfblick"), TEXT("Kampfkamera mit zwei Gegnern als Bildfolge nach Saved/Film/Kampfblick: [Id Id] [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<FString> Ids = Args;
			const bool bQuit = Ids.Remove(TEXT("quit")) > 0;
			RunKampfblick(World, Ids, bQuit);
		}));

	FAutoConsoleCommandWithWorldAndArgs GKampfTest(TEXT("Ewigfels.Test.Kampf"), TEXT("Farbschild, Turmschild, Jonglieren, Ragdoll, Wurf [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunKampf(World, Args.Contains(TEXT("quit")));
		}));
}

#endif
