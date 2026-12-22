// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/LocalPlayerSubsystem.h"
#include "EwigfelsJournal.generated.h"

class SEwigfelsJournalWidget;
class UTexture2D;

/** Himmelsrichtungen und Kartenmaße: Osten = +X, Norden = -Y (wie im Dorfplan). */
struct EWIGFELS_API FEwigfelsMapMath
{
	static const FLinearColor Paper;

	/** Kompass-Grad einer Richtung: 0 = Norden, 90 = Osten. */
	static float Heading(const FVector& Direction);
	/** Weltpunkt als Anteil 0–1 des Kartenbilds (0,0 = Nordwesten). */
	static FVector2D ToMap(const FVector& World, const FVector2D& Center, float Extent);
	static FVector2D ToWorld(const FVector2D& Map, const FVector2D& Center, float Extent);
	/** Zeichnet das Bild der Karte: Tinte auf Pergament. Colors = Farben von oben, Heights = Höhe in cm. */
	static void Ink(const TArray<FColor>& Colors, const TArray<float>& Heights, int32 Size, TArray<FColor>& Out);
};

/**
 * Reisebuch: Aufträge (J) und Karte (M), am Controller über die View-Taste. Hält das Spiel an (nur Einzelspiel).
 * Die Karte entsteht beim Öffnen aus der echten Umgebung (Aufnahme von oben), braucht also keine eigenen Bilder.
 */
UCLASS()
class EWIGFELS_API UEwigfelsJournalSubsystem : public ULocalPlayerSubsystem
{
	GENERATED_BODY()

public:
	enum class EPage : uint8 { Quests, Map, Bag, Buy, Sell };

	virtual void Deinitialize() override;

	bool Open(EPage Page);
	/** Laden aus Laeden.json: Seiten Kaufen und Verkaufen statt Aufträge, Karte und Tasche. */
	bool OpenShop(FName ShopId);
	FName GetShop() const { return Shop; }
	void Close();
	/** Controller: Y blendet die Steuerung ein (die View-Taste öffnet das Reisebuch). */
	void CloseAndShowHelp();
	bool IsOpen() const { return Widget.IsValid(); }
	void ShowPage(EPage Page);

	/** Eigene Markierung: steht auf der Karte, im Kompass und als Wegpunkt in der Welt. */
	const TOptional<FVector>& GetPin() const { return Pin; }
	void SetPin(const FVector2D& World);
	void ClearPin() { Pin.Reset(); }

	UTexture2D* GetMap() const { return Map; }
	FVector2D GetMapCenter() const { return MapCenter; }
	/** Kantenlänge des Kartenausschnitts in cm. */
	static constexpr float MapExtent = 24000.f;

private:
	APlayerController* GetPC() const;
	void DrawMap();

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Map;

	FVector2D MapCenter = FVector2D::ZeroVector;
	TOptional<FVector> Pin;
	FName Shop;
	TSharedPtr<SEwigfelsJournalWidget> Widget;
};
