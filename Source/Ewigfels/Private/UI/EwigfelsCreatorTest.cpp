// Copyright Ewigfels. Alle Rechte vorbehalten.

// Test-Befehl "Ewigfels.Test.Editor [quit]": geht den Charakter-Editor Schritt für Schritt durch (geführte Erstellung),
// würfelt eine Figur, nimmt zurück, übernimmt und öffnet danach den Schneider-Laden. Bilder nach
// Saved/Screenshots/Editor, Ergebnis im Log unter "[Editor-Test]". Nur Entwicklungs-Builds.

#include "UI/EwigfelsCharacterCreator.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Appearance/EwigfelsAppearanceSubsystem.h"
#include "Character/EwigfelsCharacter.h"
#include "Engine/GameInstance.h"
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

	// Jedes Katalogteil einmal anziehen: Köpfe und Frisuren nah (vorn und seitlich), Kleidung ganz (vorn und hinten)
	struct FCatalogShot { FName Category; FName Slot; FName Id; float Yaw; FColor Skin; bool bSkin; };

	void RunCatalog(UWorld* World, bool bQuit, FString Filter, int32 Tries = 0)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
		UEwigfelsCreatorSubsystem* Creator = LP ? LP->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr;
		if (!Creator || !Creator->IsOpen() || World->GetTimeSeconds() < 5.f)
		{
			if (World && Tries < 60)
			{
				FTimerHandle Retry;
				TWeakObjectPtr<UWorld> WeakWorld(World);
				World->GetTimerManager().SetTimer(Retry, FTimerDelegate::CreateLambda([WeakWorld, bQuit, Filter, Tries]()
				{
					if (WeakWorld.IsValid()) { RunCatalog(WeakWorld.Get(), bQuit, Filter, Tries + 1); }
				}), 1.f, false);
			}
			return;
		}
		const UEwigfelsAppearanceSubsystem* Sub = World->GetGameInstance()->GetSubsystem<UEwigfelsAppearanceSubsystem>();
		TArray<FString> Parts;
		Filter.ParseIntoArray(Parts, TEXT("+"));
		TArray<FCatalogShot> Shots;
		auto AddAll = [&Shots, Sub, &Parts](FName Category, float SecondYaw)
		{
			for (const FEwigfelsLookOption& O : Sub->GetCatalog().GetOptions(Category))
			{
				if (Parts.Num() && !Parts.ContainsByPredicate([&O](const FString& Part) { return O.Id.ToString().Contains(Part); })) { continue; }
				Shots.Add({ Category, O.Slot, O.Id, 0.f, O.Tint, O.bHasTint });
				if (SecondYaw != 0.f) { Shots.Add({ Category, O.Slot, O.Id, SecondYaw, O.Tint, O.bHasTint }); }
			}
		};
		AddAll(TEXT("face"), 0.f);
		AddAll(TEXT("hair"), 125.f);
		AddAll(TEXT("beard"), 0.f);
		AddAll(TEXT("brows"), 0.f);
		AddAll(TEXT("outfit"), 160.f);
		const FEwigfelsAppearance Start = Sub->GetCatalog().Defaults;
		Creator->Edit([&Start](FEwigfelsAppearance& Look) { Look = Start; }); // immer vom selben Aussehen aus
		TWeakObjectPtr<UEwigfelsCreatorSubsystem> Weak(Creator);
		float T = 0.5f;
		for (const FCatalogShot& Shot : Shots)
		{
			FTimerHandle Set, Take;
			World->GetTimerManager().SetTimer(Set, FTimerDelegate::CreateLambda([Weak, Shot]()
			{
				if (!Weak.IsValid()) { return; }
				const bool bOutfit = !Shot.Slot.IsNone();
				Weak->SetTab(bOutfit ? EEwigfelsCreatorTab::Outfit : EEwigfelsCreatorTab::Hair);
				Weak->Orbit(Shot.Yaw, 0.f);
				Weak->Edit([&Shot, bOutfit](FEwigfelsAppearance& Look)
				{
					if (bOutfit) { Look.FindOrAddPiece(Shot.Slot).Item = Shot.Id; }
					else if (Shot.Category == TEXT("face")) { Look.FaceA = Look.FaceB = Shot.Id; if (Shot.bSkin) { Look.SkinColor = Shot.Skin; } }
					else if (Shot.Category == TEXT("beard")) { Look.Beard = Shot.Id; }
					else if (Shot.Category == TEXT("brows")) { Look.Beard = TEXT("bart_keiner"); Look.Brows = Shot.Id; }
					else { Look.HairStyle = Shot.Id; }
				});
			}), T, false);
			World->GetTimerManager().SetTimer(Take, FTimerDelegate::CreateLambda([Shot]()
			{
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Katalog") / (Shot.Id.ToString() + (Shot.Yaw != 0.f ? TEXT("_b") : TEXT("_a")) + TEXT(".png")), false, false);
			}), T + 1.1f, false);
			FTimerHandle Back;
			World->GetTimerManager().SetTimer(Back, FTimerDelegate::CreateLambda([Weak, Shot]() { if (Weak.IsValid()) { Weak->Orbit(-Shot.Yaw, 0.f); } }), T + 1.3f, false);
			T += 1.4f;
		}
		FTimerHandle End;
		World->GetTimerManager().SetTimer(End, FTimerDelegate::CreateLambda([bQuit]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Katalog-Test] fertig"));
			if (bQuit) { FPlatformMisc::RequestExit(false); }
		}), T + 1.f, false);
	}

	FAutoConsoleCommandWithWorldAndArgs GTestCatalog(
		TEXT("Ewigfels.Test.Katalog"),
		TEXT("Jedes Teil des Aussehen-Katalogs anziehen, Bilder nach Saved/Screenshots/Katalog (Argumente: quit, nur=<Teil der Id>+<Teil der Id>)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			FString Filter;
			for (const FString& A : Args) { if (A.StartsWith(TEXT("nur="))) { Filter = A.Mid(4); } }
			RunCatalog(World, Args.Contains(TEXT("quit")), Filter);
		}));

	FAutoConsoleCommandWithWorldAndArgs GTestCreator(
		TEXT("Ewigfels.Test.Editor"),
		TEXT("Charakter-Editor durchgehen, Bilder nach Saved/Screenshots/Editor (Argument quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunCreator(World, Args.Contains(TEXT("quit")));
		}));
}

#endif
