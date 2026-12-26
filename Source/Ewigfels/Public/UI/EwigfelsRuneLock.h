// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/LocalPlayerSubsystem.h"
#include "EwigfelsRuneLock.generated.h"

class SEwigfelsRuneLockWidget;
class UEwigfelsSpellCasterComponent;
class UEwigfelsSpellTargetComponent;

/** Die Rune im Schloss: ein Weg über ein 4×4-Punkteraster, der Strich für Strich nachgezeichnet wird. Reine Logik (getestet). */
struct EWIGFELS_API FEwigfelsRunePuzzle
{
	static constexpr int32 GridSize = 4;
	static constexpr int32 MaxMistakes = 3;

	TArray<FIntPoint> Path;
	/** Index des Punkts, an dem die Hand gerade ist. */
	int32 Reached = 0;
	int32 Mistakes = 0;

	/** Gleicher Seed = gleiche Rune. Kein Punkt kommt zweimal vor. */
	void Make(int32 Seed, int32 Strokes);

	/** Strich in eine Richtung (±1,0) oder (0,±1), Y nach unten. true = richtig. Falsch: von vorn. */
	bool Stroke(const FIntPoint& Direction);

	bool IsSolved() const { return Path.Num() > 1 && Reached == Path.Num() - 1; }
	bool IsFailed() const { return Mistakes >= MaxMistakes; }
};

/**
 * Klinkenzauber: Fenster zum Nachzeichnen der Rune, je lokalem Spieler eines. Die Rune leuchtet kurz auf, dann zeichnet man sie nach:
 * mit gedrückter Maustaste, WASD/Pfeiltasten, Steuerkreuz oder linkem Stick. Nach drei Fehlern geht das Fenster zu.
 */
UCLASS()
class EWIGFELS_API UEwigfelsRuneLockSubsystem : public ULocalPlayerSubsystem
{
	GENERATED_BODY()

public:
	virtual void Deinitialize() override;

	void Open(UEwigfelsSpellCasterComponent* InHands, UEwigfelsSpellTargetComponent* InLock);
	/** Beliebige Rune nachzeichnen lassen (Missionen). InOnSolved läuft nur beim Gelingen, nach dem Schließen. */
	void OpenRune(int32 Seed, int32 Strokes, TFunction<void()> InOnSolved);
	void Close();

	void Stroke(const FIntPoint& Direction);

	const FEwigfelsRunePuzzle& GetPuzzle() const { return Puzzle; }
	/** Echtzeit, bis zu der die ganze Rune zu sehen ist. */
	double GetPreviewEnd() const { return PreviewEnd; }

private:
	void ShowPreview();

	FEwigfelsRunePuzzle Puzzle;
	TFunction<void()> OnSolved;
	double PreviewEnd = 0.0;
	TSharedPtr<SEwigfelsRuneLockWidget> Widget;
};
