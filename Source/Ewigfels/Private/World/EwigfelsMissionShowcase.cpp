// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// "Ewigfels.Test.Mission M101 [quit]": springt durch alle Etappen einer Mission, je zwei Bilder nach
// Saved/Screenshots/Mission und Bilder pro Sekunde ins Log unter "[Mission-Test]". Nur Entwicklungs-Builds.

#include "Character/EwigfelsCharacter.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsMissionDirector.h"
#include "World/EwigfelsStoryNPC.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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
		if (Beat == 9) { PC->SetControlRotation(PC->GetControlRotation() + FRotator(0.f, 180.f, 0.f)); } // zweites Bild: Blick zurück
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

	// Läuft den Weg einer Begleitfigur ab (Lios Weg zum Tor) und meldet, ob jemand hängen bleibt
	struct FMissionWalk
	{
		TWeakObjectPtr<UWorld> World;
		TArray<FVector> Way;
		FTimerHandle Timer;
		FVector Last = FVector::ZeroVector;
		float Start = -1.f;
		float Report = 0.f;
		int32 Next = 0;
		int32 Stuck = 0;
		bool bQuit = false;
	};

	void StepWalk(const TSharedRef<FMissionWalk>& W)
	{
		UWorld* World = W->World.Get();
		AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(World);
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Hero = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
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
		if (W->Start < 0.f)
		{
			Director->StartMission(TEXT("M101"), TEXT("s4_tor"));
			W->Start = World->GetTimeSeconds();
			return;
		}
		const float Time = World->GetTimeSeconds() - W->Start;
		if (Time < 8.f)
		{
			return; // Einblendung abwarten
		}
		const FVector At = Hero->GetActorLocation();
		if (W->Way.IsValidIndex(W->Next))
		{
			const FVector To = (W->Way[W->Next] - At) * FVector(1.f, 1.f, 0.f);
			if (To.Size() < 90.f) { ++W->Next; }
			PC->SetControlRotation(To.Rotation());
			Hero->AddMovementInput(To.GetSafeNormal());
		}
		if (Time < W->Report)
		{
			return;
		}
		W->Report = Time + 2.f;
		W->Stuck += W->Way.IsValidIndex(W->Next) && FVector::Dist2D(At, W->Last) < 60.f;
		W->Last = At;
		FVector Lio = FVector::ZeroVector;
		for (TActorIterator<AEwigfelsStoryNPC> It(World); It; ++It)
		{
			Lio = It->GetNpcId() == TEXT("Lio") ? It->GetActorLocation() : Lio;
		}
		// Was steht vor Figur und Lio im Weg?
		for (const FVector& From : { At, Lio })
		{
			FHitResult Hit;
			const FVector To = From + (W->Way.Last() - From).GetSafeNormal2D() * 80.f;
			FCollisionQueryParams Params(NAME_None, false, Hero);
			for (TActorIterator<AEwigfelsStoryNPC> It(World); It; ++It) { Params.AddIgnoredActor(*It); }
			if (World->SweepSingleByChannel(Hit, From, To, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(34.f, 60.f), Params))
			{
				UE_LOG(LogTemp, Display, TEXT("[Mission-Weg] im Weg: %s %s bei %s"), *GetNameSafe(Hit.GetActor()), *GetNameSafe(Hit.GetComponent()), *Hit.ImpactPoint.ToCompactString());
			}
		}
		UE_LOG(LogTemp, Display, TEXT("[Mission-Weg] %.0f s: Punkt %d von %d, Figur %s, Lio %s, hängt %d, Etappe %s"), Time, W->Next, W->Way.Num(), *At.ToCompactString(), *Lio.ToCompactString(), W->Stuck, *Director->GetStageId().ToString());
		if (Time > 100.f)
		{
			World->GetTimerManager().ClearTimer(W->Timer);
			if (W->bQuit) { FPlatformMisc::RequestExit(false); }
		}
	}

	FAutoConsoleCommandWithWorldAndArgs GMissionWalk(TEXT("Ewigfels.Test.Weg"), TEXT("Mission 1: Waldweg bis zum Tor ablaufen [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const FEwigfelsMissionDef* Def = FEwigfelsMissionDef::Find(TEXT("M101"));
			if (!World || !Def)
			{
				return;
			}
			TSharedRef<FMissionWalk> W = MakeShared<FMissionWalk>();
			W->World = World;
			W->bQuit = Args.Contains(TEXT("quit"));
			for (const FEwigfelsMissionNpc& Npc : Def->Npcs)
			{
				if (Npc.Path.Num() > 0) { W->Way = Npc.Path; }
			}
			World->GetTimerManager().SetTimer(W->Timer, FTimerDelegate::CreateLambda([W]() { StepWalk(W); }), 0.005f, true);
		}));
}

#endif
