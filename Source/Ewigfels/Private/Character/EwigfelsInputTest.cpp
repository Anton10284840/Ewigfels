// Copyright Ewigfels. Alle Rechte vorbehalten.

// Test-Befehl "Ewigfels.Test.Steuerung [quit]": schickt simulierte Tasten direkt an den PlayerController (kein echtes
// Maus/Tastatur-Signal des Betriebssystems) und protokolliert, was passiert: Laufen, Sprinten, Springen, Zauberrad (RB),
// Weise wirken (Y) und ob Tasten des Game Animation Samples (Gehen auf RB, Ducken auf C, Ragdoll auf R) noch auslösen.
// Ergebnis im Log unter "[Steuerung-Test]". Nur Entwicklungs-Builds.

#include "Character/EwigfelsCharacter.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Appearance/EwigfelsAppearanceTypes.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "TimerManager.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING

namespace EwigfelsInputTest
{
	FString GaitOf(AEwigfelsCharacter* Char)
	{
		FProperty* Prop = Char ? Char->GetClass()->FindPropertyByName(TEXT("Gait")) : nullptr;
		if (!Prop)
		{
			return TEXT("(kein Gait)");
		}
		FString Text;
		Prop->ExportTextItem_Direct(Text, Prop->ContainerPtrToValuePtr<void>(Char), nullptr, Char, PPF_None);
		return Text;
	}

	void Report(AEwigfelsCharacter* Char, const TCHAR* Label)
	{
		if (!Char)
		{
			return;
		}
		const UAnimInstance* Anim = Char->GetMesh() ? Char->GetMesh()->GetAnimInstance() : nullptr;
		const UAnimMontage* Montage = Anim ? Anim->GetCurrentActiveMontage() : nullptr;
		UE_LOG(LogTemp, Display, TEXT("[Steuerung-Test] %s: Tempo=%.0f Luft=%d Gait=%s Geduckt=%d Ragdoll=%d Ebene=%d Montage=%s"),
			Label, Char->GetVelocity().Size2D(), Char->GetCharacterMovement()->IsFalling(), *GaitOf(Char),
			Char->bIsCrouched, Char->GetMesh() && Char->GetMesh()->IsSimulatingPhysics(), Char->IsSpellLayerHeld(),
			Montage ? *Montage->GetName() : TEXT("-"));
	}

	void Key(APlayerController* PC, const FKey& Key, EInputEvent Event)
	{
		if (PC)
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, Event, Event == IE_Released ? 0.f : 1.f));
		}
	}

	void RunInput(UWorld* World, bool bQuit, int32 Tries = 0)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Char = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!Char || World->GetTimeSeconds() < 4.f)
		{
			if (World && Tries < 60)
			{
				FTimerHandle Retry;
				TWeakObjectPtr<UWorld> WeakWorld(World);
				World->GetTimerManager().SetTimer(Retry, FTimerDelegate::CreateLambda([WeakWorld, bQuit, Tries]()
				{
					if (WeakWorld.IsValid())
					{
						RunInput(WeakWorld.Get(), bQuit, Tries + 1);
					}
				}), 1.f, false);
			}
			return;
		}
		if (ULocalPlayer* LP = PC->GetLocalPlayer())
		{
			if (UEwigfelsCreatorSubsystem* Creator = LP->GetSubsystem<UEwigfelsCreatorSubsystem>(); Creator && Creator->IsOpen())
			{
				Creator->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); });
				Creator->Confirm();
			}
		}
		TWeakObjectPtr<AEwigfelsCharacter> Weak(Char);
		TWeakObjectPtr<APlayerController> WeakPC(PC);
		FTimerManager& Timers = World->GetTimerManager();
		auto At = [&Timers](float Seconds, TFunction<void()> Fn)
		{
			FTimerHandle Handle;
			Timers.SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(Fn)), Seconds, false);
		};
		auto Press = [WeakPC](const FKey& K) { Key(WeakPC.Get(), K, IE_Pressed); };
		auto Release = [WeakPC](const FKey& K) { Key(WeakPC.Get(), K, IE_Released); };
		auto Log = [Weak](const TCHAR* L) { Report(Weak.Get(), L); };

		At(2.0f, [Log]() { Log(TEXT("Start")); });
		// Laufen (W), dann Sprinten (Shift), dann Controller-Sprint (L3)
		At(2.5f, [Press]() { Press(EKeys::W); });
		At(3.5f, [Log]() { Log(TEXT("W gehalten")); });
		At(3.6f, [Press]() { Press(EKeys::LeftShift); });
		At(4.6f, [Log]() { Log(TEXT("W + Shift")); });
		At(4.7f, [Release]() { Release(EKeys::LeftShift); });
		At(4.8f, [Press]() { Press(EKeys::Gamepad_LeftThumbstick); });
		At(5.8f, [Log]() { Log(TEXT("W + L3")); });
		At(5.9f, [Release]() { Release(EKeys::Gamepad_LeftThumbstick); });
		At(6.0f, [Press]() { Press(EKeys::Gamepad_LeftShoulder); });
		At(7.0f, [Log]() { Log(TEXT("W + LB (Sample-Sprint, sollte geschluckt sein)")); });
		At(7.1f, [Release]() { Release(EKeys::Gamepad_LeftShoulder); });
		At(7.2f, [Release]() { Release(EKeys::W); });
		// Springen
		At(8.5f, [Press]() { Press(EKeys::SpaceBar); });
		At(8.7f, [Log]() { Log(TEXT("Leertaste")); });
		At(8.8f, [Release]() { Release(EKeys::SpaceBar); });
		// RB halten: Zauber-Ebene an, kein Gehen
		At(10.0f, [Press]() { Press(EKeys::Gamepad_RightShoulder); });
		At(10.6f, [Log]() { Log(TEXT("RB gehalten")); });
		At(10.7f, [Press]() { Press(EKeys::W); });
		At(11.5f, [Log]() { Log(TEXT("RB + W (Gait darf nicht Walk sein)")); });
		At(11.6f, [Release]() { Release(EKeys::W); Release(EKeys::Gamepad_RightShoulder); });
		// RB + Y: Platz 1 des aktiven Sets wirken (ohne RB wäre Y frei)
		At(12.9f, [Press]() { Press(EKeys::Gamepad_RightShoulder); });
		At(13.0f, [Press]() { Press(EKeys::Gamepad_FaceButton_Top); });
		At(13.25f, [Log]() { Log(TEXT("RB + Y")); });
		At(13.3f, [Release]() { Release(EKeys::Gamepad_FaceButton_Top); Release(EKeys::Gamepad_RightShoulder); });
		// C (Sample: Ducken, bei uns Ausweichen), R (Sample: Ragdoll)
		At(15.0f, [Press]() { Press(EKeys::C); });
		At(15.4f, [Log]() { Log(TEXT("C")); });
		At(15.5f, [Release]() { Release(EKeys::C); });
		At(16.5f, [Press]() { Press(EKeys::R); });
		At(17.0f, [Log]() { Log(TEXT("R")); });
		At(17.1f, [Release]() { Release(EKeys::R); });
		At(18.0f, [bQuit]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Steuerung-Test] fertig"));
			if (bQuit)
			{
				FPlatformMisc::RequestExit(false);
			}
		});
	}

	/** Schild: rechte Maustaste halten (simuliert), Screenshots nach Saved/Screenshots/Schild. */
	void RunShield(UWorld* World, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->GetPawn() || World->GetTimeSeconds() < 5.f)
		{
			if (World)
			{
				FTimerHandle Retry;
				TWeakObjectPtr<UWorld> WeakWorld(World);
				World->GetTimerManager().SetTimer(Retry, FTimerDelegate::CreateLambda([WeakWorld, bQuit]()
				{
					if (WeakWorld.IsValid()) { RunShield(WeakWorld.Get(), bQuit); }
				}), 1.f, false);
			}
			return;
		}
		if (ULocalPlayer* LP = PC->GetLocalPlayer())
		{
			if (UEwigfelsCreatorSubsystem* Creator = LP->GetSubsystem<UEwigfelsCreatorSubsystem>(); Creator && Creator->IsOpen())
			{
				Creator->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); });
				Creator->Confirm();
			}
		}
		TWeakObjectPtr<APlayerController> WeakPC(PC);
		FTimerManager& Timers = World->GetTimerManager();
		auto At = [&Timers](float Seconds, TFunction<void()> Fn)
		{
			FTimerHandle Handle;
			Timers.SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(Fn)), Seconds, false);
		};
		auto Shot = [](const TCHAR* Name)
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Schild") / (FString(Name) + TEXT(".png")), false, false);
		};
		At(1.0f, [WeakPC]() { Key(WeakPC.Get(), EKeys::RightMouseButton, IE_Pressed); });
		At(1.3f, [Shot]() { Shot(TEXT("1_Schild_0_3s")); });
		At(2.0f, [Shot]() { Shot(TEXT("2_Schild_1s")); });
		At(3.0f, [Shot]() { Shot(TEXT("3_Schild_2s")); });
		At(3.2f, [WeakPC]() { Key(WeakPC.Get(), EKeys::RightMouseButton, IE_Released); });
		At(3.6f, [Shot]() { Shot(TEXT("4_nach_Loslassen")); });
		At(4.5f, [bQuit]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Schild-Test] fertig"));
			if (bQuit) { FPlatformMisc::RequestExit(false); }
		});
	}

	/** Ausweichen: Rolle nach vorn, Schritte zurück/links/rechts (simuliert), Bilderserie nach Saved/Screenshots/Ausweichen. */
	void RunDodge(UWorld* World, bool bQuit)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Char = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!Char || World->GetTimeSeconds() < 5.f)
		{
			if (World)
			{
				FTimerHandle Retry;
				TWeakObjectPtr<UWorld> WeakWorld(World);
				World->GetTimerManager().SetTimer(Retry, FTimerDelegate::CreateLambda([WeakWorld, bQuit]()
				{
					if (WeakWorld.IsValid()) { RunDodge(WeakWorld.Get(), bQuit); }
				}), 1.f, false);
			}
			return;
		}
		if (ULocalPlayer* LP = PC->GetLocalPlayer())
		{
			if (UEwigfelsCreatorSubsystem* Creator = LP->GetSubsystem<UEwigfelsCreatorSubsystem>(); Creator && Creator->IsOpen())
			{
				Creator->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); });
				Creator->Confirm();
			}
		}
		TWeakObjectPtr<AEwigfelsCharacter> Weak(Char);
		TWeakObjectPtr<APlayerController> WeakPC(PC);
		FTimerManager& Timers = World->GetTimerManager();
		auto At = [&Timers](float Seconds, TFunction<void()> Fn)
		{
			FTimerHandle Handle;
			Timers.SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(Fn)), Seconds, false);
		};
		const TPair<FKey, const TCHAR*> Moves[] = {
			{EKeys::W, TEXT("Vor")}, {EKeys::S, TEXT("Zurueck")}, {EKeys::A, TEXT("Links")}, {EKeys::D, TEXT("Rechts")}};
		// Das erste Bild ruckelt immer (Speicher wird angelegt), darum eins vorweg
		At(0.5f, []() { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Ausweichen/0_Start.png"), false, false); });
		float T = 2.f;
		for (const TPair<FKey, const TCHAR*>& Move : Moves)
		{
			const FKey Dir = Move.Key;
			const FString Name = Move.Value;
			At(T, [WeakPC, Dir]() { Key(WeakPC.Get(), Dir, IE_Pressed); });
			At(T + 0.06f, [WeakPC, Weak, Name]()
			{
				Report(Weak.Get(), *(Name + TEXT(" vorher")));
				Key(WeakPC.Get(), EKeys::C, IE_Pressed);
			});
			At(T + 0.12f, [WeakPC, Dir]() { Key(WeakPC.Get(), EKeys::C, IE_Released); Key(WeakPC.Get(), Dir, IE_Released); });
			for (int32 i = 0; i < 8; ++i)
			{
				At(T + 0.1f + i * 0.09f, [Weak, Name, i]()
				{
					const AEwigfelsCharacter* C = Weak.Get();
					if (!C || !C->GetMesh()) { return; }
					Report(Weak.Get(), *FString::Printf(TEXT("%s_%d"), *Name, i));
					// Abstand Hüfte–Kapsel: muss klein bleiben, sonst läuft die Animation der Figur davon
					const FVector Off = C->GetMesh()->GetSocketLocation(TEXT("pelvis")) - C->GetActorLocation();
					UE_LOG(LogTemp, Display, TEXT("[Ausweich-Test] %s_%d Huefte-Abstand=%.0f Ort=%s"), *Name, i, Off.Size2D(), *C->GetActorLocation().ToCompactString());
					FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Ausweichen") / FString::Printf(TEXT("%s_%d.png"), *Name, i), false, false);
				});
			}
			T += 3.f;
		}
		At(T, [bQuit]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Ausweich-Test] fertig"));
			if (bQuit) { FPlatformMisc::RequestExit(false); }
		});
	}

	FAutoConsoleCommandWithWorldAndArgs GTestDodge(
		TEXT("Ewigfels.Test.Ausweichen"),
		TEXT("Rolle und Ausweichschritte per simulierter Tasten, Bilder nach Saved/Screenshots/Ausweichen (quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunDodge(World, Args.Contains(TEXT("quit")));
		}));

	FAutoConsoleCommandWithWorldAndArgs GTestShield(
		TEXT("Ewigfels.Test.Schild"),
		TEXT("Schild per simulierter rechter Maustaste halten, Screenshots nach Saved/Screenshots/Schild (quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunShield(World, Args.Contains(TEXT("quit")));
		}));

	FAutoConsoleCommandWithWorldAndArgs GTestInput(
		TEXT("Ewigfels.Test.Steuerung"),
		TEXT("Simulierte Tasten an den PlayerController: Laufen/Sprinten/Springen/Rad/Weise + Sample-Tasten prüfen, Log [Steuerung-Test] (Argument quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunInput(World, Args.Contains(TEXT("quit")));
		}));
}

#endif
