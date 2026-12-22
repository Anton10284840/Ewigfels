// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "Subsystems/WorldSubsystem.h"
#include "EwigfelsScenerySubsystem.generated.h"

/**
 * Hält unbewegte Kulisse billig: Die Megaplant-Bäume sind Skelett-Meshes und rechneten in jedem Bild alle Knochen neu
 * (360 Bäume = 30 ms). Alles ohne Animation bekommt einmal seine Pose und tickt danach nicht mehr.
 */
UCLASS()
class EWIGFELS_API UEwigfelsScenerySubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

	/** Gras, Laub und Efeu: man läuft hindurch, und ihr Schatten steht still. */
	static bool IsSoftPlant(const FString& MeshName);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void FreezeScenery();
	void SoftenPlants();
};
