// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "UI/EwigfelsHUD.h"
#include "AI/EwigfelsEnemy.h"
#include "Camera/EwigfelsDialogueCameraComponent.h"
#include "Character/EwigfelsCharacter.h"
#include "Character/EwigfelsAimAssistComponent.h"
#include "Character/EwigfelsLockOnComponent.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Combat/EwigfelsComboComponent.h"
#include "Combat/EwigfelsCombatDirector.h"
#include "Inventory/EwigfelsInventorySubsystem.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "UI/EwigfelsSpellbookComponent.h"
#include "World/EwigfelsInteractable.h"
#include "CanvasItem.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Styling/CoreStyle.h"
#include "CanvasTypes.h"
#include "RenderUtils.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "Settings/EwigfelsSettings.h"

#define LOCTEXT_NAMESPACE "EwigfelsHUD"

namespace
{
	// Farben: Nachthimmel-Violett als Grund, HudGold als Zierde, kräftige Edelstein-Töne
	const FLinearColor HudGold(1.f, 0.72f, 0.36f);
	const FLinearColor HudNight(0.012f, 0.014f, 0.022f, 0.78f);
	const FLinearColor HudNightEdge(0.006f, 0.007f, 0.012f, 0.9f);
	const FLinearColor HudRose(1.f, 0.3f, 0.48f);
	const FLinearColor HudRoseLight(1.f, 0.66f, 0.55f);
	const FLinearColor HudAqua(0.3f, 0.85f, 1.f);
	const FLinearColor HudAquaLight(0.7f, 1.f, 0.95f);
	const FLinearColor HudSoft(0.94f, 0.94f, 1.f);
	const FLinearColor HudClear(0.f, 0.f, 0.f, 0.f);

	UFont* Small()  { return GEngine->GetSmallFont(); }
	UFont* Medium() { return GEngine->GetMediumFont(); }
	UFont* Large()  { return GEngine->GetLargeFont(); }

	FLinearColor WithAlpha(const FLinearColor& C, float A) { return FLinearColor(C.R, C.G, C.B, A); }
	FLinearColor Scaled(const FLinearColor& C, float K) { return FLinearColor(C.R * K, C.G * K, C.B * K, C.A); }

	/** Schrift in echter Größe statt vergrößerter Bitmap: bleibt in jeder Auflösung scharf. */
	FSlateFontInfo SharpFont(const UFont* Font, float Scale)
	{
		const float Points = Font == Large() ? 17.f : Font == Medium() ? 13.f : 10.5f;
		static const TWeakObjectPtr<UFont> Roboto = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"));
		return FSlateFontInfo(Roboto.Get(), FMath::Max(6, FMath::RoundToInt(Points * Scale)), TEXT("Regular"));
	}

	FString StatusLabel(const UEwigfelsSpellSubsystem* Spells, FName Id)
	{
		const FEwigfelsStatusDef* Def = Spells ? Spells->FindStatus(Id) : nullptr;
		return Def && !Def->Name.IsEmpty() ? Def->Name.ToString() : Id.ToString();
	}

	FVector2D OnCircle(const FVector2D& C, float R, float Frac)
	{
		const float A = Frac * 2.f * PI;
		return FVector2D(C.X + FMath::Sin(A) * R, C.Y - FMath::Cos(A) * R);
	}

	/** Symbol pro Gerät: Form 0 = runde Knopf-Taste, 1 = Schulter/Trigger-Pille, 2 = Tastenkappe. */
	struct FGlyphInfo
	{
		FString Label;
		FLinearColor Color;
		uint8 Shape = 2;
	};

	FGlyphInfo KeyCap(FName Id)
	{
		return { UEwigfelsSettings::KeyLabel(UEwigfelsSettings::Get()->KeyFor(Id)).ToString(), HudSoft, 2 };
	}

	FGlyphInfo GlyphInfo(AEwigfelsHUD::EAction Action, bool bPad)
	{
		using A = AEwigfelsHUD::EAction;
		const FLinearColor PadGreen(0.35f, 0.9f, 0.4f), PadRed(1.f, 0.35f, 0.35f), PadBlue(0.35f, 0.6f, 1.f), PadYellow(1.f, 0.85f, 0.3f);
		const FLinearColor Pill(0.85f, 0.8f, 1.f);
		if (bPad)
		{
			switch (Action)
			{
			case A::Move:         return { TEXT("LS"), Pill, 0 };
			case A::Sprint:       return { TEXT("L3"), Pill, 0 };
			case A::Jump:         return { TEXT("A"), PadGreen, 0 };
			case A::Dodge:        return { TEXT("B"), PadRed, 0 };
			case A::Interact:     return { TEXT("X"), PadBlue, 0 };
			case A::Cast:         return { TEXT("RT"), Pill, 1 };
			case A::Shield:       return { TEXT("LT"), Pill, 1 };
			case A::SpellLayer:   return { TEXT("RB"), Pill, 1 };
			case A::Sets:         return { TEXT("Steuerkreuz"), Pill, 1 };
			case A::Switch:       return { TEXT("LB / R-Stick"), Pill, 1 };
			case A::LockOn:       return { TEXT("R3"), Pill, 0 };
			case A::QuickSlots:   return { TEXT("RB + Y B A X RT LT"), Pill, 1 };
			case A::Cards:        return { TEXT("Steuerkreuz"), Pill, 1 };
			case A::Help:
			case A::Map:
			case A::Journal:      return { TEXT("View"), Pill, 1 };
			case A::Finisher:     return { TEXT("Y"), PadYellow, 0 };
			case A::Book:         return { TEXT("Menü"), Pill, 1 };
			case A::Confirm:      return { TEXT("A"), PadGreen, 0 };
			case A::Back:         return { TEXT("B"), PadRed, 0 };
			case A::Browse:       return { TEXT("LB RB"), Pill, 1 };
			}
		}
		switch (Action)
		{
		case A::Move:
		{
			const FString Keys[] = { KeyCap(TEXT("Forward")).Label, KeyCap(TEXT("Left")).Label, KeyCap(TEXT("Backward")).Label, KeyCap(TEXT("Right")).Label };
			const bool bShort = Keys[0].Len() + Keys[1].Len() + Keys[2].Len() + Keys[3].Len() == 4;
			return { FString::Join(Keys, bShort ? TEXT("") : TEXT(" ")), HudSoft, 2 };
		}
		case A::Sprint:       return KeyCap(TEXT("Sprint"));
		case A::Jump:         return KeyCap(TEXT("Jump"));
		case A::Dodge:        return KeyCap(TEXT("Dodge"));
		case A::Interact:     return KeyCap(TEXT("Interact"));
		case A::Cast:         return KeyCap(TEXT("Cast"));
		case A::Shield:       return KeyCap(TEXT("Shield"));
		case A::SpellLayer:   return { TEXT("1–6"), HudSoft, 2 };
		case A::Sets:         return { TEXT("F1–F4 / Mausrad"), HudSoft, 2 };
		case A::Switch:       return { TEXT("Maus ruckartig"), HudSoft, 2 };
		case A::LockOn:       return KeyCap(TEXT("LockOn"));
		case A::QuickSlots:   return { TEXT("1–6"), HudSoft, 2 };
		case A::Help:         return KeyCap(TEXT("Help"));
		case A::Journal:      return KeyCap(TEXT("Journal"));
		case A::Map:          return KeyCap(TEXT("Map"));
		case A::Finisher:     return KeyCap(TEXT("Finisher"));
		case A::Book:         return KeyCap(TEXT("Book"));
		case A::Confirm:      return { TEXT("Klick"), HudSoft, 2 };
		case A::Back:         return { TEXT("Esc"), HudSoft, 2 };
		case A::Browse:       return { TEXT("Q E / F1–F4"), HudSoft, 2 };
		case A::Cards:        return { TEXT("Mausrad"), HudSoft, 2 };
		}
		return { TEXT("?"), HudSoft, 2 };
	}
}

void AEwigfelsHUD::BeginPlay()
{
	Super::BeginPlay();
	LoadRunes();
	UEwigfelsSettings::Get()->ApplyMotionBlur();
	UEwigfelsSettings::Get()->ApplyColorVision();
	if (UEwigfelsCombatDirector* Director = GetWorld()->GetSubsystem<UEwigfelsCombatDirector>())
	{
		HitHandle = Director->OnHit.AddUObject(this, &AEwigfelsHUD::HandleHit);
	}
}

void AEwigfelsHUD::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UEwigfelsCombatDirector* Director = GetWorld() ? GetWorld()->GetSubsystem<UEwigfelsCombatDirector>() : nullptr)
	{
		Director->OnHit.Remove(HitHandle);
	}
	Super::EndPlay(EndPlayReason);
}

float AEwigfelsHUD::Now() const
{
	return GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
}

void AEwigfelsHUD::HandleHit(const FEwigfelsHitEvent& Event)
{
	const APawn* Me = GetOwningPawn();
	FFloatingNumber N;
	N.Location = Event.Location + FVector(0.f, 0.f, 40.f);
	N.Start = GetWorld()->GetRealTimeSeconds();
	N.Drift = FVector2D(FMath::FRandRange(-30.f, 30.f), -60.f);
	const bool bOnMe = Event.Victim.Get() == Me;
	switch (Event.Result)
	{
	case EEwigfelsHitResult::Parried:
		N.Text = LOCTEXT("Parried", "Reinschein!").ToString();
		N.Color = FLinearColor(1.f, 0.96f, 0.6f);
		N.Scale = 1.5f;
		break;
	case EEwigfelsHitResult::Blocked:
		N.Text = FString::Printf(TEXT("%.0f"), Event.Amount);
		N.Color = FLinearColor(0.6f, 0.85f, 1.f);
		N.Scale = 0.9f;
		break;
	case EEwigfelsHitResult::Warded:
	{
		// Falsche Weisen-Art: sagen, welche hilft
		const UEwigfelsCombatComponent* Shielded = UEwigfelsCombatComponent::Find(Event.Victim.Get());
		const EEwigfelsSpellCategory Needed = Shielded && Shielded->GetWard() != EEwigfelsSpellCategory::None ? Shielded->GetWard() : EEwigfelsSpellCategory::Force;
		// Schildträger, bevor man einen Kraftzauber gelernt hat: umlaufen
		const UEwigfelsSpellCasterComponent* MyCaster = Me ? Me->FindComponentByClass<UEwigfelsSpellCasterComponent>() : nullptr;
		const bool bFromSide = Shielded && Shielded->IsGuardUp() && MyCaster && !MyCaster->KnowsCategory(Needed);
		N.Text = (bFromSide ? LOCTEXT("FromSide", "Von der Seite!") : FText::Format(LOCTEXT("Warded", "Braucht {0}!"), EwigfelsSpells::CategoryName(Needed))).ToString();
		N.Color = FLinearColor::LerpUsingHSV(EwigfelsSpells::CategoryColor(Needed), FLinearColor::White, 0.25f);
		N.Scale = 1.05f;
		break;
	}
	case EEwigfelsHitResult::Ignored:
		if (!bOnMe)
		{
			return;
		}
		N.Text = LOCTEXT("Miss", "Ausgewichen").ToString();
		N.Color = FLinearColor(0.6f, 0.9f, 1.f);
		N.Scale = 0.9f;
		break;
	default:
		if (Event.Amount < 0.5f)
		{
			return;
		}
		N.Text = FString::Printf(TEXT("%.0f"), Event.Amount);
		N.Color = bOnMe ? FLinearColor(1.f, 0.4f, 0.5f) : (Event.Amount >= 25.f ? FLinearColor(1.f, 0.82f, 0.3f) : FLinearColor::White);
		N.Scale = Event.Result == EEwigfelsHitResult::Killed ? 1.6f : (Event.Amount >= 25.f ? 1.35f : 1.f);
		break;
	}
	Numbers.Add(N);
	if (Numbers.Num() > 40)
	{
		Numbers.RemoveAt(0);
	}
}

// --- Grundformen ---------------------------------------------------------

void AEwigfelsHUD::Ring(const FVector2D& C, float R0, float R1, float From, float To, const FLinearColor& Inner, const FLinearColor& Outer, bool bAdditive)
{
	if (!Canvas || R1 <= 0.f || To <= From)
	{
		return;
	}
	const int32 Segs = FMath::Clamp(FMath::CeilToInt((To - From) * FMath::Max(R1, 6.f) * 0.8f), 14, 120);
	TArray<FCanvasUVTri> Tris;
	Tris.Reserve(Segs * 2);
	for (int32 i = 0; i < Segs; ++i)
	{
		const float F0 = From + (To - From) * static_cast<float>(i) / Segs;
		const float F1 = From + (To - From) * static_cast<float>(i + 1) / Segs;
		const FVector2D A0 = OnCircle(C, R0, F0), A1 = OnCircle(C, R0, F1);
		const FVector2D B0 = OnCircle(C, R1, F0), B1 = OnCircle(C, R1, F1);
		FCanvasUVTri T1;
		T1.V0_Pos = A0; T1.V0_Color = Inner;
		T1.V1_Pos = B0; T1.V1_Color = Outer;
		T1.V2_Pos = B1; T1.V2_Color = Outer;
		Tris.Add(T1);
		if (R0 > 0.f)
		{
			FCanvasUVTri T2;
			T2.V0_Pos = A0; T2.V0_Color = Inner;
			T2.V1_Pos = B1; T2.V1_Color = Outer;
			T2.V2_Pos = A1; T2.V2_Color = Inner;
			Tris.Add(T2);
		}
	}
	FCanvasTriangleItem Item(Tris, GWhiteTexture);
	Item.BlendMode = bAdditive ? SE_BLEND_Additive : SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void AEwigfelsHUD::Glow(const FVector2D& C, float R, float Width, const FLinearColor& Color, float Strength)
{
	// Additiv: Farbe vormultipliziert, außen schwarz = weicher Rand
	const FLinearColor In(Color.R * Strength, Color.G * Strength, Color.B * Strength, 1.f);
	Ring(C, R, R + Width, 0.f, 1.f, In, FLinearColor::Black, true);
}

void AEwigfelsHUD::Sparkles(const FVector2D& C, float R, const FLinearColor& Color, int32 Count, float Seed)
{
	const float T = Now();
	for (int32 i = 0; i < Count; ++i)
	{
		const float Phase = Seed + i * 2.399963f; // goldener Winkel: gleichmäßig verteilt
		const float Speed = 0.06f + 0.05f * FMath::Frac(Phase * 7.31f);
		const float Frac = FMath::Frac(Phase / (2.f * PI) + T * Speed);
		const float Radius = R * (0.92f + 0.16f * FMath::Sin(T * 1.7f + Phase * 3.f));
		const float Twinkle = 0.5f + 0.5f * FMath::Sin(T * 5.f + Phase * 11.f);
		const FVector2D P = OnCircle(C, Radius, Frac);
		const float Size = S(1.2f + 1.8f * Twinkle);
		Glow(P, 0.f, Size * 3.f, Color, 0.5f * Twinkle);
		Ring(P, 0.f, Size, 0.f, 1.f, FLinearColor(1.f, 1.f, 1.f, Twinkle), WithAlpha(Color, 0.f), true);
	}
}

void AEwigfelsHUD::RoundRect(float X, float Y, float W, float H, float Radius, const FLinearColor& Color)
{
	const float R = FMath::Min3(Radius, W * 0.5f, H * 0.5f);
	DrawRect(Color, X + R, Y, W - 2.f * R, H);
	DrawRect(Color, X, Y + R, R, H - 2.f * R);
	DrawRect(Color, X + W - R, Y + R, R, H - 2.f * R);
	Ring(FVector2D(X + R, Y + R), 0.f, R, 0.75f, 1.f, Color, Color);
	Ring(FVector2D(X + W - R, Y + R), 0.f, R, 0.f, 0.25f, Color, Color);
	Ring(FVector2D(X + W - R, Y + H - R), 0.f, R, 0.25f, 0.5f, Color, Color);
	Ring(FVector2D(X + R, Y + H - R), 0.f, R, 0.5f, 0.75f, Color, Color);
}

float AEwigfelsHUD::GlyphWidth(EAction Action, bool bGamepad, float H)
{
	const FGlyphInfo G = GlyphInfo(Action, bGamepad);
	if (G.Shape == 0 && G.Label.Len() <= 2)
	{
		return H;
	}
	return FMath::Max(H, TextW(G.Label, Small(), 0.9f) + H * 0.6f);
}

float AEwigfelsHUD::Glyph(EAction Action, bool bGamepad, float X, float CY, float H)
{
	const FGlyphInfo G = GlyphInfo(Action, bGamepad);
	const float W = GlyphWidth(Action, bGamepad, H);
	if (G.Shape == 0 && G.Label.Len() <= 2)
	{
		const FVector2D C(X + H * 0.5f, CY);
		Disc(C, H * 0.5f, WithAlpha(G.Color, 0.95f));
		Disc(C, H * 0.5f - S(2.f), FLinearColor(0.05f, 0.04f, 0.1f, 0.95f));
		TextC(G.Label, C.X, C.Y, G.Color, Small(), 0.95f);
	}
	else if (G.Shape == 1 || G.Shape == 0)
	{
		RoundRect(X, CY - H * 0.5f, W, H, H * 0.5f, WithAlpha(G.Color, 0.9f));
		RoundRect(X + S(2.f), CY - H * 0.5f + S(2.f), W - S(4.f), H - S(4.f), H * 0.5f - S(2.f), FLinearColor(0.05f, 0.04f, 0.1f, 0.95f));
		TextC(G.Label, X + W * 0.5f, CY, G.Color, Small(), 0.9f);
	}
	else
	{
		// Tastenkappe: dunkel mit feinem hellem Rand
		RoundRect(X, CY - H * 0.5f, W, H, S(5.f), WithAlpha(G.Color, 0.7f));
		RoundRect(X + S(1.3f), CY - H * 0.5f + S(1.3f), W - S(2.6f), H - S(2.6f), S(4.f), FLinearColor(0.012f, 0.013f, 0.02f, 0.96f));
		TextC(G.Label, X + W * 0.5f, CY, G.Color, Small(), 0.9f);
	}
	return W;
}

FVector2D AEwigfelsHUD::TextSize(const FString& Str, UFont* Font, float Scale) const
{
	return FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Str, SharpFont(Font, Scale * UIScale));
}

float AEwigfelsHUD::TextW(const FString& Str, UFont* Font, float Scale)
{
	return TextSize(Str, Font, Scale).X;
}

void AEwigfelsHUD::Text(const FString& Str, float X, float Y, const FLinearColor& Color, UFont* Font, float Scale, bool bCenter)
{
	if (!Canvas || Str.IsEmpty())
	{
		return;
	}
	X -= bCenter ? TextW(Str, Font, Scale) * 0.5f : 0.f;
	FCanvasTextItem Item(FVector2D(FMath::RoundToFloat(X), FMath::RoundToFloat(Y)), FText::FromString(Str), SharpFont(Font, Scale * UIScale), Color);
	Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.8f * Color.A), FVector2D(1.f, 1.5f));
	Canvas->DrawItem(Item);
}

void AEwigfelsHUD::TextC(const FString& Str, float CX, float CY, const FLinearColor& Color, UFont* Font, float Scale)
{
	if (!Str.IsEmpty())
	{
		const FVector2D Size = TextSize(Str, Font, Scale);
		Text(Str, CX - Size.X * 0.5f, CY - Size.Y * 0.5f, Color, Font, Scale, false);
	}
}

// --- Ablauf --------------------------------------------------------------

void AEwigfelsHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}
	UIScale = FMath::Clamp(Canvas->ClipY / 1080.f, 0.6f, 2.f);

	AEwigfelsCharacter* Player = Cast<AEwigfelsCharacter>(GetOwningPawn());
	DrawFloatingNumbers();
	if (!Player)
	{
		TextC(LOCTEXT("NoPawn", "Nocturna").ToString(), Canvas->ClipX * 0.5f, S(40.f), HudGold, Large(), 1.f);
		return;
	}
	const bool bDialogue = Player->GetDialogueCamera() && Player->GetDialogueCamera()->IsDialogueActive();
	if (bDialogue)
	{
		DrawSubtitles(Player);
		return;
	}
	const float Dt = GetWorld()->GetDeltaSeconds();
	LayerBlend = FMath::FInterpConstantTo(LayerBlend, Player->IsSpellLayerHeld() ? 1.f : 0.f, Dt, 10.f);
	const UEwigfelsSpellbookComponent* Book = Player->GetSpellbook();
	BookBlend = FMath::FInterpConstantTo(BookBlend, Book && Book->IsOpen() ? 1.f : 0.f, Dt, 6.f);
	if (BookBlend > 0.99f)
	{
		DrawSpellbook(Player);
		DrawMessage(Player);
		return;
	}

	DrawHitTear(Player);
	DrawEnemies(Player);
	DrawThreatWarning(Player);
	const bool bMagic = !Player->GetCaster() || !Player->GetCaster()->IsWorldMagicOnly(); // als Kind gibt es noch nichts zu wirken
	if (bMagic) { DrawCrosshair(Player); }
	DrawVitals(Player);
	DrawFinisherMeter(Player);
	DrawCombo(Player);
	if (bMagic) { DrawSpellCluster(Player); }
	DrawCompass(Player);
	DrawStory(Player);
	DrawInteractPrompt(Player);
	DrawHelp(Player);
	if (BookBlend > 0.01f)
	{
		DrawSpellbook(Player);
	}
	DrawMessage(Player);
	DrawBark(Player);
}

void AEwigfelsHUD::DrawStatuses(AEwigfelsCharacter* Player, float X, float Y)
{
	const UGameInstance* GI = GetGameInstance();
	const UEwigfelsSpellSubsystem* Spells = GI ? GI->GetSubsystem<UEwigfelsSpellSubsystem>() : nullptr;
	const UEwigfelsCombatComponent* Combat = Player->GetCombat();
	const float ServerNow = Combat->GetServerTime();
	float Cursor = X;
	for (const FEwigfelsActiveStatus& Status : Combat->GetActiveStatuses())
	{
		const FEwigfelsStatusDef* Def = Spells ? Spells->FindStatus(Status.Id) : nullptr;
		const FLinearColor Color = Def ? Def->Color : FLinearColor::White;
		const float Left = FMath::Max(0.f, Status.EndTime - ServerNow);
		const FString Label = FString::Printf(TEXT("%s  %.0f"), *StatusLabel(Spells, Status.Id), FMath::CeilToFloat(Left));
		const float H = S(24.f);
		const float W = TextW(Label, Small(), 0.9f) + S(26.f);
		RoundRect(Cursor, Y, W, H, H * 0.5f, WithAlpha(Scaled(Color, 0.35f), 0.9f));
		const float Frac = FMath::Clamp(Left / FMath::Max(Status.Duration, 0.01f), 0.f, 1.f);
		RoundRect(Cursor, Y, FMath::Max(H, W * Frac), H, H * 0.5f, WithAlpha(Scaled(Color, 0.75f), 0.55f));
		Disc(FVector2D(Cursor + H * 0.5f, Y + H * 0.5f), S(4.f), Color);
		TextC(Label, Cursor + W * 0.5f + S(5.f), Y + H * 0.5f, FLinearColor::White, Small(), 0.9f);
		Cursor += W + S(8.f);
	}
}

// --- Zielhilfe und Gegner ------------------------------------------------

void AEwigfelsHUD::DrawCrosshair(AEwigfelsCharacter* Player)
{
	// Frei: nur ein feiner Lichtpunkt. Gegner im Ziel: der Ring sitzt auf ihm. Im Kampf mit Kern in der Farbe des Basiszaubers.
	FVector2D C(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
	const AActor* Aimed = Player->GetAimAssist()->GetTarget();
	FVector2D Wish = FVector2D::ZeroVector;
	if (Aimed)
	{
		const AEwigfelsEnemy* Foe = Cast<AEwigfelsEnemy>(Aimed);
		const FVector Screen = Project(Foe ? Foe->GetChest() : Aimed->GetActorLocation());
		if (Screen.Z > 0.f)
		{
			Wish = FVector2D(Screen.X, Screen.Y) - C;
		}
		else
		{
			Aimed = nullptr; // noch hinter der Kamera
		}
	}
	const float Dt = GetWorld()->GetDeltaSeconds();
	CrosshairFocus = FMath::FInterpTo(CrosshairFocus, Aimed ? 1.f : 0.f, Dt, 12.f);
	CrosshairFight = FMath::FInterpTo(CrosshairFight, Aimed && Player->GetAimAssist()->IsFighting() ? 1.f : 0.f, Dt, 10.f);
	// Erst hingleiten, dann fest am Gegner
	CrosshairShift = Aimed && CrosshairFocus > 0.97f ? Wish : FMath::Vector2DInterpTo(CrosshairShift, Wish, Dt, 18.f);
	C += CrosshairShift;
	Glow(C, 0.f, S(7.f), FLinearColor::White, 0.25f * (1.f - CrosshairFocus));
	Disc(C, S(FMath::Lerp(2.f, 1.4f, CrosshairFocus)), FLinearColor(1.f, 1.f, 1.f, 0.85f));
	if (CrosshairFocus < 0.02f)
	{
		return;
	}
	const FEwigfelsSpellDef* Spell = Player->GetCaster()->FindSpellDef(Player->GetCaster()->BasicSpell);
	const FLinearColor Core = Spell ? Spell->Visual.GlowColor : HudGold;
	const float R = S(FMath::Lerp(22.f, 11.f + 2.f * CrosshairFight, CrosshairFocus));
	const FLinearColor Dark(0.02f, 0.01f, 0.05f, 0.55f * CrosshairFocus);
	const FLinearColor Light(1.f, 1.f, 1.f, FMath::Lerp(0.6f, 0.95f, CrosshairFight) * CrosshairFocus);
	Ring(C, R - S(1.2f), R + S(3.4f), 0.f, 1.f, Dark, Dark);
	for (int32 i = 0; i < 4; ++i)
	{
		const float F = 0.125f + i * 0.25f;
		Ring(C, R, R + S(2.2f), F + 0.022f, F + 0.228f, Light, Light);
	}
	if (CrosshairFight > 0.02f)
	{
		Glow(C, 0.f, S(10.f), Core, 0.55f * CrosshairFight);
		Disc(C, S(3.6f) * CrosshairFight, Core);
		Disc(C, S(1.6f) * CrosshairFight, FLinearColor::White);
	}
	if (Player->GetLockOn()->GetTarget())
	{
		// Festgehalten: drehende goldene Bögen
		const float Spin = FMath::Frac(Now() * 0.25f);
		for (int32 i = 0; i < 3; ++i)
		{
			const float F = Spin + i / 3.f;
			Ring(C, S(19.f), S(21.5f), F, F + 0.2f, WithAlpha(HudGold, 0.95f), WithAlpha(HudGold, 0.95f));
		}
	}
}

void AEwigfelsHUD::DrawEnemies(AEwigfelsCharacter* Player)
{
	const AActor* Focus = Player->GetAimAssist()->IsFighting() ? Player->GetAimAssist()->GetTarget() : nullptr;
	const float WorldNow = GetWorld()->GetTimeSeconds();
	const UGameInstance* GI = GetGameInstance();
	const UEwigfelsSpellSubsystem* Spells = GI ? GI->GetSubsystem<UEwigfelsSpellSubsystem>() : nullptr;
	for (TActorIterator<AEwigfelsEnemy> It(GetWorld()); It; ++It)
	{
		AEwigfelsEnemy* Enemy = *It;
		const UEwigfelsCombatComponent* Combat = Enemy->GetCombat();
		if (!Combat || Combat->IsDead())
		{
			continue;
		}
		const float Dist = FVector::Dist(Enemy->GetActorLocation(), Player->GetActorLocation());
		const bool bFocus = Enemy == Focus; // sein Balken steht groß oben in der Mitte, dort bleibt er ruhig
		const bool bRecentlyHit = WorldNow - Enemy->GetLastHitTime() < 4.f;
		const bool bFriend = Combat->GetTeam() == EEwigfelsTeam::Player; // Begleiter und Helfer: grüner Balken, nur wenn getroffen
		if (bFriend && !bRecentlyHit)
		{
			continue;
		}
		if (Dist > 3000.f || (!bFocus && !bRecentlyHit && !Enemy->IsTelegraphing() && Dist > 1200.f))
		{
			continue;
		}
		const FVector Head = Project(Enemy->GetActorLocation() + FVector(0.f, 0.f, 125.f));
		if (Head.Z <= 0.f && !bFocus)
		{
			continue; // hinter der Kamera
		}
		const FVector Screen = bFocus ? FVector(Canvas->ClipX * 0.5f, S(112.f), 1.f) : Head;
		const float W = S(bFocus ? 360.f : 84.f);
		const float H = S(bFocus ? 8.f : 5.f);
		const float Frac = Combat->GetMaxHealth() > 0.f ? FMath::Clamp(Combat->GetHealth() / Combat->GetMaxHealth(), 0.f, 1.f) : 0.f;
		const float X = Screen.X - W * 0.5f;
		Bar(X, Screen.Y, W, H, Frac, bFriend ? FLinearColor(0.16f, 0.85f, 0.4f) : FLinearColor(1.f, 0.06f, 0.05f));
		// Farbschild: Balken-Rahmen und Schildperle in der Farbe, die ihn bricht
		if (Combat->GetWard() != EEwigfelsSpellCategory::None || Combat->IsGuardUp())
		{
			const EEwigfelsSpellCategory Needed = Combat->GetWard() != EEwigfelsSpellCategory::None ? Combat->GetWard() : EEwigfelsSpellCategory::Force;
			const FLinearColor Col = EwigfelsSpells::CategoryColor(Needed);
			// Runenstein in der Farbe, die den Schild bricht
			LitStone(RuneCell(TEXT("glockenschild")), FVector2D(X - S(bFocus ? 24.f : 13.f), Screen.Y + H * 0.5f), S(bFocus ? 20.f : 12.f), Col, 1.f, 1.1f, 1.f);
		}
		if (bFocus)
		{
			TextC(Enemy->GetDisplayName().ToString(), Screen.X, Screen.Y - S(18.f), HudSoft, Medium(), 1.f);
		}
		// Status-Perlen (Brennen, Gefroren …)
		float DotX = X + S(5.f);
		for (const FEwigfelsActiveStatus& Status : Combat->GetActiveStatuses())
		{
			const FEwigfelsStatusDef* Def = Spells ? Spells->FindStatus(Status.Id) : nullptr;
			const FLinearColor Col = Def ? Def->Color : FLinearColor::White;
			Glow(FVector2D(DotX, Screen.Y + H + S(10.f)), 0.f, S(9.f), Col, 0.6f);
			Disc(FVector2D(DotX, Screen.Y + H + S(10.f)), S(4.f), Col);
			DotX += S(13.f);
		}
		// Vorwarnung: pulsierendes Ausrufezeichen
		if (Enemy->IsTelegraphing() && !bFriend && Head.Z > 0.f)
		{
			const FVector2D P(Head.X, Head.Y - S(30.f));
			const bool bRed = Enemy->IsThreatUnblockable();
			Glow(P, 0.f, S(22.f), bRed ? FLinearColor(1.f, 0.15f, 0.12f) : FLinearColor(1.f, 0.6f, 0.2f), 0.6f + 0.4f * FMath::Sin(Now() * 14.f));
			TextC(TEXT("!"), P.X, P.Y, bRed ? FLinearColor(1.f, 0.6f, 0.55f) : FLinearColor(1.f, 0.85f, 0.4f), Large(), 1.2f);
		}
	}
}

// --- Kombo + Finisher ----------------------------------------------------

void AEwigfelsHUD::DrawCombo(AEwigfelsCharacter* Player)
{
	const UEwigfelsComboComponent* Combo = Player->GetCombo();
	if (!Combo)
	{
		return;
	}
	const float T = Now();
	const float Since = T - static_cast<float>(Combo->GetLastChangeTime());
	const int32 Count = Combo->GetComboCount();
	const int32 Broken = Combo->GetLastBrokenCount();
	const FVector2D C(Canvas->ClipX - S(150.f), Canvas->ClipY * 0.4f);

	// Kombo vorbei: Zahl fällt kurz grau nach unten weg
	if (Count <= 0)
	{
		if (Broken > 1 && Since < 0.9f)
		{
			const float A = 1.f - Since / 0.9f;
			TextC(FString::FromInt(Broken), C.X, C.Y + S(60.f) * Since, WithAlpha(HudSoft, 0.6f * A), Large(), 2.2f);
		}
		return;
	}

	const float Mult = UEwigfelsComboComponent::GetComboMultiplier(Count);
	// Farbe steigt mit der Stufe: Gold → Türkis → Violett → Weißglut
	const FLinearColor Tier = Mult >= 3.f ? FLinearColor(1.f, 0.95f, 0.85f) : Mult >= 2.f ? FLinearColor(0.75f, 0.45f, 1.f)
		: Mult >= 1.5f ? HudAqua : HudGold;
	const float Pop = 1.f + 0.45f * FMath::Exp(-Since * 12.f);
	// Restzeit der Kombo als schrumpfender Bogen
	const float Left = FMath::Clamp(1.f - Since / FMath::Max(Combo->GetComboWindow(), 0.1f), 0.f, 1.f);

	Glow(C, S(30.f), S(36.f) * Pop, Tier, 0.25f + 0.4f * (Pop - 1.f));
	Ring(C, S(46.f), S(50.f), 0.f, 1.f, WithAlpha(HudNightEdge, 0.6f), WithAlpha(HudNightEdge, 0.6f));
	Ring(C, S(46.f), S(50.f), 0.f, Left, Tier, WithAlpha(Tier, 0.6f), true);
	TextC(FString::FromInt(Count), C.X, C.Y - S(4.f), FLinearColor::White, Large(), 2.1f * Pop);
	TextC(LOCTEXT("ComboHits", "Treffer").ToString(), C.X, C.Y + S(30.f), WithAlpha(Tier, 0.95f), Small(), 0.95f);
	if (Mult > 1.f)
	{
		const FText Rank = Mult >= 3.f ? LOCTEXT("ComboRank3", "Entfesselt") : Mult >= 2.f ? LOCTEXT("ComboRank2", "Sturm")
			: LOCTEXT("ComboRank1", "Wirbel");
		TextC(FString::Printf(TEXT("%s  x%s"), *Rank.ToString(), *FText::AsNumber(Mult).ToString()), C.X, C.Y - S(66.f), Tier, Medium(), 1.05f);
		Sparkles(C, S(58.f), Tier, Mult >= 2.f ? 7 : 4, 2.1f);
	}
}

void AEwigfelsHUD::DrawThreatWarning(AEwigfelsCharacter* Player)
{
	int32 Count = 0;
	bool bUnblockable = false;
	float Soonest = BIG_NUMBER;
	float Progress = 0.f;
	const FVector PlayerLoc = Player->GetActorLocation();
	for (TActorIterator<AEwigfelsEnemy> It(GetWorld()); It; ++It)
	{
		const AEwigfelsEnemy* Enemy = *It;
		const UEwigfelsCombatComponent* Combat = Enemy->GetCombat();
		if (!Enemy->IsTelegraphing() || !Combat || Combat->IsDead() || Combat->GetTeam() == EEwigfelsTeam::Player)
		{
			continue;
		}
		// Angriff gilt mir: direkt auf mich gezielt oder ohne Ziel und nah genug
		const AActor* Target = Enemy->GetThreatTarget();
		if (Target ? Target != Player : FVector::DistSquared(Enemy->GetActorLocation(), PlayerLoc) > FMath::Square(1500.f))
		{
			continue;
		}
		++Count;
		bUnblockable |= Enemy->IsThreatUnblockable();
		const float Remaining = Enemy->GetTelegraphRemaining();
		if (Remaining < Soonest)
		{
			Soonest = Remaining;
			const float Duration = Enemy->GetTelegraphDuration();
			Progress = Duration > KINDA_SMALL_NUMBER ? FMath::Clamp(1.f - Remaining / Duration, 0.f, 1.f) : 1.f;
		}
	}
	UpdateThreatSlowMotion(Count);
	if (Count == 0)
	{
		return;
	}
	const FVector Screen = Project(PlayerLoc + FVector(0.f, 0.f, 120.f));
	if (Screen.Z <= 0.f)
	{
		return;
	}
	const FVector2D C(Screen.X, Screen.Y);
	const FLinearColor Col = bUnblockable ? FLinearColor(1.f, 0.15f, 0.12f) : FLinearColor(1.f, 0.62f, 0.12f);
	// Pulsiert schneller, je näher der Schlag; Ring füllt sich bis zum Einschlag
	const float Pulse = 0.5f + 0.5f * FMath::Sin(Now() * (10.f + 14.f * Progress));
	const float R = S(20.f + 6.f * Progress);
	Glow(C, 0.f, R * 1.6f, Col, 0.45f + 0.35f * Pulse);
	Disc(C, R, FLinearColor(0.05f, 0.02f, 0.04f, 0.75f));
	Ring(C, R, R + S(3.5f), 0.f, Progress, Col, Col);
	TextC(bUnblockable ? TEXT("!!") : TEXT("!"), C.X, C.Y, FLinearColor(1.f, 0.95f, 0.85f), Large(), 1.15f);
	// Tasten-Tipp: orange = Schild, rot = Ausweichen
	const bool bPad = Player->IsUsingGamepad();
	const EAction Hint = bUnblockable ? EAction::Dodge : EAction::Shield;
	const float GH = S(26.f);
	Glyph(Hint, bPad, C.X - GlyphWidth(Hint, bPad, GH) * 0.5f, C.Y + R + S(20.f), GH);
	if (Count > 1)
	{
		TextC(FString::Printf(TEXT("x%d"), Count), C.X + R + S(16.f), C.Y - R, Col, Small(), 1.f);
	}
}

void AEwigfelsHUD::UpdateThreatSlowMotion(int32 ThreatCount)
{
	const bool bNewCluster = ThreatCount >= 2 && LastThreatCount < 2;
	LastThreatCount = ThreatCount;
	UWorld* World = GetWorld();
	if (!bNewCluster || !bThreatSlowMotion || !World || World->GetNetMode() != NM_Standalone)
	{
		return;
	}
	if (Now() - LastThreatSlowMo < 3.f || !FMath::IsNearlyEqual(UGameplayStatics::GetGlobalTimeDilation(World), 1.f))
	{
		return; // nicht zu oft, und nicht über die Reinklang-Zeitlupe
	}
	LastThreatSlowMo = Now();
	constexpr float Dilation = 0.5f;
	UGameplayStatics::SetGlobalTimeDilation(World, Dilation);
	FTimerHandle Restore;
	TWeakObjectPtr<UWorld> WeakWorld = World;
	// 0,25 s echte Zeit
	World->GetTimerManager().SetTimer(Restore, FTimerDelegate::CreateLambda([WeakWorld]()
	{
		if (UWorld* W = WeakWorld.Get())
		{
			UGameplayStatics::SetGlobalTimeDilation(W, 1.f);
		}
	}), 0.25f * Dilation, false);
}

void AEwigfelsHUD::DrawFloatingNumbers()
{
	const float T = Now();
	Numbers.RemoveAll([T](const FFloatingNumber& N) { return T - N.Start > 1.1f; });
	for (const FFloatingNumber& N : Numbers)
	{
		const float Age = T - N.Start;
		const FVector Screen = Project(N.Location);
		if (Screen.Z <= 0.f)
		{
			continue;
		}
		const float Pop = Age < 0.1f ? 1.f + (0.1f - Age) * 4.f : 1.f;
		FLinearColor C = N.Color;
		C.A = FMath::Clamp((1.1f - Age) / 0.4f, 0.f, 1.f);
		Text(N.Text, Screen.X + N.Drift.X * Age * UIScale, Screen.Y + N.Drift.Y * Age * UIScale, C, Medium(), N.Scale * Pop, true);
	}
}

// --- Hinweise ------------------------------------------------------------

void AEwigfelsHUD::DrawMessage(AEwigfelsCharacter* Player)
{
	FText Msg;
	FLinearColor Color;
	float Alpha = 0.f;
	if (Player->GetMessage(Msg, Color, Alpha))
	{
		const FVector2D P(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.3f);
		Glow(P, 0.f, S(90.f), Color, 0.25f * Alpha);
		Color.A = Alpha;
		TextC(Msg.ToString(), P.X, P.Y, Color, Large(), 1.3f);
	}
}

void AEwigfelsHUD::DrawBark(const AEwigfelsCharacter* Player)
{
	FText Speaker, Line;
	float Alpha = 0.f;
	if (!Player->GetBark(Speaker, Line, Alpha))
	{
		return;
	}
	const FString Who = Speaker.ToString() + TEXT(":  ");
	const FString What = Line.ToString();
	const UEwigfelsSettings* Set = UEwigfelsSettings::Get();
	const float Size = 1.05f * Set->SubtitleScale;
	const float WhoW = TextW(Who, Medium(), Size);
	const float W = WhoW + TextW(What, Medium(), Size);
	const float X = (Canvas->ClipX - W) * 0.5f;
	const float Y = Canvas->ClipY * 0.86f;
	const float H = S(18.f + 22.f * Set->SubtitleScale);
	if (Set->bSubtitleBackground)
	{
		RoundRect(X - S(18.f), Y - S(9.f), W + S(36.f), H, H * 0.5f, FLinearColor(0.03f, 0.01f, 0.06f, 0.6f * Alpha));
	}
	Text(Who, X, Y, WithAlpha(HudGold, Alpha), Medium(), Size);
	Text(What, X + WhoW, Y, FLinearColor(1.f, 1.f, 1.f, Alpha), Medium(), Size);
}

void AEwigfelsHUD::DrawInteractPrompt(AEwigfelsCharacter* Player)
{
	AActor* Focus = Player->GetFocusedInteractable();
	if (!Focus || !Focus->Implements<UEwigfelsInteractable>())
	{
		return;
	}
	const bool bPad = Player->IsUsingGamepad();
	const FString Prompt = IEwigfelsInteractable::Execute_GetInteractPrompt(Focus).ToString();
	if (Prompt.IsEmpty())
	{
		return; // gerade nichts zu tun (z. B. Figur ohne offenes Gespräch)
	}
	const float GH = S(30.f);
	const float GW = GlyphWidth(EAction::Interact, bPad, GH);
	const float W = GW + S(12.f) + TextW(Prompt, Medium(), 1.f) + S(28.f);
	const float H = S(46.f);
	const float X = (Canvas->ClipX - W) * 0.5f;
	const float Y = Canvas->ClipY * 0.63f;
	RoundRect(X, Y, W, H, H * 0.5f, HudNight);
	Glyph(EAction::Interact, bPad, X + S(8.f), Y + H * 0.5f, GH);
	TextC(Prompt, X + S(8.f) + GW + S(12.f) + (W - GW - S(28.f)) * 0.5f, Y + H * 0.5f, HudGold, Medium(), 1.f);
}

void AEwigfelsHUD::DrawSubtitles(AEwigfelsCharacter* Player)
{
	// Kino-Balken oben/unten
	const float Band = Canvas->ClipY * 0.09f;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.85f), 0.f, 0.f, Canvas->ClipX, Band);
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.85f), 0.f, Canvas->ClipY - Band, Canvas->ClipX, Band);

	if (DrawStoryDialogue(Player, Band))
	{
		return;
	}
	FEwigfelsDialogueLine Line;
	if (!Player->GetDialogueCamera()->GetCurrentLine(Line))
	{
		return;
	}
	const float K = UEwigfelsSettings::Get()->SubtitleScale;
	const float Y = Canvas->ClipY - Band - S(20.f + 70.f * K);
	Text(Line.Speaker.ToString(), Canvas->ClipX * 0.5f, Y, HudGold, Medium(), 1.1f * K, true);
	Text(Line.Text.ToString(), Canvas->ClipX * 0.5f, Y + S(30.f * K), FLinearColor::White, Medium(), 1.15f * K, true);
	const bool bPad = Player->IsUsingGamepad();
	const float GH = S(26.f);
	const float X = Canvas->ClipX - S(190.f);
	const float CY = Canvas->ClipY - Band * 0.5f;
	const float GW = Glyph(EAction::Interact, bPad, X, CY, GH);
	Text(LOCTEXT("Continue", "weiter").ToString(), X + GW + S(8.f), CY - S(9.f), FLinearColor(1.f, 1.f, 1.f, 0.75f), Small(), 1.f);
}

void AEwigfelsHUD::DrawHelp(AEwigfelsCharacter* Player)
{
	const bool bPad = Player->IsUsingGamepad();
	const float GH = S(26.f);
	if (!Player->IsHelpVisible())
	{
		// Controller: im Reisebuch zeigt Y die Steuerung
		float HintX = S(20.f);
		auto Hint = [&](EAction Action, const FText& Label)
		{
			HintX += Glyph(Action, bPad, HintX, S(30.f), GH) + S(8.f);
			Text(Label.ToString(), HintX, S(21.f), FLinearColor(1.f, 1.f, 1.f, 0.6f), Small(), 1.f);
			HintX += TextW(Label.ToString(), Small(), 1.f) + S(18.f);
		};
		if (bPad)
		{
			Hint(EAction::Journal, LOCTEXT("JournalHint", "Reisebuch"));
		}
		else
		{
			Hint(EAction::Help, LOCTEXT("HelpHint", "Steuerung"));
			Hint(EAction::Journal, LOCTEXT("QuestHint", "Aufträge"));
			Hint(EAction::Map, LOCTEXT("MapHint", "Karte"));
		}
		return;
	}
	struct FRow { EAction Action; FText Label; };
	const TArray<FRow> Rows = {
		{ EAction::Move,         LOCTEXT("HMove", "Laufen") },
		{ EAction::Jump,         LOCTEXT("HJump", "Springen") },
		{ EAction::Dodge,        LOCTEXT("HDodge", "Ausweichen") },
		{ EAction::Cast,         LOCTEXT("HCast", "Funkenstoß") },
		{ EAction::Shield,       LOCTEXT("HShield", "Schild (kurz vor Treffer = Konter)") },
		{ EAction::QuickSlots,   LOCTEXT("HQuick", "Siegel 1–6 wirken") },
		{ EAction::Sets,         LOCTEXT("HSets", "Zauber-Set wechseln") },
		{ EAction::Book,         LOCTEXT("HBook", "Zauberbuch: 4 Sets belegen") },
		{ EAction::LockOn,       LOCTEXT("HLock", "Ziel aufschalten") },
		{ EAction::Switch,       LOCTEXT("HSwitch", "Ziel wechseln") },
		{ EAction::Finisher,     LOCTEXT("HFinisher", "Finisher (Leiste voll)") },
		{ EAction::Interact,     LOCTEXT("HTalk", "Sprechen") },
		{ EAction::Journal,      LOCTEXT("HJournal", "Reisebuch: Aufträge, Karte und Tasche") },
		{ EAction::Help,         LOCTEXT("HHide", "Hilfe aus") },
	};
	const float RowH = S(34.f);
	const float W = S(440.f);
	const float H = S(58.f) + Rows.Num() * RowH + S(34.f);
	const float X = S(18.f), Y = S(18.f);
	RoundRect(X, Y, W, H, S(18.f), HudNight);
	RoundRect(X, Y, W, S(4.f), S(2.f), WithAlpha(HudGold, 0.7f));
	Text(LOCTEXT("HelpTitle", "Steuerung").ToString(), X + S(20.f), Y + S(14.f), HudGold, Medium(), 1.05f);
	float RowY = Y + S(60.f);
	const float Col = X + S(20.f);
	const float LabelX = X + S(190.f);
	for (const FRow& Row : Rows)
	{
		Glyph(Row.Action, bPad, Col, RowY + RowH * 0.5f - S(4.f), GH);
		Text(Row.Label.ToString(), LabelX, RowY + S(2.f), HudSoft, Small(), 1.f);
		RowY += RowH;
	}
	Text(LOCTEXT("HTip", "Tipp: einfrieren, dann Hammerglanz = Zerspringen").ToString(), Col, RowY + S(4.f), WithAlpha(HudAqua, 0.9f), Small(), 0.9f);
}

// --- Zauberbuch ----------------------------------------------------------

TArray<FString> AEwigfelsHUD::Wrap(const FString& Str, UFont* Font, float Scale, float MaxWidth, int32 MaxLines)
{
	TArray<FString> Words;
	Str.ParseIntoArrayWS(Words);
	TArray<FString> Lines;
	FString Line;
	for (const FString& Word : Words)
	{
		const FString Try = Line.IsEmpty() ? Word : Line + TEXT(" ") + Word;
		if (!Line.IsEmpty() && TextW(Try, Font, Scale) > MaxWidth)
		{
			Lines.Add(Line);
			Line = Word;
			if (Lines.Num() == MaxLines)
			{
				Lines.Last() += TEXT(" …");
				return Lines;
			}
		}
		else
		{
			Line = Try;
		}
	}
	if (!Line.IsEmpty() && Lines.Num() < MaxLines)
	{
		Lines.Add(Line);
	}
	return Lines;
}

#undef LOCTEXT_NAMESPACE
