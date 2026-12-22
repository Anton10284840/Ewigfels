// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "EwigfelsHandShieldComponent.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Leuchtender Schild VOR der Figur, aus der linken Hand gespannt (Schutz = blau). Nur Optik, jeder Rechner baut ihn selbst.
 * Aufbau aus Grundformen: halbdurchsichtige Scheibe, heller Sechseck-Rahmen, kleineres Runen-Sechseck (dreht sich),
 * Lichtfaden Hand → Schild, echtes Punktlicht. Aufklappen mit Überschwinger, Treffer/Parade lassen ihn aufblitzen.
 * Tickt nur, solange er sichtbar ist oder animiert.
 */
UCLASS(ClassGroup = (Ewigfels))
class EWIGFELS_API UEwigfelsHandShieldComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UEwigfelsHandShieldComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Schild auf/ab. Farbe = Kategorie Schutz, falls nicht anders angegeben. */
	void SetShieldUp(bool bUp, const FLinearColor& Color = ProtectColor);

	/** Aufblitzen: 0.4 = geblockter Treffer, 1 = perfekte Parade. */
	void Pulse(float Strength);

	bool IsShown() const { return Open > 0.f || bWantUp; }

	/** Kategorie-Farbe Schutz (blau). */
	static const FLinearColor ProtectColor;

	/** Abstand vor der Figur (cm), Höhe über der Kapselmitte, Radius des Schilds. */
	UPROPERTY(EditAnywhere, Category = "Ewigfels|Schild")
	float Forward = 70.f;

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Schild")
	float Height = 30.f;

	UPROPERTY(EditAnywhere, Category = "Ewigfels|Schild")
	float Radius = 62.f;

private:
	void Build();
	UStaticMeshComponent* MakePart(FName Shape, USceneComponent* Parent, float Glow, float Opacity);
	void LayoutHexagon(const TArray<TObjectPtr<UStaticMeshComponent>>& Edges, float HexRadius, float Thickness);
	FVector GetHandLocation() const;
	void ApplyVisuals(float GlowBoost);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Face;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> InnerRing;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Disc;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Rim;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Runes;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Tether;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Mats;

	/** Grundhelligkeit je Material (gleiche Reihenfolge wie Mats). */
	TArray<float> BaseGlow;
	TArray<float> BaseOpacity;

	FLinearColor ShieldColor = ProtectColor;
	bool bBuilt = false;
	bool bWantUp = false;
	float Open = 0.f;      // 0 = zu, 1 = offen
	float Clock = 0.f;
	float PulseAmount = 0.f;
};
