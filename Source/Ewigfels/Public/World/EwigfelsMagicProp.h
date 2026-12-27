// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EwigfelsMagicProp.generated.h"

class UStaticMesh;
class UStaticMeshComponent;

/** Wie sich ein verzaubertes Ding bewegt. Werte: Scripts/Python/kesselbrunn_plan.py, BEWEGUNG. */
UENUM(BlueprintType)
enum class EEwigfelsMagicMotion : uint8
{
	Schweben,	// treibt auf der Stelle: Lampions, Bücher, Teekanne
	Tanzen,		// schwingt an der Aufhängung, ab und zu eine Pirouette: Ladenschilder
	Ruehren,	// dreht sich um die Kesselmitte: Löffel
	Fegen,		// geht hin und her und wippt: Besen
	Kreisen,	// fliegt im Kreis: Papiervögel
	Drehen		// Windrad
};

/** Verzaubertes Ding, das sich von selbst bewegt. Reine Optik: läuft auf jedem Rechner für sich, nichts wird repliziert. */
UCLASS()
class EWIGFELS_API AEwigfelsMagicProp : public AActor
{
	GENERATED_BODY()

public:
	AEwigfelsMagicProp();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Vom Karten-Skript aufgerufen. Amount: Grad oder cm, Radius: cm. */
	UFUNCTION(BlueprintCallable, Category = "Ewigfels|Welt")
	void Setup(UStaticMesh* InMesh, EEwigfelsMagicMotion InMotion, float InAmount, float InSpeed, float InRadius);

	/** Lage gegenüber dem Ruhepunkt nach Time Sekunden. */
	static FTransform Pose(EEwigfelsMagicMotion InMotion, float InAmount, float InSpeed, float InRadius, float InTime);

private:
	UPROPERTY(VisibleAnywhere, Category = "Ewigfels")
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY(EditAnywhere, Category = "Ewigfels")
	EEwigfelsMagicMotion Motion = EEwigfelsMagicMotion::Schweben;

	UPROPERTY(EditAnywhere, Category = "Ewigfels")
	float Amount = 10.f;

	UPROPERTY(EditAnywhere, Category = "Ewigfels")
	float Speed = 1.f;

	UPROPERTY(EditAnywhere, Category = "Ewigfels")
	float Radius = 0.f;

	/** Versatz aus dem Ort, damit nicht alles im Gleichtakt schwingt. */
	float Phase = 0.f;
};
