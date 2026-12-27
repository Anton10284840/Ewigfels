// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "UI/EwigfelsJournal.h"
#include "Appearance/EwigfelsAppearanceComponent.h"
#include "AI/EwigfelsEnemy.h"
#include "Camera/PlayerCameraManager.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameInstance.h"
#include "WorldState/EwigfelsWorldStateSubsystem.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "World/EwigfelsPlaces.h"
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

void FEwigfelsMapMath::See(TSet<FIntPoint>& Known, const FVector& World)
{
	const int32 R = FMath::CeilToInt32(Sight / Cell);
	const FIntPoint Mid(FMath::FloorToInt32(World.X / Cell), FMath::FloorToInt32(World.Y / Cell));
	for (int32 Y = -R; Y <= R; ++Y)
	{
		for (int32 X = -R; X <= R; ++X)
		{
			if (X * X + Y * Y <= R * R) { Known.Add(Mid + FIntPoint(X, Y)); }
		}
	}
}

bool FEwigfelsMapMath::IsKnown(const TSet<FIntPoint>& Known, const FVector& World)
{
	return Known.Contains(FIntPoint(FMath::FloorToInt32(World.X / Cell), FMath::FloorToInt32(World.Y / Cell)));
}

void FEwigfelsMapMath::Fog(TArray<FColor>& Pixels, int32 Size, const FVector2D& Center, float Extent, const TSet<FIntPoint>& Known)
{
	const FLinearColor Mist(0.60f, 0.50f, 0.36f), Deep(0.40f, 0.31f, 0.21f);
	ParallelFor(Size, [&](int32 Y)
	{
		for (int32 X = 0; X < Size; ++X)
		{
			const FVector2D At = ToWorld(FVector2D((X + 0.5) / Size, (Y + 0.5) / Size), Center, Extent) / Cell - FVector2D(0.5, 0.5);
			const FIntPoint C(FMath::FloorToInt32(At.X), FMath::FloorToInt32(At.Y));
			const float FX = At.X - C.X, FY = At.Y - C.Y;
			auto K = [&](int32 DX, int32 DY) { return Known.Contains(C + FIntPoint(DX, DY)) ? 1.f : 0.f; };
			float Seen = FMath::Lerp(FMath::Lerp(K(0, 0), K(1, 0), FX), FMath::Lerp(K(0, 1), K(1, 1), FX), FY);
			// An der Welt ausgerichtet, damit die Wolken beim nächsten Öffnen gleich liegen
			const float Cloud = FMath::PerlinNoise2D(At * 0.45) * 0.6f + FMath::PerlinNoise2D(At * 1.3) * 0.3f + FMath::PerlinNoise2D(At * 3.1) * 0.12f;
			Seen = FMath::SmoothStep(0.25f, 0.85f, Seen + Cloud * 0.35f * (1.f - FMath::Abs(Seen * 2.f - 1.f)));
			if (Seen < 1.f)
			{
				FColor& P = Pixels[Y * Size + X];
				const FLinearColor Veil = FMath::Lerp(Deep, Mist, FMath::Clamp(Cloud + 0.55f, 0.f, 1.f));
				P = FMath::Lerp(Veil, FLinearColor(P), Seen).ToFColor(true);
			}
		}
	});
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

void UEwigfelsJournalSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	LookTicker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UEwigfelsJournalSubsystem::LookAround), 1.f);
}

void UEwigfelsJournalSubsystem::Deinitialize()
{
	FTSTicker::GetCoreTicker().RemoveTicker(LookTicker);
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
	if (Shop.IsNone())
	{
		DrawMap();
	}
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

bool UEwigfelsJournalSubsystem::OpenShop(FName ShopId)
{
	if (IsOpen())
	{
		return false;
	}
	Shop = ShopId;
	if (!Open(EPage::Buy))
	{
		Shop = NAME_None;
		return false;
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
	Shop = NAME_None;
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

void UEwigfelsJournalSubsystem::CloseAndOpenPause()
{
	Close();
	if (UEwigfelsTitleMenuSubsystem* Menu = GetLocalPlayer() ? GetLocalPlayer()->GetSubsystem<UEwigfelsTitleMenuSubsystem>() : nullptr)
	{
		Menu->OpenPause();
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
// Nebel und Schnellreise

TSet<FIntPoint>* UEwigfelsJournalSubsystem::GetKnown() const
{
	const APlayerController* PC = GetPC();
	UEwigfelsWorldStateSubsystem* State = PC && PC->GetGameInstance() ? PC->GetGameInstance()->GetSubsystem<UEwigfelsWorldStateSubsystem>() : nullptr;
	return State ? &State->GetKnownCells(FEwigfelsPlaceDef::MapOf(*PC->GetWorld())) : nullptr;
}

bool UEwigfelsJournalSubsystem::LookAround(float)
{
	const APlayerController* PC = GetPC();
	const AEwigfelsCharacter* Me = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
	if (Me && !Me->IsGameplayInputBlocked()) // nicht im Startbildschirm oder Editor
	{
		if (TSet<FIntPoint>* Known = GetKnown()) { FEwigfelsMapMath::See(*Known, Me->GetActorLocation()); }
	}
	return true;
}

TArray<UEwigfelsJournalSubsystem::FStop> UEwigfelsJournalSubsystem::GetStops() const
{
	TArray<FStop> Out;
	const APlayerController* PC = GetPC();
	const TSet<FIntPoint>* Known = GetKnown();
	const FEwigfelsPlaceDef* Place = Known ? FEwigfelsPlaceDef::Find(FEwigfelsPlaceDef::MapOf(*PC->GetWorld())) : nullptr;
	if (!Place)
	{
		return Out;
	}
	const UEwigfelsWorldStateSubsystem* State = PC->GetGameInstance()->GetSubsystem<UEwigfelsWorldStateSubsystem>();
	for (const FEwigfelsPlaceDef::FStop& S : Place->Stops)
	{
		if (FEwigfelsMapMath::IsKnown(*Known, S.Location)) { Out.Add({ S.Name, S.Location, S.Yaw, NAME_None }); }
	}
	for (const FEwigfelsPlaceDef::FSign& S : Place->Signs)
	{
		if (FEwigfelsMapMath::IsKnown(*Known, S.Location) && State->KnowsMap(S.To)) { Out.Add({ S.Label, S.Location, S.Yaw, S.To }); }
	}
	return Out;
}

bool UEwigfelsJournalSubsystem::CanTravel() const
{
	const APlayerController* PC = GetPC();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me || !AEwigfelsSignpost::CanTravel(PC->GetWorld()))
	{
		return false;
	}
	for (TActorIterator<AEwigfelsEnemy> It(PC->GetWorld()); It; ++It)
	{
		const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(*It);
		if (Combat && !Combat->IsDead() && UEwigfelsCombatComponent::AreHostile(*It, Me) && FVector::Dist(It->GetActorLocation(), Me->GetActorLocation()) < 4000.0)
		{
			return false;
		}
	}
	return true;
}

bool UEwigfelsJournalSubsystem::Travel(const FStop& Stop)
{
	APlayerController* PC = GetPC();
	AEwigfelsCharacter* Me = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
	if (!Me || !CanTravel())
	{
		return false;
	}
	Close();
	Pin.Reset();
	if (!Stop.To.IsNone())
	{
		AEwigfelsSignpost::TravelTo(Me, Stop.To);
		return true;
	}
	const FRotator Face(0.0, Stop.Yaw, 0.0);
	const FVector Feet = FEwigfelsPlaceDef::Ground(*PC->GetWorld(), Stop.Location);
	if (!Me->TeleportTo(Feet + FVector(0.0, 0.0, Me->GetSimpleCollisionHalfHeight() + 5.0), Face))
	{
		UE_LOG(LogEwigfels, Warning, TEXT("[Schnellreise] %s ist zugestellt"), *Stop.Name.ToString());
		return false;
	}
	PC->SetControlRotation(Face);
	Me->GetMesh()->InitAnim(true); // die Bewegungsanimation (Offset Root Bone) hielte sonst die alte Drehung
	if (PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.8f, FLinearColor::Black);
	}
	return true;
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
	if (const TSet<FIntPoint>* Known = GetKnown())
	{
		FEwigfelsMapMath::Fog(Pixels, Size, MapCenter, MapExtent, *Known);
	}

	Map = UTexture2D::CreateTransient(Size, Size, PF_B8G8R8A8);
	Map->SRGB = true;
	FTexture2DMipMap& Mip = Map->GetPlatformData()->Mips[0];
	FMemory::Memcpy(Mip.BulkData.Lock(LOCK_READ_WRITE), Pixels.GetData(), Pixels.Num() * sizeof(FColor));
	Mip.BulkData.Unlock();
	Map->UpdateResource();
}

// ---------------------------------------------------------------------------
// Bildtest: im Dorf einkaufen, Tasche ansehen, zum Schneider, zurück ins Schloss reisen

namespace
{
	FAutoConsoleCommandWithWorldAndArgs GShopTest(TEXT("Ewigfels.Test.Laden"), TEXT("Einkaufen in Kesselbrunn durchspielen und fotografieren (quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* First = World ? World->GetFirstPlayerController() : nullptr;
			if (!First || !First->GetLocalPlayer())
			{
				return;
			}
			const bool bQuit = Args.Contains(TEXT("quit"));
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([LP = TWeakObjectPtr<ULocalPlayer>(First->GetLocalPlayer()), bQuit, Wait = 14.f, Step = 0, Stop = 0](float Dt) mutable
			{
				if (!LP.IsValid()) { return false; }
				if ((Wait -= Dt) > 0.f) { return true; }
				Wait = 1.5f;
				APlayerController* PC = LP->GetPlayerController(nullptr);
				AEwigfelsCharacter* Me = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
				UEwigfelsJournalSubsystem* J = LP->GetSubsystem<UEwigfelsJournalSubsystem>();
				UEwigfelsCreatorSubsystem* C = LP->GetSubsystem<UEwigfelsCreatorSubsystem>();
				UEwigfelsInventorySubsystem* Bag = LP->GetGameInstance()->GetSubsystem<UEwigfelsInventorySubsystem>();
				if (!Me) { return true; }
				auto Shot = [](const FString& Name) { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/Laden") / Name + TEXT(".png"), true, false); };
				auto PressUi = [](const FKey& Key) { FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(Key, FModifierKeysState(), 0, false, 0, 0)); };
				auto Log = [Bag, J, Me](const TCHAR* What)
				{
					UE_LOG(LogEwigfels, Display, TEXT("[Laden-Test] %s: Kronen=%d Zimtschnecke=%d Leben=%.0f offen=%d Ziel=%s"), What, Bag->GetGold(), Bag->GetCount(TEXT("Zimtschnecke")), Me->GetCombat()->GetHealth(), J->IsOpen(), *GetNameSafe(Me->GetFocusedInteractable()));
				};
				auto GoTo = [PC, Me](const AActor* Who)
				{
					const FVector Front = Who->GetActorLocation() + Who->GetActorForwardVector() * 270.0;
					// leicht versetzt, damit die Figur den Händler nicht verdeckt
					const FVector Beside = Who->GetActorRightVector() * -75.0;
					Me->TeleportTo(Beside + FVector(Front.X, Front.Y, Me->GetActorLocation().Z + 15.0), (-Who->GetActorForwardVector()).Rotation(), false, true);
					PC->SetControlRotation((-Who->GetActorForwardVector()).Rotation() + FRotator(-4.0, 14.0, 0.0));
				};
				TArray<AEwigfelsShopkeeper*> People;
				for (TActorIterator<AEwigfelsShopkeeper> It(PC->GetWorld()); It; ++It) { if (!It->GetShop().IsNone()) { People.Add(*It); } }
				AEwigfelsSignpost* Sign = nullptr;
				for (TActorIterator<AEwigfelsSignpost> It(PC->GetWorld()); It; ++It) { Sign = *It; }
				auto Find = [&People](FName Shop) { AEwigfelsShopkeeper** Found = People.FindByPredicate([Shop](const AEwigfelsShopkeeper* P) { return P->GetShop() == Shop; }); return Found ? *Found : nullptr; };

				switch (Step++)
				{
				case 0:
					LP->GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>()->HoldAutoQuests();
					if (C->IsOpen()) { C->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); }); C->Confirm(); }
					Bag->AddGold(80);
					Log(TEXT("Start"));
					break;
				case 1: // alle Händler der Reihe nach
					if (People.IsValidIndex(Stop)) { GoTo(People[Stop]); Wait = 4.f; } else { Step = 3; }
					break;
				case 2: Log(TEXT("vor Händler")); Shot(FString::Printf(TEXT("1_Haendler_%d"), Stop)); ++Stop; Step = 1; break;
				case 3: if (AEwigfelsShopkeeper* Hedda = Find(TEXT("backstube"))) { GoTo(Hedda); } break;
				case 4: if (Me->GetFocusedInteractable()) { IEwigfelsInteractable::Execute_Interact(Me->GetFocusedInteractable(), Me); } Log(TEXT("Laden auf")); break;
				case 5: Shot(TEXT("2_Kaufen")); break;
				case 6: for (int32 i = 0; i < 8; ++i) { PressUi(EKeys::Enter); } Log(TEXT("achtmal kaufen, Geld reicht für sechs")); break;
				case 7: Shot(TEXT("3_ZuTeuer")); break;
				case 8: PressUi(EKeys::E); break;
				case 9: PressUi(EKeys::Enter); Log(TEXT("eine verkauft")); break;
				case 10: Shot(TEXT("4_Verkaufen")); break;
				case 11: PressUi(EKeys::Escape); Bag->AddItem(TEXT("Schal_Hanne")); Bag->AddItem(TEXT("Kodex_Moosbock")); Bag->AddItem(TEXT("Ring_Glutherz")); { FEwigfelsDamageInfo Hurt; Hurt.Amount = 60.f; Me->GetCombat()->ApplyDamage(Hurt); } Log(TEXT("zu, verletzt")); break;
				case 12: J->Open(UEwigfelsJournalSubsystem::EPage::Bag); break;
				case 13: PressUi(EKeys::Enter); Log(TEXT("gegessen")); break;
				case 14: Shot(TEXT("5_Tasche")); break;
				case 15: PressUi(EKeys::Escape); Bag->AddGold(300); Shot(TEXT("6_Einnahme")); if (AEwigfelsShopkeeper* Tailor = Find(TEXT("schneiderei"))) { GoTo(Tailor); } break;
				case 16: if (Me->GetFocusedInteractable()) { IEwigfelsInteractable::Execute_Interact(Me->GetFocusedInteractable(), Me); } Wait = 5.f; break;
				case 17:
					UE_LOG(LogEwigfels, Display, TEXT("[Laden-Test] Schneiderei offen=%d"), C->IsOpen());
					Shot(FString::Printf(TEXT("7_Schneiderei_%d"), Stop++));
					if (Stop % 4 != 0) { --Step; }
					break;
				case 18: if (C->IsOpen()) { C->Close(); } if (Sign) { GoTo(Sign); } Wait = 4.f; break;
				case 19: Shot(TEXT("8_Wegweiser")); Log(TEXT("am Wegweiser")); break;
				case 20: if (Sign) { IEwigfelsInteractable::Execute_Interact(Sign, Me); } Wait = 16.f; break;
				case 21:
					Log(TEXT("angekommen"));
					UE_LOG(LogEwigfels, Display, TEXT("[Laden-Test] Karte=%s Editor=%d Name=%s"), *PC->GetWorld()->GetMapName(), C->IsOpen(), *Me->FindComponentByClass<UEwigfelsAppearanceComponent>()->GetAppearance().Name);
					if (Sign) { GoTo(Sign); }
					Wait = 4.f;
					break;
				case 22: Shot(TEXT("9_Angekommen")); break;
				default:
					UE_LOG(LogEwigfels, Display, TEXT("[Laden-Test] fertig"));
					if (bQuit) { FPlatformMisc::RequestExit(false); }
					return false;
				}
				return true;
			}));
		}));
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
				if (Time < (Step < 10 ? At[Step] : 30.f + (Step - 9) * 3.f))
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
				{
					// Schnellreise: jeden Ort dieser Karte einmal anfliegen, dann liegt alles offen
					const FEwigfelsPlaceDef* Place = FEwigfelsPlaceDef::Find(FEwigfelsPlaceDef::MapOf(*Hands->GetWorld()));
					const int32 i = Step - 10, Num = Place ? Place->Stops.Num() : 0;
					if (i < Num)
					{
						const FEwigfelsPlaceDef::FStop& S = Place->Stops[i];
						const bool bKnown = J->GetStops().ContainsByPredicate([&S](const UEwigfelsJournalSubsystem::FStop& O) { return O.Location == S.Location; });
						const bool bFoes = !J->CanTravel();
						for (TActorIterator<AEwigfelsEnemy> It(Hands->GetWorld()); It; ++It) { It->Destroy(); } // mit Gegnern in der Nähe ist Reisen gesperrt
						const bool bOk = J->Travel({ S.Name, S.Location, S.Yaw, NAME_None });
						UE_LOG(LogEwigfels, Display, TEXT("[Reisebuch-Test] %s: bekannt=%d vorher gesperrt=%d gereist=%d Abstand=%.0f"), *S.Name.ToString(), bKnown, bFoes, bOk, FVector::Dist2D(Hands->GetPawn()->GetActorLocation(), S.Location));
						break;
					}
					if (i == Num) { Shot(TEXT("4_Gereist.png")); break; }
					if (i == Num + 1) { J->Open(UEwigfelsJournalSubsystem::EPage::Map); break; }
					if (i == Num + 2)
					{
						// Zweimal auf denselben Ort: erst Markierung, dann Reise
						const TArray<UEwigfelsJournalSubsystem::FStop> Stops = J->GetStops();
						if (Stops.Num() > 0) { J->SetPinAt(Stops[0]); }
						UE_LOG(LogEwigfels, Display, TEXT("[Reisebuch-Test] %d Reiseziele"), Stops.Num());
						break;
					}
					if (i == Num + 3) { Shot(TEXT("5_Karte_offen.png")); break; }
					if (bQuit) { FPlatformMisc::RequestExit(false); }
					return false;
				}
				}
				return true;
			}));
		}));
}
