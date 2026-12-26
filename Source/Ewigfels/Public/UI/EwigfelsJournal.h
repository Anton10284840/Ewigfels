// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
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
	/** Kantenlänge eines Nebelfelds und Sichtweite in cm. */
	static constexpr float Cell = 1000.f;
	static constexpr float Sight = 4000.f;
	/** Deckt die Felder rund um einen Ort auf. */
	static void See(TSet<FIntPoint>& Known, const FVector& World);
	static bool IsKnown(const TSet<FIntPoint>& Known, const FVector& World);
	/** Legt Nebel über alles Unbekannte im Kartenbild. */
	static void Fog(TArray<FColor>& Pixels, int32 Size, const FVector2D& Center, float Extent, const TSet<FIntPoint>& Known);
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

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	bool Open(EPage Page);
	/** Laden aus Laeden.json: Seiten Kaufen und Verkaufen statt Aufträge, Karte und Tasche. */
	bool OpenShop(FName ShopId);
	FName GetShop() const { return Shop; }
	void Close();
	/** Controller: Y blendet die Steuerung ein (die View-Taste öffnet das Reisebuch). */
	void CloseAndShowHelp();
	/** Menü-Taste am Controller: vom Reisebuch ins Pausenmenü. */
	void CloseAndOpenPause();
	bool IsOpen() const { return Widget.IsValid(); }
	void ShowPage(EPage Page);

	/** Eigene Markierung: steht auf der Karte, im Kompass und als Wegpunkt in der Welt. */
	const TOptional<FVector>& GetPin() const { return Pin; }
	void SetPin(const FVector2D& World);
	void ClearPin() { Pin.Reset(); }

	/** Ziel der Schnellreise: bekannter Ort dieser Karte oder (To gesetzt) der Weg in eine andere, schon besuchte. */
	struct FStop { FText Name; FVector Location; float Yaw = 0.f; FName To; };
	TArray<FStop> GetStops() const;
	/** Nicht im Auftrag, nicht im Koop und nicht, solange ein Gegner in der Nähe ist. */
	bool CanTravel() const;
	/** Schließt das Reisebuch und bringt die Figur hin. */
	bool Travel(const FStop& Stop);
	/** Setzt die Markierung genau auf den Ort. */
	void SetPinAt(const FStop& Stop) { Pin = Stop.Location + FVector(0.0, 0.0, 120.0); }

	UTexture2D* GetMap() const { return Map; }
	FVector2D GetMapCenter() const { return MapCenter; }
	/** Kantenlänge des Kartenausschnitts in cm. */
	static constexpr float MapExtent = 24000.f;

private:
	APlayerController* GetPC() const;
	void DrawMap();
	TSet<FIntPoint>* GetKnown() const;
	/** Jede Sekunde: aufdecken, was die Figur gerade sieht. */
	bool LookAround(float);

	FTSTicker::FDelegateHandle LookTicker;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Map;

	FVector2D MapCenter = FVector2D::ZeroVector;
	TOptional<FVector> Pin;
	FName Shop;
	TSharedPtr<SEwigfelsJournalWidget> Widget;
};
