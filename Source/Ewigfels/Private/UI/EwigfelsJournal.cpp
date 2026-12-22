// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "UI/EwigfelsJournal.h"
#include "Ewigfels.h"
#include "SEwigfelsJournalWidget.h"
#include "Character/EwigfelsCharacter.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "UI/EwigfelsSpellbookComponent.h"
#include "UI/EwigfelsTitleMenu.h"
#include "Async/ParallelFor.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Engine/LocalPlayer.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Containers/Ticker.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/Paths.h"
#include "TextureResource.h"
#include "UnrealClient.h"

// ---------------------------------------------------------------------------
// Rechnen und Zeichnen

const FLinearColor FEwigfelsMapMath::Paper(0.72f, 0.56f, 0.36f);

float FEwigfelsMapMath::Heading(const FVector& Direction)
{
	return FRotator::ClampAxis(FMath::RadiansToDegrees(FMath::Atan2(Direction.X, -Direction.Y)));
}

FVector2D FEwigfelsMapMath::ToMap(const FVector& World, const FVector2D& Center, float Extent)
{
	return FVector2D((World.X - Center.X) / Extent + 0.5, (World.Y - Center.Y) / Extent + 0.5);
}

FVector2D FEwigfelsMapMath::ToWorld(const FVector2D& Map, const FVector2D& Center, float Extent)
{
	return FVector2D((Map.X - 0.5) * Extent + Center.X, (Map.Y - 0.5) * Extent + Center.Y);
}

void FEwigfelsMapMath::Ink(const TArray<FColor>& Colors, const TArray<float>& Heights, int32 Size, TArray<FColor>& Out)
{
	Out.SetNumUninitialized(Size * Size);
	if (Colors.Num() < Size * Size || Heights.Num() < Size * Size)
	{
		return;
	}
	const FLinearColor Sepia(0.13f, 0.07f, 0.035f);
	ParallelFor(Size, [&](int32 Y)
	{
		auto H = [&](int32 PX, int32 PY) { return Heights[FMath::Clamp(PY, 0, Size - 1) * Size + FMath::Clamp(PX, 0, Size - 1)]; };
		for (int32 X = 0; X < Size; ++X)
		{
			const int32 I = Y * Size + X;
			const float Here = Heights[I];
			const float DX = H(X + 1, Y) - H(X - 1, Y);
			const float DY = H(X, Y + 1) - H(X, Y - 1);
			// Kante, wo es steil abfällt: Mauern, Dächer, Baumkronen
			const float Drop = FMath::Max(FMath::Max(Here - H(X + 1, Y), Here - H(X - 1, Y)), FMath::Max(Here - H(X, Y + 1), Here - H(X, Y - 1)));
			const float Line = FMath::Clamp((Drop - 70.f) / 200.f, 0.f, 1.f);
			// Licht von Nordwesten, wie auf alten Karten
			const float Shade = FMath::Clamp(1.f + (DX + DY) * 0.0016f, 0.62f, 1.22f);
			FLinearColor C = FLinearColor(Colors[I]);
			const float Lum = FMath::Max(C.GetLuminance(), 0.02f);
			// Farbton behalten, Helligkeit angleichen: sonst wären Dächer schwarz und Wege weiß
			C = C * (FMath::Pow(Lum, 0.4f) * 0.75f / Lum);
			C = FMath::Lerp(Paper, C * Paper * 1.9f, 0.62f) * Shade;
			if (Here < -20000.f) // darunter ist nichts: leeres Pergament
			{
				C = Paper;
			}
			C = FMath::Lerp(C, Sepia, Line * 0.95f);
			// Rand läuft unruhig ins Pergament aus
			const float U = (X + 0.5f) / Size * 2.f - 1.f, V = (Y + 0.5f) / Size * 2.f - 1.f;
			const float Rough = FMath::PerlinNoise2D(FVector2D(U * 7.f, V * 7.f)) * 0.06f + FMath::PerlinNoise2D(FVector2D(U * 31.f, V * 31.f)) * 0.02f;
			const float Edge = FMath::SmoothStep(0.84f, 0.97f, FMath::Max(FMath::Abs(U), FMath::Abs(V)) + Rough);
			const float Fiber = 1.f + FMath::PerlinNoise2D(FVector2D(X * 0.11f, Y * 0.31f)) * 0.04f;
			C = FMath::Lerp(C, Paper, Edge) * Fiber;
			C.A = 1.f;
			Out[I] = C.ToFColor(true);
		}
	});
}

// ---------------------------------------------------------------------------
// Öffnen und Schließen

APlayerController* UEwigfelsJournalSubsystem::GetPC() const
{
	const ULocalPlayer* LP = GetLocalPlayer();
	return LP ? LP->GetPlayerController(LP->GetWorld()) : nullptr;
}

void UEwigfelsJournalSubsystem::Deinitialize()
{
	Close();
	Super::Deinitialize();
}

bool UEwigfelsJournalSubsystem::Open(EPage Page)
{
	ULocalPlayer* LP = GetLocalPlayer();
	APlayerController* PC = GetPC();
	AEwigfelsCharacter* Character = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
	const UEwigfelsCreatorSubsystem* Creator = LP ? LP->GetSubsystem<UEwigfelsCreatorSubsystem>() : nullptr;
	const UEwigfelsTitleMenuSubsystem* Title = LP ? LP->GetSubsystem<UEwigfelsTitleMenuSubsystem>() : nullptr;
	if (IsOpen() || !Character || !LP->ViewportClient || Character->IsGameplayInputBlocked() || (Creator && Creator->IsOpen()) || (Title && Title->IsOpen())
		|| (Character->GetSpellbook() && Character->GetSpellbook()->IsOpen()))
	{
		return false;
	}
	DrawMap();
	Character->SetGameplayInputBlocked(true);
	if (PC->GetHUD())
	{
		PC->GetHUD()->bShowHUD = false;
	}
	Widget = SNew(SEwigfelsJournalWidget).Journal(this).Page(Page);
	LP->ViewportClient->AddViewportWidgetForPlayer(LP, Widget.ToSharedRef(), 55);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Widget);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(!Character->IsUsingGamepad());
	if (PC->GetWorld()->GetNetMode() == NM_Standalone)
	{
		PC->SetPause(true);
	}
	return true;
}

void UEwigfelsJournalSubsystem::Close()
{
	if (!Widget.IsValid())
	{
		return;
	}
	ULocalPlayer* LP = GetLocalPlayer();
	if (LP && LP->ViewportClient)
	{
		LP->ViewportClient->RemoveViewportWidgetForPlayer(LP, Widget.ToSharedRef());
	}
	Widget.Reset();
	if (APlayerController* PC = GetPC())
	{
		PC->SetPause(false);
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
		if (PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = true;
		}
		if (AEwigfelsCharacter* Character = Cast<AEwigfelsCharacter>(PC->GetPawn()))
		{
			Character->SetGameplayInputBlocked(false);
		}
	}
}

void UEwigfelsJournalSubsystem::CloseAndShowHelp()
{
	Close();
	const APlayerController* PC = GetPC();
	if (AEwigfelsCharacter* Character = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr)
	{
		Character->SetHelpVisible(!Character->IsHelpVisible());
	}
}

void UEwigfelsJournalSubsystem::ShowPage(EPage Page)
{
	if (Widget.IsValid())
	{
		Widget->ShowPage(Page);
	}
}

void UEwigfelsJournalSubsystem::SetPin(const FVector2D& World)
{
	const APlayerController* PC = GetPC();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}
	// Auf den Boden setzen, sonst schwebt der Wegpunkt über oder unter dem Ziel
	FVector Spot(World.X, World.Y, Pawn->GetActorLocation().Z);
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsPin), false, Pawn);
	if (Pawn->GetWorld()->LineTraceSingleByChannel(Hit, Spot + FVector(0.0, 0.0, 5000.0), Spot - FVector(0.0, 0.0, 5000.0), ECC_Visibility, Params))
	{
		Spot.Z = Hit.ImpactPoint.Z;
	}
	Pin = Spot + FVector(0.0, 0.0, 120.0);
}

// ---------------------------------------------------------------------------
// Karte aufnehmen

void UEwigfelsJournalSubsystem::DrawMap()
{
	constexpr int32 Size = 1024;
	const APlayerController* PC = GetPC();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}
	const FVector Here = Pawn->GetActorLocation();
	MapCenter = FVector2D(Here);
	constexpr float Above = 9000.f;

	ASceneCapture2D* Eye = Pawn->GetWorld()->SpawnActor<ASceneCapture2D>(Here + FVector(0.0, 0.0, Above), FRotator(-90.0, -90.0, 0.0)); // oben im Bild = Norden
	if (!Eye)
	{
		return;
	}
	USceneCaptureComponent2D* Capture = Eye->GetCaptureComponent2D();
	Capture->ProjectionType = ECameraProjectionMode::Orthographic;
	Capture->OrthoWidth = MapExtent;
	Capture->bCaptureEveryFrame = false;
	Capture->bCaptureOnMovement = false;
	Capture->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_RenderScenePrimitives;
	for (TActorIterator<ACharacter> It(Pawn->GetWorld()); It; ++It)
	{
		Capture->HiddenActors.Add(*It);
	}

	TArray<FColor> Colors;
	UTextureRenderTarget2D* ColorTarget = NewObject<UTextureRenderTarget2D>(this);
	ColorTarget->InitCustomFormat(Size, Size, PF_B8G8R8A8, false);
	Capture->TextureTarget = ColorTarget;
	Capture->CaptureSource = ESceneCaptureSource::SCS_BaseColor;
	Capture->CaptureScene();
	ColorTarget->GameThread_GetRenderTargetResource()->ReadPixels(Colors);

	TArray<FLinearColor> Depths;
	UTextureRenderTarget2D* DepthTarget = NewObject<UTextureRenderTarget2D>(this);
	DepthTarget->InitCustomFormat(Size, Size, PF_A32B32G32R32F, true);
	Capture->TextureTarget = DepthTarget;
	Capture->CaptureSource = ESceneCaptureSource::SCS_SceneDepth;
	Capture->CaptureScene();
	DepthTarget->GameThread_GetRenderTargetResource()->ReadLinearColorPixels(Depths, FReadSurfaceDataFlags(RCM_MinMax));
	Eye->Destroy();

	TArray<float> Heights;
	Heights.SetNumUninitialized(Depths.Num());
	for (int32 i = 0; i < Depths.Num(); ++i)
	{
		Heights[i] = Above - FMath::Min(Depths[i].R, 60000.f);
	}
	TArray<FColor> Pixels;
	FEwigfelsMapMath::Ink(Colors, Heights, Size, Pixels);

	Map = UTexture2D::CreateTransient(Size, Size, PF_B8G8R8A8);
	Map->SRGB = true;
	FTexture2DMipMap& Mip = Map->GetPlatformData()->Mips[0];
	FMemory::Memcpy(Mip.BulkData.Lock(LOCK_READ_WRITE), Pixels.GetData(), Pixels.Num() * sizeof(FColor));
	Mip.BulkData.Unlock();
	Map->UpdateResource();
}

// ---------------------------------------------------------------------------
// Bildtest: Reisebuch öffnen, beide Seiten und den Kompass fotografieren

namespace
{
	FAutoConsoleCommandWithWorldAndArgs GJournalTest(TEXT("Ewigfels.Test.Reisebuch"), TEXT("Aufträge, Karte und Kompass fotografieren (quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			UEwigfelsJournalSubsystem* J = PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsJournalSubsystem>() : nullptr;
			if (!J)
			{
				return;
			}
			const bool bQuit = Args.Contains(TEXT("quit"));
			// Echtzeit: das Reisebuch hält die Welt an
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([J = TWeakObjectPtr<UEwigfelsJournalSubsystem>(J), bQuit, Time = 0.f, Step = 0](float Dt) mutable
			{
				if (!J.IsValid())
				{
					return false;
				}
				Time += Dt;
				auto Shot = [](const TCHAR* Name) { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Reisebuch") / Name, true, false); };
				APlayerController* Hands = J->GetLocalPlayer()->GetPlayerController(nullptr);
				auto Press = [Hands](const FKey& Key)
				{
					if (!Hands) { return; }
					Hands->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
					Hands->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
				};
				auto PressUi = [](const FKey& Key)
				{
					FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(Key, FModifierKeysState(), 0, false, 0, 0));
				};
				const float At[] = { 14.f, 17.f, 18.f, 20.f, 21.f, 23.f, 24.f, 26.f, 28.f, 30.f };
				if (Time < At[Step])
				{
					return true;
				}
				switch (Step++)
				{
				case 0:
					// Ohne gespeicherte Figur steht der Editor davor
					if (UEwigfelsCreatorSubsystem* C = J->GetLocalPlayer()->GetSubsystem<UEwigfelsCreatorSubsystem>())
					{
						if (C->IsOpen()) { C->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); }); C->Confirm(); }
					}
					break;
				case 1: Press(EKeys::J); break; // echte Tasten, damit auch die Belegung geprüft ist
				case 2: Shot(TEXT("1_Auftraege.png")); break;
				case 3: J->SetPin(J->GetMapCenter() + FVector2D(2500.0, -1800.0)); J->ShowPage(UEwigfelsJournalSubsystem::EPage::Map); break;
				case 4: Shot(TEXT("2_Karte.png")); break;
				case 5: UE_LOG(LogEwigfels, Display, TEXT("[Reisebuch-Test] offen vor Esc=%d"), J->IsOpen()); PressUi(EKeys::Escape); break;
				case 6: Shot(TEXT("3_Kompass.png")); break;
				case 7: UE_LOG(LogEwigfels, Display, TEXT("[Reisebuch-Test] offen nach Esc=%d"), J->IsOpen()); Press(EKeys::Gamepad_Special_Left); break;
				case 8: UE_LOG(LogEwigfels, Display, TEXT("[Reisebuch-Test] fertig, offen nach View=%d"), J->IsOpen()); PressUi(EKeys::Gamepad_FaceButton_Right); break;
				default:
					if (bQuit) { FPlatformMisc::RequestExit(false); }
					return false;
				}
				return true;
			}));
		}));
}
