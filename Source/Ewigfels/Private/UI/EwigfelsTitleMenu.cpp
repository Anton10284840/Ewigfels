// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "UI/EwigfelsTitleMenu.h"
#include "Settings/EwigfelsSettings.h"
#include "Framework/Application/SlateApplication.h"
#include "Character/EwigfelsInputSetup.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "SEwigfelsTitleWidget.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Containers/Ticker.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "EngineUtils.h"
#include "Ewigfels.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Save/EwigfelsSaveSubsystem.h"
#include "Settings/EwigfelsPreloadSubsystem.h"
#include "TimerManager.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "UnrealClient.h"
#include "World/EwigfelsTestArena.h"

#define LOCTEXT_NAMESPACE "EwigfelsTitle"

namespace
{
	// Kamerafahrt über den See, Blick hinauf zum Schlossberg (cm)
	const FVector TitleFrom(1500.f, -42500.f, -3700.f);
	const FVector TitleTo(-1500.f, -39000.f, -3450.f);
	const FVector TitleLook(-10500.f, -3000.f, 8600.f); // Schloss rechts der Mitte, links steht das Menü
	constexpr float TitleFov = 78.f;
	const FName PracticeBlock(TEXT("Uebungshof"));
	const FName TitleBlock(TEXT("Startbildschirm"));
}

void UEwigfelsTitleMenuSubsystem::Deinitialize()
{
	Close();
	Super::Deinitialize();
}

APlayerController* UEwigfelsTitleMenuSubsystem::GetPC() const
{
	const ULocalPlayer* LP = GetLocalPlayer();
	return LP ? LP->GetPlayerController(LP->GetWorld()) : nullptr;
}

UEwigfelsSaveSubsystem* UEwigfelsTitleMenuSubsystem::GetSave() const
{
	const UGameInstance* GI = GetLocalPlayer() ? GetLocalPlayer()->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UEwigfelsSaveSubsystem>() : nullptr;
}

UWorld* UEwigfelsTitleMenuSubsystem::GetTickableGameObjectWorld() const
{
	return GetLocalPlayer() ? GetLocalPlayer()->GetWorld() : nullptr;
}

bool UEwigfelsTitleMenuSubsystem::WantsTitle() const
{
	const UWorld* World = GetTickableGameObjectWorld();
	const TCHAR* Cmd = FCommandLine::Get();
	return !bShown && !GIsEditor && World && World->GetNetMode() == NM_Standalone
		&& !FParse::Param(Cmd, TEXT("NoTitle")) && !FParse::Param(Cmd, TEXT("NoStory")) && !FParse::Param(Cmd, TEXT("NewGame"))
		&& !FCString::Stristr(Cmd, TEXT("ExecCmds="));
}

bool UEwigfelsTitleMenuSubsystem::IsHoldingStory() const
{
	return (IsOpen() && !bPause) || WantsTitle();
}

// ---------------------------------------------------------------------------
// Öffnen / Schließen

bool UEwigfelsTitleMenuSubsystem::OpenAtStart(UEwigfelsAppearanceComponent* InTarget, bool bForce)
{
	APlayerController* PC = GetPC();
	if (IsOpen() || !InTarget || !PC || (!bForce && !WantsTitle()))
	{
		return false;
	}
	bShown = true;
	bPause = false;
	Choice = EEwigfelsTitleChoice::None;
	Target = InTarget;
	Clock = 0.f;
	InTarget->Server_SetAtMirror(true, NAME_None); // solange unverwundbar
	SetArenaPaused(true);
	if (UEwigfelsSaveSubsystem* Save = GetSave())
	{
		Save->BlockAutosave(TitleBlock); // sonst verdrängt der leere Stand hinter dem Menü die echten
	}

	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Camera = PC->GetWorld()->SpawnActor<ACameraActor>(TitleFrom, (TitleLook - TitleFrom).Rotation(), Params);
	if (Camera)
	{
		Camera->GetCameraComponent()->SetFieldOfView(TitleFov);
		Camera->GetCameraComponent()->bConstrainAspectRatio = false;
	}
	ShowWidget();
	PC->ClientSetCameraFade(true, FColor::Black, FVector2D(1.f, 0.f), 1.5f);
	UE_LOG(LogEwigfels, Log, TEXT("Startbildschirm offen"));
	return true;
}

bool UEwigfelsTitleMenuSubsystem::OpenPause()
{
	APlayerController* PC = GetPC();
	const AEwigfelsCharacter* Character = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
	const UEwigfelsCreatorSubsystem* Creator = GetLocalPlayer() ? GetLocalPlayer()->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr;
	if (IsOpen() || !Character || Character->IsGameplayInputBlocked() || (Creator && Creator->IsOpen()))
	{
		return false;
	}
	bPause = true;
	ShowWidget();
	if (PC->GetWorld()->GetNetMode() == NM_Standalone)
	{
		PC->SetPause(true);
	}
	return true;
}

void UEwigfelsTitleMenuSubsystem::ShowWidget()
{
	APlayerController* PC = GetPC();
	ULocalPlayer* LP = GetLocalPlayer();
	if (!PC || !LP || !LP->ViewportClient)
	{
		return;
	}
	if (AEwigfelsCharacter* Character = Cast<AEwigfelsCharacter>(PC->GetPawn()))
	{
		Character->SetGameplayInputBlocked(true);
		if (!bPause)
		{
			Character->SetActorHiddenInGame(true);
		}
	}
	if (PC->GetHUD())
	{
		PC->GetHUD()->bShowHUD = false;
	}
	Widget = SNew(SEwigfelsTitleWidget).Menu(this);
	WidgetContainer = Widget;
	LP->ViewportClient->AddViewportWidgetForPlayer(LP, Widget.ToSharedRef(), 60);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Widget);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(true);
}

void UEwigfelsTitleMenuSubsystem::Close()
{
	if (!IsOpen())
	{
		return;
	}
	ULocalPlayer* LP = GetLocalPlayer();
	if (LP && LP->ViewportClient)
	{
		LP->ViewportClient->RemoveViewportWidgetForPlayer(LP, Widget.ToSharedRef());
	}
	Widget.Reset();
	WidgetContainer.Reset();
	if (APlayerController* PC = GetPC())
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
		if (PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = true;
		}
		if (AEwigfelsCharacter* Character = Cast<AEwigfelsCharacter>(PC->GetPawn()))
		{
			Character->SetGameplayInputBlocked(false);
			if (!bPause)
			{
				Character->SetActorHiddenInGame(false);
			}
		}
		if (bPause)
		{
			PC->SetPause(false);
		}
		else if (PC->GetPawn())
		{
			PC->SetViewTarget(PC->GetPawn());
			PC->ClientSetCameraFade(true, FColor::Black, FVector2D(1.f, 0.f), 0.8f);
		}
	}
	if (!bPause)
	{
		if (UEwigfelsAppearanceComponent* T = Target.Get())
		{
			T->Server_SetAtMirror(false, NAME_None);
		}
		SetArenaPaused(false);
		if (UEwigfelsSaveSubsystem* Save = GetSave())
		{
			Save->UnblockAutosave(TitleBlock);
		}
	}
	if (IsValid(Camera))
	{
		Camera->Destroy();
	}
	Camera = nullptr;
	bPause = false;
}

void UEwigfelsTitleMenuSubsystem::SetArenaPaused(bool bPaused) const
{
	if (UWorld* World = GetTickableGameObjectWorld())
	{
		for (TActorIterator<AEwigfelsTestArena> It(World); It; ++It)
		{
			It->SetPaused(bPaused);
		}
	}
}

void UEwigfelsTitleMenuSubsystem::Tick(float DeltaTime)
{
	APlayerController* PC = GetPC();
	if (!Camera || !PC)
	{
		return;
	}
	if (PC->GetViewTarget() != Camera)
	{
		PC->SetViewTarget(Camera); // Spielstart setzt die Figur als Ziel
	}
	Clock += DeltaTime;
	const float Alpha = 0.5f - 0.5f * FMath::Cos(Clock * PI / 45.f); // hin und zurück in 90 s
	const FVector Location = FMath::Lerp(TitleFrom, TitleTo, Alpha);
	Camera->SetActorLocationAndRotation(Location, (TitleLook - Location).Rotation());
}

// ---------------------------------------------------------------------------
// Auswahl

FText UEwigfelsTitleMenuSubsystem::GetContinueInfo() const
{
	const UEwigfelsSaveSubsystem* Save = GetSave();
	const TArray<FEwigfelsSlotInfo> Slots = Save ? Save->GetSlots() : TArray<FEwigfelsSlotInfo>(); // neueste zuerst
	return Slots.Num() ? FText::FromString(Slots[0].DisplayName) : FText::GetEmpty();
}

float UEwigfelsTitleMenuSubsystem::GetLoadProgress() const
{
	const UGameInstance* GI = GetLocalPlayer() ? GetLocalPlayer()->GetGameInstance() : nullptr;
	const UEwigfelsPreloadSubsystem* Preload = GI ? GI->GetSubsystem<UEwigfelsPreloadSubsystem>() : nullptr;
	return Preload ? Preload->GetProgress() : 1.f;
}

void UEwigfelsTitleMenuSubsystem::OpenCreator()
{
	UEwigfelsCreatorSubsystem* Creator = GetLocalPlayer() ? GetLocalPlayer()->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr;
	if (Creator && Target.IsValid() && !Target->IsCreated())
	{
		Creator->Open(Target.Get(), NAME_None);
	}
}

void UEwigfelsTitleMenuSubsystem::ContinueGame()
{
	UEwigfelsSaveSubsystem* Save = GetSave();
	const TArray<FEwigfelsSlotInfo> Slots = Save ? Save->GetSlots() : TArray<FEwigfelsSlotInfo>();
	Choice = EEwigfelsTitleChoice::Continue;
	Close();
	for (const FEwigfelsSlotInfo& Slot : Slots) // kaputte Stände überspringen
	{
		if (Save->LoadFromSlot(Slot.SlotName))
		{
			break;
		}
	}
	if (!Save || !Save->IsLoadPending()) // sonst wechselt gerade die Karte, diese Figur verschwindet gleich
	{
		OpenCreator(); // nur, falls der Stand keine fertige Figur hat
	}
}

void UEwigfelsTitleMenuSubsystem::NewGame()
{
	Choice = EEwigfelsTitleChoice::NewGame;
	if (UEwigfelsSaveSubsystem* Save = GetSave())
	{
		Save->UnblockAutosave(PracticeBlock);
		Save->StartNewGame();
	}
	Close();
	OpenCreator();
}

void UEwigfelsTitleMenuSubsystem::Practice()
{
	Choice = EEwigfelsTitleChoice::Practice;
	if (UEwigfelsSaveSubsystem* Save = GetSave())
	{
		Save->StartNewGame(false);
		Save->BlockAutosave(PracticeBlock); // Üben überschreibt keinen Spielstand
	}
	if (UEwigfelsInventorySubsystem* Bag = GetLocalPlayer()->GetGameInstance()->GetSubsystem<UEwigfelsInventorySubsystem>())
	{
		Bag->AddGold(80); // Taschengeld zum Ausprobieren der Läden
	}
	Close();
	if (AEwigfelsCharacter* Character = GetPC() ? Cast<AEwigfelsCharacter>(GetPC()->GetPawn()) : nullptr)
	{
		Character->SetHelpVisible(true); // in der Geschichte erklärt das Tutorial die Tasten
	}
	OpenCreator();
}

void UEwigfelsTitleMenuSubsystem::Resume()
{
	Close();
}

void UEwigfelsTitleMenuSubsystem::BackToTitle()
{
	UWorld* World = GetTickableGameObjectWorld();
	if (UEwigfelsSaveSubsystem* Save = GetSave())
	{
		Save->Autosave();
		Save->UnblockAutosave(PracticeBlock);
	}
	Close();
	bShown = false;
	if (World)
	{
		// Immer die Startkarte: Nur dort stimmen Titelbild und Spielbeginn
		UGameplayStatics::OpenLevel(World, FName(*FPackageName::ObjectPathToPackageName(UGameMapsSettings::GetGameDefaultMap())));
	}
}

void UEwigfelsTitleMenuSubsystem::QuitGame()
{
	if (bPause)
	{
		if (UEwigfelsSaveSubsystem* Save = GetSave())
		{
			Save->Autosave();
		}
	}
	// Speichern läuft nebenher, darum eine Sekunde Luft
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float) { FPlatformMisc::RequestExit(false); return false; }), bPause ? 1.f : 0.05f);
}

// ---------------------------------------------------------------------------
// Test

#if !UE_BUILD_SHIPPING
namespace
{
	void RunTitleTest(TWeakObjectPtr<UWorld> World, bool bQuit, int32 Step)
	{
		APlayerController* PC = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
		ULocalPlayer* LP = PC ? PC->GetLocalPlayer() : nullptr;
		UEwigfelsTitleMenuSubsystem* Menu = LP ? LP->GetSubsystem<UEwigfelsTitleMenuSubsystem>() : nullptr;
		UEwigfelsCreatorSubsystem* Creator = LP ? LP->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr;
		if (!Menu || !Creator)
		{
			return;
		}
		auto Shot = [](const TCHAR* Name) { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Titel") / Name, true, false); };
		float Wait = 1.f;
		switch (Step)
		{
		case 0:
			if (UEwigfelsAppearanceComponent* Look = PC->GetPawn() ? PC->GetPawn()->FindComponentByClass<UEwigfelsAppearanceComponent>() : nullptr)
			{
				if (Creator->IsOpen())
				{
					Creator->Close();
				}
				UE_LOG(LogEwigfels, Display, TEXT("[Titel-Test] offen=%d"), Menu->OpenAtStart(Look, true));
			}
			Wait = 12.f; // Texturen und Licht nachladen lassen
			break;
		case 1: Shot(TEXT("1_Titel.png")); break;
		case 2: if (Menu->GetWidget()) { Menu->GetWidget()->ShowSettings(true); } break;
		case 3: Shot(TEXT("2_Einstellungen.png")); break;
		case 4: if (Menu->GetWidget()) { Menu->GetWidget()->ShowPage(SEwigfelsTitleWidget::EPage::Controls); } break;
		case 5: Shot(TEXT("2a_Steuerung.png")); break;
		case 6: if (Menu->GetWidget()) { Menu->GetWidget()->ShowPage(SEwigfelsTitleWidget::EPage::Sound); } break;
		case 7: Shot(TEXT("2b_Ton.png")); break;
		case 8: if (Menu->GetWidget()) { Menu->GetWidget()->ShowPage(SEwigfelsTitleWidget::EPage::Graphics); } break;
		case 9: Shot(TEXT("2c_Grafik.png")); break;
		case 10: if (Menu->GetWidget()) { Menu->GetWidget()->ShowPage(SEwigfelsTitleWidget::EPage::Comfort); } break;
		case 11: Shot(TEXT("2d_Komfort.png")); break;
		case 12: if (Menu->GetWidget()) { Menu->GetWidget()->ShowPage(SEwigfelsTitleWidget::EPage::Difficulty); } break;
		case 13: Shot(TEXT("2e_Schwierigkeit.png")); break;
		case 14: if (Menu->GetWidget()) { Menu->GetWidget()->ShowPage(SEwigfelsTitleWidget::EPage::Keys); } break;
		case 15: Shot(TEXT("2f_Tasten.png")); break;
		case 16: // echte Tastendrücke: Zeile „Vorwärts“ wählen, dann K; danach zurück auf den alten Stand
		{
			UEwigfelsSettings* S = UEwigfelsSettings::Get();
			const TMap<FName, FKey> Old = S->Keys;
			for (const FKey& Key : { EKeys::Enter, EKeys::K })
			{
				const FKeyEvent Event(Key, FModifierKeysState(), 0, false, 0, 0);
				FSlateApplication::Get().ProcessKeyDownEvent(Event);
				FSlateApplication::Get().ProcessKeyUpEvent(Event);
			}
			UE_LOG(LogEwigfels, Display, TEXT("[Titel-Test] Vorwärts auf %s (soll K)"), *S->KeyFor(TEXT("Forward")).ToString());
			S->Keys = Old;
			UEwigfelsInputSetup::ReloadKeys();
			TGuardValue<int32> Vision(S->ColorVision, 2);
			TGuardValue<float> Strength(S->ColorVisionStrength, 1.f);
			S->ApplyColorVision();
			break;
		}
		case 17: Shot(TEXT("2g_Farben.png")); break;
		case 18: UEwigfelsSettings::Get()->ApplyColorVision(); Menu->Practice(); UE_LOG(LogEwigfels, Display, TEXT("[Titel-Test] Editor offen=%d"), Creator->IsOpen()); Wait = 4.f; break;
		case 19: Shot(TEXT("3_Editor.png")); break;
		default:
			UE_LOG(LogEwigfels, Display, TEXT("[Titel-Test] fertig"));
			if (bQuit)
			{
				FPlatformMisc::RequestExit(false);
			}
			return;
		}
		FTimerHandle Handle;
		World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([World, bQuit, Step]() { RunTitleTest(World, bQuit, Step + 1); }), Wait, false);
	}

	FAutoConsoleCommandWithWorldAndArgs GTestTitle(
		TEXT("Ewigfels.Test.Titel"),
		TEXT("Startbildschirm, Einstellungen und Editor zeigen, Bilder nach Saved/Screenshots/Titel (Argument quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const bool bQuit = Args.Contains(TEXT("quit"));
			FTimerHandle Handle;
			World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([W = TWeakObjectPtr<UWorld>(World), bQuit]() { RunTitleTest(W, bQuit, 0); }), 6.f, false);
		}));
}
#endif

#undef LOCTEXT_NAMESPACE
