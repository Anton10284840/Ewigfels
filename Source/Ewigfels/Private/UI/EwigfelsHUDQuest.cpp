// Copyright Ewigfels. Alle Rechte vorbehalten.
//
// Story-Anzeige des HUD: verfolgte Mission mit Zielen (oben rechts), Wegpunkt, Übungs-Tasten, Einblendung bei
// Beginn/Abschluss mit Belohnung und das Gespräch mit Antwort-Auswahl.

#include "UI/EwigfelsHUD.h"
#include "Character/EwigfelsCharacter.h"
#include "Dialogue/EwigfelsDialogueRunnerComponent.h"
#include "Quest/EwigfelsQuestSubsystem.h"
#include "UI/EwigfelsJournal.h"
#include "World/EwigfelsMissionData.h"
#include "World/EwigfelsMissionDirector.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
#include "Settings/EwigfelsSettings.h"

#define LOCTEXT_NAMESPACE "EwigfelsHUDQuest"

namespace
{
	const FLinearColor QuestGold(1.f, 0.72f, 0.36f);
	const FLinearColor QuestNight(0.012f, 0.014f, 0.022f, 0.78f);
	const FLinearColor QuestSoft(0.94f, 0.94f, 1.f);
	const FLinearColor QuestAqua(0.3f, 0.85f, 1.f);
	const FLinearColor QuestDone(0.55f, 1.f, 0.65f);

	FLinearColor QuestAlpha(const FLinearColor& C, float A) { return FLinearColor(C.R, C.G, C.B, C.A * A); }
}

bool AEwigfelsHUD::DrawStoryDialogue(AEwigfelsCharacter* Player, float Band)
{
	const UEwigfelsDialogueRunnerComponent* Runner = Player->GetDialogueRunner();
	if (!Runner || !Runner->IsActive())
	{
		return false;
	}
	UFont* Font = GEngine->GetMediumFont();
	const FEwigfelsDialogueView& View = Runner->GetView();
	const bool bPad = Player->IsUsingGamepad();
	const float CX = Canvas->ClipX * 0.5f;
	const float MaxW = FMath::Min(Canvas->ClipX * 0.62f, S(1100.f));
	const UEwigfelsSettings* Set = UEwigfelsSettings::Get();
	const float K = Set->SubtitleScale;
	const float LineH = S(32.f * K);
	const float ChoiceH = S(42.f);

	const TArray<FString> Lines = Wrap(View.Text.ToString(), Font, 1.15f * K, MaxW, 5);
	const int32 ChoiceCount = View.Choices.Num();
	float Y = Canvas->ClipY - Band - S(28.f) - ChoiceCount * ChoiceH - (ChoiceCount > 0 ? S(14.f) : 0.f) - Lines.Num() * LineH - S(34.f * K);
	if (Set->bSubtitleBackground)
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), CX - MaxW * 0.5f - S(40.f), Y - S(14.f), MaxW + S(80.f), Canvas->ClipY - Band - Y + S(14.f));
	}

	Text(View.Speaker.ToString(), CX, Y, View.bPlayerSpeaks ? QuestAqua : QuestGold, Font, 1.1f * K, true);
	Y += S(34.f * K);
	for (const FString& Line : Lines)
	{
		Text(Line, CX, Y, FLinearColor::White, Font, 1.15f * K, true);
		Y += LineH;
	}
	Y += S(14.f);
	for (int32 i = 0; i < ChoiceCount; ++i)
	{
		const bool bSelected = i == View.Selected;
		const float H = ChoiceH - S(6.f);
		const float X = CX - MaxW * 0.5f;
		RoundRect(X, Y, MaxW, H, H * 0.5f, bSelected ? FLinearColor(0.09f, 0.075f, 0.05f, 0.95f) : QuestNight);
		const FVector2D Dot(X + H * 0.5f, Y + H * 0.5f);
		Disc(Dot, S(13.f), bSelected ? QuestGold : QuestAlpha(QuestSoft, 0.25f));
		TextC(FString::FromInt(i + 1), Dot.X, Dot.Y, bSelected ? FLinearColor(0.1f, 0.05f, 0.2f) : QuestSoft, GEngine->GetSmallFont(), 1.f);
		const TArray<FString> Choice = Wrap(View.Choices[i].ToString(), Font, 1.f, MaxW - H - S(24.f), 1);
		Text(Choice.Num() > 0 ? Choice[0] : FString(), X + H + S(8.f), Y + H * 0.5f - S(11.f), bSelected ? FLinearColor::White : QuestSoft, Font, 1.f);
		Y += ChoiceH;
	}

	// Bedienung im unteren Balken
	const float GH = S(26.f);
	const float CY = Canvas->ClipY - Band * 0.5f;
	const EAction Confirm = bPad ? EAction::Confirm : EAction::Interact;
	const FString Label = (ChoiceCount > 0 ? LOCTEXT("Take", "antworten") : LOCTEXT("Next", "weiter")).ToString();
	float X = Canvas->ClipX - S(40.f) - TextW(Label, GEngine->GetSmallFont(), 1.f) - S(8.f) - GlyphWidth(Confirm, bPad, GH);
	Text(Label, X + Glyph(Confirm, bPad, X, CY, GH) + S(8.f), CY - S(9.f), QuestAlpha(QuestSoft, 0.8f), GEngine->GetSmallFont(), 1.f);
	if (ChoiceCount > 0)
	{
		const FString Browse = LOCTEXT("Browse", "wählen").ToString();
		X -= S(30.f) + TextW(Browse, GEngine->GetSmallFont(), 1.f) + S(8.f) + GlyphWidth(EAction::Cards, bPad, GH);
		Text(Browse, X + Glyph(EAction::Cards, bPad, X, CY, GH) + S(8.f), CY - S(9.f), QuestAlpha(QuestSoft, 0.8f), GEngine->GetSmallFont(), 1.f);
	}
	return true;
}

void AEwigfelsHUD::DrawStory(AEwigfelsCharacter* Player)
{
	const UGameInstance* GI = GetGameInstance();
	const UEwigfelsQuestSubsystem* Quests = GI ? GI->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr;
	AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld());
	if (!Quests || !Director)
	{
		return;
	}
	if (Director->IsMissionActive())
	{
		DrawWaypoints(Player, *Quests, *Director);
		if (Director->IsTutorialOpen())
		{
			DrawTutorialKeys(Player, Director->GetTutorialMask());
		}
	}
	DrawTracker(*Quests);
	DrawMissionBanner(*Director);
}

void AEwigfelsHUD::DrawTracker(const UEwigfelsQuestSubsystem& Quests)
{
	const FName QuestId = Quests.GetTrackedQuest();
	if (QuestId.IsNone())
	{
		return;
	}
	if (QuestId != TrackerQuest)
	{
		FEwigfelsQuestDef Def;
		Quests.GetQuestDefinition(QuestId, Def);
		TrackerQuest = QuestId;
		TrackerTitle = Def.Title;
	}
	UFont* Font = GEngine->GetMediumFont();
	UFont* SmallFont = GEngine->GetSmallFont();
	const float W = S(400.f);
	const float X = Canvas->ClipX - W - S(24.f);
	const float Inner = W - S(66.f);

	struct FRow { TArray<FString> Lines; bool bDone = false; bool bOptional = false; };
	TArray<FRow> Rows;
	int32 LineCount = 0;
	if (FEwigfelsMissionDef::Find(QuestId))
	{
		for (const FEwigfelsObjectiveView& Objective : Quests.GetCurrentObjectives(QuestId))
		{
			FRow& Row = Rows.AddDefaulted_GetRef();
			FString Label = Objective.Text.ToString();
			if (Objective.Required > 1)
			{
				Label += FString::Printf(TEXT("  %d/%d"), Objective.Current, Objective.Required);
			}
			Row.Lines = Wrap(Label, SmallFont, 1.05f, Inner, 3);
			Row.bDone = Objective.bDone;
			Row.bOptional = Objective.bOptional;
			LineCount += Row.Lines.Num();
		}
	}
	else
	{
		FRow& Row = Rows.AddDefaulted_GetRef();
		Row.Lines.Add(LOCTEXT("Wip", "Diese Mission ist noch im Bau").ToString());
		Row.bOptional = true;
		LineCount = 1;
	}
	if (Rows.Num() == 0)
	{
		return; // Etappe wechselt gerade
	}
	const TArray<FString> Title = Wrap(TrackerTitle.ToString(), Font, 1.05f, W - S(40.f), 2);
	const float LineH = S(24.f);
	const float H = S(28.f) + Title.Num() * S(28.f) + LineCount * LineH + Rows.Num() * S(8.f);
	float Y = S(24.f);
	RoundRect(X, Y, W, H, S(16.f), QuestNight);
	RoundRect(X, Y, W, S(4.f), S(2.f), QuestAlpha(QuestGold, 0.7f));
	Y += S(14.f);
	for (const FString& Line : Title)
	{
		Text(Line, X + S(20.f), Y, QuestGold, Font, 1.05f);
		Y += S(28.f);
	}
	Y += S(4.f);
	for (const FRow& Row : Rows)
	{
		const FVector2D Dot(X + S(30.f), Y + S(10.f));
		if (Row.bDone)
		{
			Disc(Dot, S(6.f), QuestDone);
		}
		else
		{
			Ring(Dot, S(4.5f), S(6.5f), 0.f, 1.f, QuestGold, QuestGold);
		}
		const FLinearColor Color = Row.bDone ? QuestAlpha(QuestDone, 0.7f) : (Row.bOptional ? QuestAlpha(QuestSoft, 0.7f) : QuestSoft);
		for (const FString& Line : Row.Lines)
		{
			Text(Line, X + S(46.f), Y, Color, SmallFont, 1.05f);
			Y += LineH;
		}
		Y += S(8.f);
	}
}

void AEwigfelsHUD::DrawWaypoints(AEwigfelsCharacter* Player, const UEwigfelsQuestSubsystem& Quests, const AEwigfelsMissionDirector& Director)
{
	for (const FName& Marker : Quests.GetTrackedMarkers())
	{
		FVector Location;
		if (!Director.GetMarkerLocation(Marker, Location))
		{
			continue;
		}
		DrawWaypoint(Player, Location, QuestGold);
	}
}

void AEwigfelsHUD::DrawWaypoint(AEwigfelsCharacter* Player, const FVector& Location, const FLinearColor& Color)
{
	const float Meters = FVector::Dist(Location, Player->GetActorLocation()) / 100.f;
	const FVector Screen = Project(Location, false);
	const bool bBehind = Screen.Z <= 0.f;
	// Außerhalb des Bildes: am Rand festhalten, hinter der Kamera gespiegelt am unteren Rand
	const float EdgeX = S(70.f), EdgeTop = S(90.f), EdgeBottom = S(230.f);
	FVector2D P(Screen.X, Screen.Y);
	if (bBehind)
	{
		P = FVector2D(Canvas->ClipX - Screen.X, Canvas->ClipY);
	}
	P.X = FMath::Clamp(P.X, EdgeX, Canvas->ClipX - EdgeX);
	P.Y = FMath::Clamp(P.Y, EdgeTop, Canvas->ClipY - EdgeBottom);
	const float Pulse = 0.5f + 0.5f * FMath::Sin(Now() * 3.f);
	Glow(P, S(9.f), S(14.f), Color, 0.35f + 0.25f * Pulse);
	Ring(P, S(6.f), S(9.f), 0.f, 1.f, Color, Color);
	Disc(P, S(3.f), FLinearColor::White);
	if (Meters > 4.f)
	{
		TextC(FString::Printf(TEXT("%.0f m"), Meters), P.X, P.Y + S(24.f), QuestSoft, GEngine->GetSmallFont(), 1.f);
	}
}

void AEwigfelsHUD::DrawCompass(AEwigfelsCharacter* Player)
{
	const APlayerController* PC = GetOwningPlayerController();
	const UEwigfelsJournalSubsystem* Journal = PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetSubsystem<UEwigfelsJournalSubsystem>() : nullptr;
	const FVector Here = Player->GetActorLocation();
	const TOptional<FVector> Pin = Journal ? Journal->GetPin() : TOptional<FVector>();
	if (Pin.IsSet())
	{
		DrawWaypoint(Player, Pin.GetValue(), QuestAqua);
	}
	if (!PC || !PC->PlayerCameraManager || !UEwigfelsSettings::Get()->bCompass)
	{
		return;
	}
	const float View = FEwigfelsMapMath::Heading(PC->PlayerCameraManager->GetCameraRotation().Vector());
	const float CX = Canvas->ClipX * 0.5f, CY = S(40.f);
	const float Half = S(300.f);
	constexpr float Range = 80.f; // Grad links und rechts der Mitte
	UFont* Font = GEngine->GetMediumFont();
	auto Place = [&](float Heading, float& X)
	{
		const float Off = FMath::FindDeltaAngleDegrees(View, Heading);
		X = CX + Off / Range * Half;
		return FMath::Clamp((Range - FMath::Abs(Off)) / 22.f, 0.f, 1.f); // zu den Rändern hin ausblenden
	};
	RoundRect(CX - Half - S(20.f), CY - S(20.f), Half * 2.f + S(40.f), S(40.f), S(20.f), QuestAlpha(QuestNight, 0.85f));

	const FText Names[] = { LOCTEXT("N", "N"), LOCTEXT("NE", "NO"), LOCTEXT("E", "O"), LOCTEXT("SE", "SO"), LOCTEXT("S", "S"), LOCTEXT("SW", "SW"), LOCTEXT("W", "W"), LOCTEXT("NW", "NW") };
	for (int32 Deg = 0; Deg < 360; Deg += 15)
	{
		float X = 0.f;
		const float A = Place(static_cast<float>(Deg), X);
		if (A <= 0.f)
		{
			continue;
		}
		if (Deg % 45 == 0)
		{
			const bool bMain = Deg % 90 == 0;
			TextC(Names[Deg / 45].ToString(), X, CY, QuestAlpha(Deg == 0 ? QuestGold : QuestSoft, A * (bMain ? 1.f : 0.75f)), Font, bMain ? 1.35f : 1.f);
		}
		else
		{
			DrawRect(QuestAlpha(QuestSoft, 0.35f * A), X - S(1.f), CY - S(5.f), S(2.f), S(10.f));
		}
	}
	// Mitte
	DrawRect(QuestAlpha(QuestGold, 0.9f), CX - S(1.5f), CY + S(14.f), S(3.f), S(8.f));

	auto Target = [&](const FVector& Spot, const FLinearColor& Color)
	{
		const float Off = FMath::Clamp(FMath::FindDeltaAngleDegrees(View, FEwigfelsMapMath::Heading(Spot - Here)), -Range, Range); // außerhalb: am Rand festhalten
		const FVector2D P(CX + Off / Range * Half, CY + S(20.f));
		Glow(P, S(5.f), S(9.f), Color, 0.5f);
		Disc(P, S(6.f), Color);
		Disc(P, S(2.5f), FLinearColor::White);
	};
	const UEwigfelsQuestSubsystem* Quests = GetGameInstance() ? GetGameInstance()->GetSubsystem<UEwigfelsQuestSubsystem>() : nullptr;
	const AEwigfelsMissionDirector* Director = AEwigfelsMissionDirector::Find(GetWorld());
	if (Quests && Director && Director->IsMissionActive())
	{
		for (const FName& Marker : Quests->GetTrackedMarkers())
		{
			FVector Spot;
			if (Director->GetMarkerLocation(Marker, Spot)) { Target(Spot, QuestGold); }
		}
	}
	if (Pin.IsSet())
	{
		Target(Pin.GetValue(), QuestAqua);
	}
}

void AEwigfelsHUD::DrawTutorialKeys(AEwigfelsCharacter* Player, uint8 Mask)
{
	struct FKeyHint { EAction Action; FText Label; };
	const FKeyHint Keys[] = {
		{ EAction::Move,  LOCTEXT("Move", "Laufen") },
		{ EAction::Jump,  LOCTEXT("Jump", "Springen") },
		{ EAction::Dodge, LOCTEXT("Dodge", "Ausweichen") },
	};
	const bool bPad = Player->IsUsingGamepad();
	UFont* Font = GEngine->GetMediumFont();
	const float GH = S(32.f), H = S(54.f), Gap = S(16.f);
	float Total = -Gap;
	float Widths[3];
	for (int32 i = 0; i < 3; ++i)
	{
		Widths[i] = S(40.f) + GlyphWidth(Keys[i].Action, bPad, GH) + TextW(Keys[i].Label.ToString(), Font, 1.f);
		Total += Widths[i] + Gap;
	}
	float X = (Canvas->ClipX - Total) * 0.5f;
	const float Y = Canvas->ClipY * 0.74f;
	for (int32 i = 0; i < 3; ++i)
	{
		const bool bDone = (Mask & (1 << i)) != 0;
		RoundRect(X, Y, Widths[i], H, H * 0.5f, bDone ? FLinearColor(0.05f, 0.25f, 0.14f, 0.85f) : QuestNight);
		const float GW = Glyph(Keys[i].Action, bPad, X + S(14.f), Y + H * 0.5f, GH);
		Text(Keys[i].Label.ToString(), X + S(24.f) + GW, Y + H * 0.5f - S(11.f), bDone ? QuestDone : QuestSoft, Font, 1.f);
		X += Widths[i] + Gap;
	}
}

void AEwigfelsHUD::DrawMissionBanner(AEwigfelsMissionDirector& Director)
{
	float Age = 0.f;
	const FEwigfelsMissionBanner* Banner = Director.GetBanner(Age);
	if (!Banner)
	{
		return;
	}
	const float A = FMath::Clamp(Age / 0.5f, 0.f, 1.f) * FMath::Clamp((Banner->Seconds - Age) / 0.7f, 0.f, 1.f);
	UFont* Font = GEngine->GetMediumFont();
	const float W = S(720.f);
	const float H = S(128.f) + Banner->Lines.Num() * S(34.f);
	const float CX = Canvas->ClipX * 0.5f;
	const float Y = Canvas->ClipY * 0.36f - (1.f - A) * S(16.f);
	Glow(FVector2D(CX, Y + H * 0.5f), 0.f, S(420.f), Banner->bComplete ? QuestGold : FLinearColor(0.45f, 0.2f, 0.9f), 0.3f * A);
	RoundRect(CX - W * 0.5f, Y, W, H, S(24.f), QuestAlpha(QuestNight, A));
	RoundRect(CX - W * 0.5f, Y, W, S(4.f), S(2.f), QuestAlpha(QuestGold, A));
	TextC(Banner->Kicker.ToString(), CX, Y + S(32.f), QuestAlpha(QuestAqua, A), Font, 1.f);
	TextC(Banner->Title.ToString(), CX, Y + S(74.f), QuestAlpha(QuestGold, A), GEngine->GetLargeFont(), 1.3f);
	for (int32 i = 0; i < Banner->Lines.Num(); ++i)
	{
		// Belohnungen nacheinander aufblenden
		const float LineAlpha = A * FMath::Clamp((Age - 0.8f - i * 0.35f) / 0.4f, 0.f, 1.f);
		TextC(Banner->Lines[i].ToString(), CX, Y + S(122.f) + i * S(34.f), QuestAlpha(QuestSoft, LineAlpha), Font, 1.05f);
	}
	if (Banner->bComplete)
	{
		Sparkles(FVector2D(CX, Y + S(74.f)), S(250.f), QuestAlpha(QuestGold, A), 14, 3.f);
	}
}

#undef LOCTEXT_NAMESPACE
