// Copyright Ewigfels. Alle Rechte vorbehalten.

// Test-Befehl "Ewigfels.Test.Editor [quit]": geht den Charakter-Editor Schritt für Schritt durch (geführte Erstellung),
// würfelt eine Figur, nimmt zurück, übernimmt und öffnet danach den Schneider-Laden. Bilder nach
// Saved/Screenshots/Editor, Ergebnis im Log unter "[Editor-Test]". Nur Entwicklungs-Builds.

#include "UI/EwigfelsCharacterCreator.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING

namespace EwigfelsCreatorTest
{
	void EditorShot(const FString& Name)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Editor") / (Name + TEXT(".png")), true, false);
	}

	void RunCreator(UWorld* World, bool bQuit, int32 Tries = 0)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
		UEwigfelsCreatorSubsystem* Creator = LP ? LP->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr;
		if (!Creator || !PC->GetPawn() || World->GetTimeSeconds() < 5.f || (!Creator->IsOpen() && Tries < 20))
		{
			if (World && Tries < 60)
			{
				FTimerHandle Retry;
				TWeakObjectPtr<UWorld> WeakWorld(World);
				World->GetTimerManager().SetTimer(Retry, FTimerDelegate::CreateLambda([WeakWorld, bQuit, Tries]()
				{
					if (WeakWorld.IsValid()) { RunCreator(WeakWorld.Get(), bQuit, Tries + 1); }
				}), 1.f, false);
			}
			return;
		}
		UE_LOG(LogTemp, Display, TEXT("[Editor-Test] offen=%d gefuehrt=%d Bereiche=%d"), Creator->IsOpen(), Creator->IsGuided(), Creator->GetVisibleTabs().Num());
		TWeakObjectPtr<UEwigfelsCreatorSubsystem> Weak(Creator);
		TWeakObjectPtr<APlayerController> WeakPC(PC);
		FTimerManager& Timers = World->GetTimerManager();
		auto At = [&Timers](float Seconds, TFunction<void()> Fn)
		{
			FTimerHandle Handle;
			Timers.SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(Fn)), Seconds, false);
		};
		float T = 1.f;
		const int32 Steps = Creator->GetVisibleTabs().Num();
		for (int32 i = 0; i < Steps; ++i)
		{
			At(T, [Weak, i]()
			{
				if (Weak.IsValid()) { EditorShot(FString::Printf(TEXT("%d_Schritt"), i + 1)); }
			});
			At(T + 0.4f, [Weak]() { if (Weak.IsValid()) { Weak->StepTab(1, false); } });
			T += 1.6f;
		}
		At(T, [Weak]()
		{
			if (!Weak.IsValid()) { return; }
			const uint32 Before = Weak->GetRevision();
			Weak->SetTab(EEwigfelsCreatorTab::Outfit);
			Weak->Randomize();
			UE_LOG(LogTemp, Display, TEXT("[Editor-Test] Zufall: geaendert=%d rueckgaengig moeglich=%d"), Weak->GetRevision() != Before, Weak->CanUndo());
		});
		At(T + 1.2f, []() { EditorShot(TEXT("9_Zufall")); });
		At(T + 1.6f, [Weak]()
		{
			if (!Weak.IsValid()) { return; }
			Weak->Undo();
			UE_LOG(LogTemp, Display, TEXT("[Editor-Test] Wiederholen moeglich=%d"), Weak->CanRedo());
			Weak->Redo();
			Weak->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); });
			Weak->Confirm();
		});
		At(T + 3.f, [Weak, WeakPC]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Editor-Test] nach Fertig: offen=%d Meldung=%s"), Weak.IsValid() && Weak->IsOpen(),
				Weak.IsValid() ? *Weak->GetStatusText().ToString() : TEXT("-"));
			EditorShot(TEXT("10_im_Spiel"));
			const APawn* Pawn = WeakPC.IsValid() ? WeakPC->GetPawn() : nullptr;
			UEwigfelsAppearanceComponent* Look = Pawn ? Pawn->FindComponentByClass<UEwigfelsAppearanceComponent>() : nullptr;
			if (Weak.IsValid() && Look)
			{
				const bool bShop = Weak->Open(Look, TEXT("schneiderei"));
				UE_LOG(LogTemp, Display, TEXT("[Editor-Test] Laden offen=%d Bereiche=%d"), bShop, Weak->GetVisibleTabs().Num());
			}
		});
		At(T + 4.5f, []() { EditorShot(TEXT("11_Laden")); });
		At(T + 5.f, [Weak]() { if (Weak.IsValid()) { Weak->Cancel(); UE_LOG(LogTemp, Display, TEXT("[Editor-Test] Laden abgebrochen: offen=%d"), Weak->IsOpen()); } });
		At(T + 6.f, [bQuit]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Editor-Test] fertig"));
			if (bQuit) { FPlatformMisc::RequestExit(false); }
		});
	}

	FAutoConsoleCommandWithWorldAndArgs GTestCreator(
		TEXT("Ewigfels.Test.Editor"),
		TEXT("Charakter-Editor durchgehen, Bilder nach Saved/Screenshots/Editor (Argument quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunCreator(World, Args.Contains(TEXT("quit")));
		}));
}

#endif
