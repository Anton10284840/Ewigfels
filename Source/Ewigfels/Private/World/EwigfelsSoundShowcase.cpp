// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// "Ewigfels.Test.Klang [quit]": spielt alle Geräusche nacheinander und nimmt sie auf (Saved/Klang_Probe/Hoerprobe.wav).

#include "Ewigfels.h"
#include "World/EwigfelsSky.h"
#include "World/EwigfelsSound.h"
#include "AudioMixerBlueprintLibrary.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "TimerManager.h"

namespace
{
	struct FCue
	{
		float At;
		const TCHAR* Id;
	};

	/** Himmel und Klänge der Probe. "@regen" = Wetter, "#22" = Uhrzeit, "!" = Blitz. */
	const FCue Cues[] = {
		{ 4.f, TEXT("Glut_Los") }, { 4.6f, TEXT("Glut_Ein") }, { 6.f, TEXT("Firn_Los") }, { 6.6f, TEXT("Firn_Ein") }, { 8.f, TEXT("Strom_Los") }, { 8.4f, TEXT("Strom_Ein") },
		{ 10.f, TEXT("Hall_Los") }, { 10.6f, TEXT("Hall_Ein") }, { 12.f, TEXT("Grund_Los") }, { 12.7f, TEXT("Grund_Ein") }, { 14.5f, TEXT("Quell_Los") }, { 15.2f, TEXT("Quell_Ein") },
		{ 16.8f, TEXT("Wachs_Los") }, { 17.5f, TEXT("Wachs_Ein") }, { 19.f, TEXT("Urton_Los") }, { 20.f, TEXT("Urton_Ein") },
		{ 22.5f, TEXT("Treffer") }, { 23.f, TEXT("Treffer") }, { 23.5f, TEXT("Block") }, { 24.3f, TEXT("Parade") }, { 26.f, TEXT("Bruch") }, { 27.5f, TEXT("Tod") }, { 29.f, TEXT("HeldTreffer") },
		{ 30.f, TEXT("SchrittStein") }, { 30.4f, TEXT("SchrittStein") }, { 30.8f, TEXT("SchrittStein") }, { 31.2f, TEXT("SchrittStein") },
		{ 31.8f, TEXT("SchrittGras") }, { 32.2f, TEXT("SchrittGras") }, { 32.6f, TEXT("SchrittGras") }, { 33.f, TEXT("SchrittGras") },
		{ 33.6f, TEXT("SchrittHolz") }, { 34.f, TEXT("SchrittHolz") }, { 34.4f, TEXT("SchrittHolz") }, { 34.8f, TEXT("SchrittHolz") },
		{ 35.5f, TEXT("AuftragNeu") }, { 37.5f, TEXT("AuftragFertig") }, { 39.5f, TEXT("@gewitter") }, { 44.f, TEXT("!") }, { 52.f, TEXT("@klar") }, { 52.1f, TEXT("#23") }, { 60.f, TEXT("ENDE") } };

	void PlayCue(UWorld* World, const FString& Id, bool bQuit)
	{
		AEwigfelsSky* Sky = AEwigfelsSky::Find(World);
		const APlayerController* PC = World->GetFirstPlayerController();
		if (Id == TEXT("ENDE"))
		{
			UAudioMixerBlueprintLibrary::StopRecordingOutput(World, EAudioRecordingExportType::WavFile, TEXT("Hoerprobe"),
				FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Klang_Probe")));
			UE_LOG(LogEwigfels, Display, TEXT("[Klang-Test] fertig"));
			if (bQuit)
			{
				FTimerHandle Handle;
				World->GetTimerManager().SetTimer(Handle, []() { FPlatformMisc::RequestExit(false); }, 4.f, false);
			}
		}
		else if (Id.StartsWith(TEXT("@")) && Sky) { Sky->SetWeather(FName(*Id.RightChop(1)), true); }
		else if (Id.StartsWith(TEXT("#")) && Sky) { Sky->SetHour(FCString::Atof(*Id.RightChop(1))); }
		else if (Id == TEXT("!")) { World->GetSubsystem<UEwigfelsSoundSubsystem>()->Thunder(); }
		else if (const APawn* Pawn = PC ? PC->GetPawn() : nullptr)
		{
			UEwigfelsSoundSubsystem::PlayAt(World, FName(*Id), Pawn->GetActorLocation() + Pawn->GetActorForwardVector() * 300.f);
		}
	}

	FAutoConsoleCommandWithWorldAndArgs GSoundTest(TEXT("Ewigfels.Test.Klang"), TEXT("Alle Geräusche nacheinander aufnehmen (Argument quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (!World || !World->GetSubsystem<UEwigfelsSoundSubsystem>())
			{
				return;
			}
			FApp::SetUnfocusedVolumeMultiplier(1.f);
			const bool bQuit = Args.Contains(TEXT("quit"));
			constexpr float Lead = 8.f; // Texturen und Klänge laden lassen
			FTimerHandle Start;
			World->GetTimerManager().SetTimer(Start, FTimerDelegate::CreateLambda([World]() { UAudioMixerBlueprintLibrary::StartRecordingOutput(World, 60.f); }), Lead, false);
			for (const FCue& Cue : Cues)
			{
				FTimerHandle Handle;
				World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([World, Id = FString(Cue.Id), bQuit]() { PlayCue(World, Id, bQuit); }), Lead + Cue.At, false);
			}
		}));
}
