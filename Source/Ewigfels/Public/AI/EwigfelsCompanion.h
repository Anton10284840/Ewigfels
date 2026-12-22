// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "AI/EwigfelsEnemy.h"
#include "EwigfelsCompanion.generated.h"

class UEwigfelsAppearanceComponent;

/** Wozu der Begleiter gerade etwas sagt (Schlüssel in Content/Data/World/Begleiter.json). */
UENUM()
enum class EEwigfelsBark : uint8
{
	Start,
	Kill,
	PlayerLow,
	Down,
	Up,
	Won,
	Count UMETA(Hidden)
};

/** Eintrag aus Content/Data/World/Begleiter.json. */
struct EWIGFELS_API FEwigfelsCompanionDef
{
	FName Id;
	FName Creature;
	FName LookMission;
	FName LookNpc;
	TArray<FText> Barks[static_cast<int32>(EEwigfelsBark::Count)];

	static bool Parse(const FString& JsonText, TArray<FEwigfelsCompanionDef>& Out, FString& OutError);
	static const FEwigfelsCompanionDef* Find(FName Id);
};

/**
 * Begleiter mit eigener Kampf-KI (GDD: 1 aktiver Begleiter). Nutzt Kampf, Zauber und Steuerung der Gegner, steht aber auf der
 * Seite des Spielers: folgt ihm, greift an, was er sieht, und ruft ihm etwas zu. Fällt nie ganz: kniet kurz und steht wieder auf.
 */
UCLASS()
class EWIGFELS_API AEwigfelsCompanion : public AEwigfelsEnemy
{
	GENERATED_BODY()

public:
	AEwigfelsCompanion(const FObjectInitializer& ObjectInitializer);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Holt den Begleiter zu diesem Spieler (oder gibt den vorhandenen zurück). Nur Server. */
	static AEwigfelsCompanion* Join(AActor* Player, FName Id, const FVector& Location);

	/** Der Begleiter dieses Spielers, sonst nullptr. */
	static AEwigfelsCompanion* FindFor(const AActor* Player);

	/** Erschöpft: kniet und wird in Ruhe gelassen. */
	bool IsDown() const { return DownUntil > 0.f; }

	/** Nur Server. bForce übergeht die Pause zwischen zwei Zurufen. */
	void Bark(EEwigfelsBark Kind, bool bForce = false);

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI")
	TObjectPtr<UEwigfelsAppearanceComponent> Appearance;

	UPROPERTY(Replicated)
	FName CompanionId;

	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_Bark(uint8 Kind, uint8 Index);

private:
	void ApplyLook();
	void UpdateFight();
	void CatchUp(const AActor* Player);

	float DownUntil = 0.f;
	float NextBark = 0.f;
	float NextCheck = 0.f;
	float FarSince = -1.f;
	int32 LastFoes = 0;
	int32 LastBark = INDEX_NONE;
	bool bPlayerWasLow = false;
};
