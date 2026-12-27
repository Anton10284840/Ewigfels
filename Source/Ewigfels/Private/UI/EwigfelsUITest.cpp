// Copyright Ewigfels. Alle Rechte vorbehalten.

// Test-Befehl "Ewigfels.Test.UI [quit]": zeigt nacheinander Kampf-Anzeige, Zauberrad (Maus und Controller) und Zauberbuch
// (Maus und Controller) und macht Screenshots nach Saved/Screenshots/UI. Ohne Maus/Tastatur, damit er per -ExecCmds
// im Hintergrund laufen kann. Nur Entwicklungs-Builds.

#include "Character/EwigfelsCharacter.h"
#include "Appearance/EwigfelsAppearanceTypes.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "InputKeyEventArgs.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "UI/EwigfelsSpellbookComponent.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING

namespace EwigfelsUITest
{
	void UIShot(const FString& Name)
	{
		const FString File = FPaths::ProjectSavedDir() / TEXT("Screenshots/UI") / (Name + TEXT(".png"));
		FScreenshotRequest::RequestScreenshot(File, true, false);
		UE_LOG(LogTemp, Display, TEXT("[UI-Test] Screenshot %s"), *Name);
	}

	/** Neues Spiel beginnt im Spiegel: Figur übernehmen. */
	void CloseCreator(const APlayerController* PC)
	{
		const ULocalPlayer* LP = PC->GetLocalPlayer();
		if (UEwigfelsCreatorSubsystem* Creator = LP ? LP->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr; Creator && Creator->IsOpen())
		{
			Creator->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); });
			Creator->Confirm();
		}
	}

	void RunUI(UWorld* World, bool bQuit, int32 Tries = 0)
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
						RunUI(WeakWorld.Get(), bQuit, Tries + 1);
					}
				}), 1.f, false);
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[UI-Test] keine Spielfigur"));
			}
			return;
		}
		CloseCreator(PC);
		TWeakObjectPtr<AEwigfelsCharacter> Weak(Char);
		FTimerManager& Timers = World->GetTimerManager();
		auto At = [&Timers](float Seconds, TFunction<void()> Fn)
		{
			FTimerHandle Handle;
			Timers.SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(Fn)), Seconds, false);
		};

		// 1) Kampf-Anzeige, einmal mit Abklingzeit (Platz 2 wirken)
		At(3.0f, []() { UIShot(TEXT("1_HUD")); });
		At(3.5f, [Weak]() { if (Weak.IsValid()) { Weak->TestCastSlot(2); } });
		At(4.3f, []() { UIShot(TEXT("2_HUD_Abklingzeit")); });
		// 2) Set wechseln (Maus/Tastatur), dann Controller mit gehaltener Zauber-Ebene (RB)
		At(6.0f, [Weak]() { if (Weak.IsValid()) { Weak->TestSelectSet(1); } });
		At(6.3f, [Weak]() { UE_LOG(LogTemp, Display, TEXT("[UI-Test] Set=%d"), Weak.IsValid() ? Weak->GetCaster()->GetActiveSet() : -1); UIShot(TEXT("3_Set2_Maus")); });
		At(8.0f, [Weak]() { if (Weak.IsValid()) { Weak->TestHoldSpellLayer(true, true); } });
		At(8.6f, [Weak]() { UE_LOG(LogTemp, Display, TEXT("[UI-Test] Ebene=%d"), Weak.IsValid() && Weak->IsSpellLayerHeld()); UIShot(TEXT("4_Zauberebene_Controller")); });
		At(9.2f, [Weak]() { if (Weak.IsValid()) { Weak->TestHoldSpellLayer(false, true); Weak->TestSelectSet(0); } });
		At(9.8f, []() { UIShot(TEXT("5_zurueck_Set1")); });
		// 3) Zauberbuch mit Maus/Tastatur, dann Controller
		At(11.0f, [Weak]() { if (Weak.IsValid()) { Weak->TestToggleSpellbook(false); } });
		At(11.8f, []() { UIShot(TEXT("6_Zauberbuch_Maus")); });
		At(12.4f, [Weak]() { if (Weak.IsValid()) { Weak->TestToggleSpellbook(false); } });
		At(13.2f, [Weak]() { if (Weak.IsValid()) { Weak->TestToggleSpellbook(true); } });
		At(14.0f, []() { UIShot(TEXT("7_Zauberbuch_Controller")); });
		At(14.6f, [Weak]() { if (Weak.IsValid()) { Weak->TestToggleSpellbook(true); } });
		At(16.0f, [bQuit]()
		{
			UE_LOG(LogTemp, Display, TEXT("[UI-Test] fertig"));
			if (bQuit)
			{
				FPlatformMisc::RequestExit(false);
			}
		});
	}

	/** Filmt das Einsetzen im Zauberbuch mit simulierten Tasten nach Saved/Film/Zauberbuch (30 Bilder/s mit -UseFixedTimeStep -FPS=30). */
	void RunBook(UWorld* World)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Char = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!World)
		{
			return;
		}
		FTimerManager& Timers = World->GetTimerManager();
		auto At = [&Timers](float Seconds, TFunction<void()> Fn)
		{
			FTimerHandle Handle;
			Timers.SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(Fn)), Seconds, false);
		};
		if (!Char || World->GetTimeSeconds() < 5.f)
		{
			At(1.f, [Weak = TWeakObjectPtr<UWorld>(World)]() { RunBook(Weak.Get()); });
			return;
		}
		CloseCreator(PC);
		const TWeakObjectPtr<AEwigfelsCharacter> Weak(Char);
		const TWeakObjectPtr<APlayerController> WeakPC(PC);
		constexpr float Wait = 6.f; // Begrüßung ausblenden lassen
		const TArray<FName> Before = Char->GetCaster()->GetLoadout();
		At(Wait, [Weak]() { if (Weak.IsValid()) { Weak->TestToggleSpellbook(false); } });
		// Platz 1 wählen, zwei Siegel weiter, einsetzen; Platz 5 ebenso; dann ein Siegel mit Zifferntaste; zuletzt zwei Plätze tauschen
		const TPair<float, FKey> Keys[] = {
			{ 1.0f, EKeys::Enter }, { 1.3f, EKeys::Right }, { 1.5f, EKeys::Right }, { 1.8f, EKeys::Enter },
			{ 3.2f, EKeys::Right }, { 3.5f, EKeys::Enter }, { 3.8f, EKeys::Right }, { 4.0f, EKeys::Right }, { 4.3f, EKeys::Enter },
			{ 5.7f, EKeys::Left }, { 5.9f, EKeys::Left }, { 6.1f, EKeys::Left }, { 6.4f, EKeys::Three }, { 7.9f, EKeys::Four } };
		for (const TPair<float, FKey>& Step : Keys)
		{
			for (const bool bDown : { true, false })
			{
				At(Wait + Step.Key + (bDown ? 0.f : 0.07f), [WeakPC, Weak, Key = Step.Value, bDown]()
				{
					if (WeakPC.IsValid() && Weak.IsValid())
					{
						WeakPC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
						const UEwigfelsSpellbookComponent* Book = Weak->GetSpellbook();
						UE_LOG(LogTemp, Display, TEXT("[Buch-Test] %s Reihe=%d Platz=%d Karte=%d"), *Key.ToString(), Book->GetFocusRow(), Book->GetFocusedSlot(), Book->GetFocusedCard());
					}
				});
			}
		}
		for (int32 i = 0; i < 285; ++i)
		{
			At(Wait + 0.3f + i / 30.f, [i]() { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Film/Zauberbuch/%04d.png"), i), true, false); });
		}
		At(Wait + 10.5f, [Weak, Before]()
		{
			if (Weak.IsValid())
			{
				for (int32 Slot = 1; Slot <= UEwigfelsSpellCasterComponent::SlotsPerSet; ++Slot) // Belegung wie vorher
				{
					Weak->GetCaster()->RequestSetSlot(0, Slot, Before[1 + Slot]);
				}
			}
			FPlatformMisc::RequestExit(false);
		});
	}

	FAutoConsoleCommandWithWorld GTestBook(TEXT("Ewigfels.Test.Zauberbuch"), TEXT("Siegel einsetzen, tauschen, Bilder nach Saved/Film/Zauberbuch, danach beenden"),
		FConsoleCommandWithWorldDelegate::CreateStatic(&RunBook));

	FAutoConsoleCommandWithWorldAndArgs GTestUI(
		TEXT("Ewigfels.Test.UI"),
		TEXT("Kampf-Anzeige, Zauber-Sets und Zauberbuch zeigen, Screenshots nach Saved/Screenshots/UI (Argument quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunUI(World, Args.Contains(TEXT("quit")));
		}));
}

#endif
