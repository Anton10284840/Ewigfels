// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// "Ewigfels.Test.Mission M101 [quit]": springt durch alle Etappen einer Mission, je zwei Bilder nach
// Saved/Screenshots/Mission und Bilder pro Sekunde ins Log unter "[Mission-Test]". Nur Entwicklungs-Builds.

#include "Character/EwigfelsCharacter.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsMissionDirector.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING

namespace
{
	struct FMissionTour
	{
		TWeakObjectPtr<UWorld> World;
		FName Quest;
		TArray<FName> Stages;
		FTimerHandle Timer;
		int32 Second = 0;
		uint64 Frame = 0;
		bool bQuit = false;
	};

	constexpr int32 TourStageSeconds = 18;

	void StepTour(const TSharedRef<FMissionTour>& T)
	{
		UWorld* World = T->World.Get();
		AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(World);
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		const AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!Director || !Hero || World->GetTimeSeconds() < 6.f)
		{
			return;
		}
		if (UEwigfelsCreatorSubsystem* Creator = PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr; Creator && Creator->IsOpen())
		{
			Creator->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); });
			Creator->Confirm();
			return;
		}
		const int32 Index = T->Second / TourStageSeconds;
		const int32 Beat = T->Second % TourStageSeconds;
		++T->Second;
		if (!T->Stages.IsValidIndex(Index))
		{
			UE_LOG(LogTemp, Display, TEXT("[Mission-Test] fertig: %d Etappen"), T->Stages.Num());
			World->GetTimerManager().ClearTimer(T->Timer);
			if (T->bQuit) { FPlatformMisc::RequestExit(false); }
			return;
		}
		const FName Stage = T->Stages[Index];
		if (Beat == 0)
		{
			const bool bOk = Director->StartMission(T->Quest, Stage);
			UE_LOG(LogTemp, Display, TEXT("[Mission-Test] Etappe %s gestartet=%d"), *Stage.ToString(), bOk);
		}
		else if (Beat == 7 && FParse::Param(FCommandLine::Get(), TEXT("MessGpu")))
		{
			GEngine->Exec(World, TEXT("ProfileGPU")); // Aufstellung landet im Log
		}
		else if (Beat == 9)
		{
			T->Frame = GFrameCounter;
			if (FParse::Param(FCommandLine::Get(), TEXT("MessGpu"))) { GEngine->Exec(World, TEXT("csvprofile frames=100")); }
		}
		else if (Beat == 14)
		{
			UE_LOG(LogTemp, Display, TEXT("[Mission-Test] %s: %.0f Bilder/s, Figur bei %s"), *Stage.ToString(), (GFrameCounter - T->Frame) / 5.0, *Hero->GetActorLocation().ToCompactString());
		}
		if (Beat == 8 || Beat == 16)
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/Mission/%s_%d.png"), *Stage.ToString(), Beat), true, false);
		}
	}

	FAutoConsoleCommandWithWorldAndArgs GMissionTour(TEXT("Ewigfels.Test.Mission"), TEXT("Alle Etappen einer Mission ansehen: <Quest> [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TSharedRef<FMissionTour> T = MakeShared<FMissionTour>();
			T->World = World;
			T->Quest = Args.Num() > 0 && Args[0] != TEXT("quit") ? FName(*Args[0]) : FName(TEXT("M101"));
			T->bQuit = Args.Contains(TEXT("quit"));
			if (const FEwigfelsMissionDef* Def = FEwigfelsMissionDef::Find(T->Quest))
			{
				Def->Stages.GenerateKeyArray(T->Stages);
			}
			if (World)
			{
				World->GetTimerManager().SetTimer(T->Timer, FTimerDelegate::CreateLambda([T]() { StepTour(T); }), 1.f, true);
			}
		}));
}

#endif
