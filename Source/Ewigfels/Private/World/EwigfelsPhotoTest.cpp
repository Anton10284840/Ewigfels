// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "CoreMinimal.h"
#include "AI/EwigfelsEnemy.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
	/** Bilder von festen Standorten, z. B. um ein neues Gebäude von allen Seiten zu prüfen. */
	FAutoConsoleCommandWithWorldAndArgs GPhotoTest(TEXT("Ewigfels.Test.Bilder"), TEXT("Freie Kamera, Bilder nach Saved/Screenshots/Bilder: je Bild x/y/z/zielx/ziely/zielz/bildwinkel, davor !Befehl_mit_Unterstrich, Kreatur stellen: Id@x/y/z/blickrichtung [quit]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<TArray<double>> Views;
			TMap<int32, FString> Commands; // vor diesem Bild ausführen
			for (const FString& Arg : Args)
			{
				if (Arg.StartsWith(TEXT("!"))) { Commands.Add(Views.Num(), Arg.Mid(1).Replace(TEXT("_"), TEXT(" "))); }
				FString Id, Spot;
				if (Arg.Split(TEXT("@"), &Id, &Spot))
				{
					TArray<FString> At;
					Spot.ParseIntoArray(At, TEXT("/"));
					if (At.Num() == 4)
					{
						const FTransform TM(FRotator(0.f, FCString::Atof(*At[3]), 0.f), FVector(FCString::Atod(*At[0]), FCString::Atod(*At[1]), FCString::Atod(*At[2])));
						AEwigfelsEnemy* Enemy = World->SpawnActorDeferred<AEwigfelsEnemy>(AEwigfelsEnemy::StaticClass(), TM, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
						Enemy->SetCreatureId(*Id);
						UGameplayStatics::FinishSpawningActor(Enemy, TM);
						if (AController* Mind = Enemy->GetController()) { Mind->SetActorTickEnabled(false); } // steht still
					}
				}
				TArray<FString> Parts;
				if (Arg.ParseIntoArray(Parts, TEXT("/")) == 7)
				{
					TArray<double>& View = Views.AddDefaulted_GetRef();
					for (const FString& Part : Parts) { View.Add(FCString::Atod(*Part)); }
				}
			}
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([World = TWeakObjectPtr<UWorld>(World), Views, Commands, bQuit = Args.Contains(TEXT("quit")), Camera = TWeakObjectPtr<ACameraActor>(), Wait = 14.f, Step = 0](float Dt) mutable
			{
				APlayerController* PC = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
				if (!PC) { return false; }
				if ((Wait -= Dt) > 0.f) { return true; }
				const int32 Index = Step / 2;
				if (!Views.IsValidIndex(Index))
				{
					if (bQuit) { FPlatformMisc::RequestExit(false); }
					return false;
				}
				if (Step++ % 2 == 0)
				{
					if (const FString* Command = Commands.Find(Index)) { PC->ConsoleCommand(*Command); }
					const TArray<double>& V = Views[Index];
					const FVector From(V[0], V[1], V[2]);
					if (!Camera.IsValid()) { Camera = World->SpawnActor<ACameraActor>(); }
					Camera->SetActorLocationAndRotation(From, (FVector(V[3], V[4], V[5]) - From).Rotation());
					Camera->GetCameraComponent()->SetFieldOfView(static_cast<float>(V[6]));
					Camera->GetCameraComponent()->bConstrainAspectRatio = false;
					PC->SetViewTarget(Camera.Get());
					if (PC->GetHUD()) { PC->GetHUD()->bShowHUD = false; }
					Wait = 5.f; // Texturen und Licht nachladen lassen
				}
				else
				{
					FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Bilder") / FString::Printf(TEXT("%02d.png"), Index), false, false);
					Wait = 0.5f;
				}
				return true;
			}));
		}));
}
