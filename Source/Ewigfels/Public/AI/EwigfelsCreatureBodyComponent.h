// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "EwigfelsCreatureBodyComponent.generated.h"

class ACharacter;
class UAnimMontage;
class UMaterialInstanceDynamic;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/**
 * Sichtbarer Körper eines Gegners: Figur mit Animationen (oder festes Mesh wie die Übungspuppe), Leuchten beim Ausholen,
 * Farbschild-Hülle, Turmschild und Ragdoll beim Wegschleudern und Sterben.
 * Rein kosmetisch, läuft auf jeder Maschine lokal; die Kapsel bleibt maßgeblich (Koop), die Ragdoll wird zu ihr gezogen.
 */
UCLASS(ClassGroup = (Ewigfels))
class EWIGFELS_API UEwigfelsCreatureBodyComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UEwigfelsCreatureBodyComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Körper nach Datei aufbauen. false = kein Asset da, dann bleibt der Platzhalter. */
	bool Build(const FEwigfelsCreatureDef& Def);

	bool HasBody() const { return bHasBody; }

	void PlayCast(float CastTime, uint8 Chain, bool bTwoHanded, const FLinearColor& Color);
	/** Weise raus (oder abgebrochen): Rest der Bewegung in normalem Tempo, Leuchten aus. */
	void EndCast(bool bReleased);
	void PlayHit(const FVector& FromDirection, float Rate = 1.5f);

	/** Tätigkeit einer Person (fegen, kneten …), läuft bis StopActivity. false = Clip fehlt. */
	bool PlayActivity(const FSoftObjectPath& Clip, bool bLoop);
	void StopActivity();

	void StartRagdoll(const FVector& Velocity, bool bDead);
	/** Am Boden angekommen: liegen bleiben, dann aufstehen. */
	void LandRagdoll();
	bool IsRagdoll() const { return Rag != ERag::None; }

	void SetWard(EEwigfelsSpellCategory Ward);
	void FlashWard();
	void SetGuardVisible(bool bUp);
	/** Turmschild fliegt weg. */
	void ThrowGuardAway(const FVector& Velocity);

	/** Liegen + Aufstehen in s (so lange taumelt der Gegner auf dem Server). */
	static constexpr float DownTime = 0.7f;
	static constexpr float RiseTime = 0.65f;

private:
	enum class ERag : uint8 { None, Air, Down, Rise, Dead };

	USkeletalMeshComponent* GetSkel() const;
	void StopRagdoll();
	void UpdateBreaks(float DeltaTime);
	UAnimMontage* PlayClip(const FSoftObjectPath& Clip, float Rate, float BlendIn = 0.12f, float BlendOut = 0.2f, float Start = 0.f, int32 Loops = 1);

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Prop;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Shell;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> ShellMat;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Guard;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> HandGlow;

	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> CastMontage;

	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> BreakMontage;

	UPROPERTY(Transient)
	TObjectPtr<UAnimMontage> ActivityMontage;

	FEwigfelsAnimSet Set;
	FEwigfelsCreatureLook Look;
	bool bHasBody = false;
	bool bGuardWanted = false;
	ERag Rag = ERag::None;
	float RagTime = 0.f;
	float Flash = 0.f;
	float GuardAlpha = 0.f;
	float CastLeft = 0.f;
	float CastTotal = 0.f;
	float Wobble = 0.f;
	float NextBreak = 0.f;
	FName Pelvis = TEXT("pelvis");
};
