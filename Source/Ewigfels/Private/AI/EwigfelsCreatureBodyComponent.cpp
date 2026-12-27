// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "AI/EwigfelsCreatureBodyComponent.h"
#include "AI/EwigfelsCreatureAnim.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Animation/AnimMontage.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	const FName CreatureSlot(TEXT("DefaultSlot"));
	const FSoftObjectPath ShellMaterial(TEXT("/Game/Environment/Materials/M_Kampf_Huelle.M_Kampf_Huelle"));
}

UEwigfelsCreatureBodyComponent::UEwigfelsCreatureBodyComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

USkeletalMeshComponent* UEwigfelsCreatureBodyComponent::GetSkel() const
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	USkeletalMeshComponent* Mesh = Character ? Character->GetMesh() : nullptr;
	return Mesh && Mesh->GetSkeletalMeshAsset() ? Mesh : nullptr;
}

bool UEwigfelsCreatureBodyComponent::Build(const FEwigfelsCreatureDef& Def)
{
	ACharacter* Character = Cast<ACharacter>(GetOwner());
	if (!Character)
	{
		return false;
	}
	Look = Def.Look;
	Set = Def.AnimSet;
	if (Set.bSpeedPerHeight)
	{
		Set.ClipSpeed *= Look.Height;
		Set.RunSpeed *= Look.Height;
	}
	const float HalfHeight = 90.f * Look.Height;
	USkeletalMeshComponent* Mesh = Character->GetMesh();
	Mesh->SetRelativeLocation(FVector(0.f, 0.f, -HalfHeight));
	Mesh->SetRelativeScale3D(FVector(Look.Height));

	if (USkeletalMesh* Asset = Cast<USkeletalMesh>(EwigfelsSpellVisuals::LoadIfExists(Look.Mesh)))
	{
		Mesh->SetSkeletalMesh(Asset);
		if (UPhysicsAsset* Bodies = Cast<UPhysicsAsset>(EwigfelsSpellVisuals::LoadIfExists(Set.Physics)))
		{
			Mesh->SetPhysicsAsset(Bodies);
		}
		if (UClass* AnimClass = Look.AnimClass.TryLoadClass<UAnimInstance>())
		{
			Mesh->SetAnimInstanceClass(AnimClass);
		}
		else if (EwigfelsSpellVisuals::LoadIfExists(Set.Idle))
		{
			Mesh->SetAnimInstanceClass(UEwigfelsCreatureAnim::StaticClass());
			if (UEwigfelsCreatureAnim* Anim = Cast<UEwigfelsCreatureAnim>(Mesh->GetAnimInstance()))
			{
				Anim->SetClips(Set);
			}
		}
		bHasBody = true;
	}
	else if (UStaticMesh* Static = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(Look.StaticMesh)))
	{
		Prop = NewObject<UStaticMeshComponent>(Character);
		Prop->SetupAttachment(Character->GetRootComponent());
		Prop->SetStaticMesh(Static);
		Prop->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -HalfHeight), FRotator(0.f, -90.f, 0.f));
		Prop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Prop->RegisterComponent();
		bHasBody = true;
	}

	if (UStaticMesh* ShieldMesh = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(Look.ShieldMesh)))
	{
		Guard = NewObject<UStaticMeshComponent>(Character);
		Guard->SetupAttachment(Character->GetRootComponent());
		Guard->SetStaticMesh(ShieldMesh);
		Guard->SetRelativeLocationAndRotation(FVector(62.f, -4.f, 0.f), FRotator(0.f, -90.f, 0.f));
		Guard->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Guard->SetVisibility(false);
		Guard->RegisterComponent();
	}
	return bHasBody;
}

UAnimMontage* UEwigfelsCreatureBodyComponent::PlayClip(const FSoftObjectPath& Clip, float Rate, float BlendIn, float BlendOut, float Start, int32 Loops)
{
	USkeletalMeshComponent* Mesh = GetSkel();
	UAnimInstance* Anim = Mesh ? Mesh->GetAnimInstance() : nullptr;
	UAnimSequenceBase* Asset = Anim ? Cast<UAnimSequenceBase>(EwigfelsSpellVisuals::LoadIfExists(Clip)) : nullptr;
	return Asset ? Anim->PlaySlotAnimationAsDynamicMontage(Asset, CreatureSlot, BlendIn, BlendOut, Rate, Loops, -1.f, Start) : nullptr;
}

void UEwigfelsCreatureBodyComponent::PlayCast(float CastTime, uint8 Chain, bool bTwoHanded, const FLinearColor& Color)
{
	USkeletalMeshComponent* Mesh = GetSkel();
	if (!Mesh || IsRagdoll())
	{
		return;
	}
	const TArray<FEwigfelsCastClip>& Pool = bTwoHanded && Set.CastTwo.Num() > 0 ? Set.CastTwo : Set.Cast;
	if (Pool.Num() > 0)
	{
		// Ausholen dauert genau die Vorwarnzeit, danach läuft der Schlag in normalem Tempo durch
		const FEwigfelsCastClip& Clip = Pool[(Chain + FMath::RandRange(0, Pool.Num() - 1)) % Pool.Num()];
		CastMontage = PlayClip(Clip.Clip, Clip.Release / FMath::Max(0.05f, CastTime), FMath::Min(0.25f, CastTime * 0.5f), 0.25f);
	}
	CastTotal = CastLeft = FMath::Max(0.05f, CastTime);
	if (HandGlow.Num() == 0)
	{
		for (const TCHAR* Bone : { TEXT("hand_r"), TEXT("hand_l"), TEXT("maul") })
		{
			if (Mesh->DoesSocketExist(Bone))
			{
				USceneComponent* Point = NewObject<USceneComponent>(GetOwner());
				Point->SetupAttachment(Mesh, Bone);
				Point->RegisterComponent();
				if (UMaterialInstanceDynamic* Halo = EwigfelsSpellVisuals::AddHalo(Point, Color, FCString::Strcmp(Bone, TEXT("maul")) == 0 ? 13.f * Look.Height : 17.f, 0.f))
				{
					HandGlow.Add(Halo);
				}
			}
		}
	}
	for (UMaterialInstanceDynamic* Halo : HandGlow)
	{
		Halo->SetVectorParameterValue(TEXT("Color"), Color);
	}
}

void UEwigfelsCreatureBodyComponent::EndCast(bool bReleased)
{
	CastLeft = 0.f;
	for (UMaterialInstanceDynamic* Halo : HandGlow)
	{
		Halo->SetScalarParameterValue(TEXT("Glow"), 0.f);
	}
	USkeletalMeshComponent* Mesh = GetSkel();
	UAnimInstance* Anim = Mesh ? Mesh->GetAnimInstance() : nullptr;
	if (Anim && CastMontage && Anim->Montage_IsPlaying(CastMontage))
	{
		if (bReleased)
		{
			Anim->Montage_SetPlayRate(CastMontage, 1.f);
		}
		else
		{
			Anim->Montage_Stop(0.15f, CastMontage);
		}
	}
	CastMontage = nullptr;
}

void UEwigfelsCreatureBodyComponent::PlayHit(const FVector& FromDirection, float Rate)
{
	Wobble = 1.f;
	if (IsRagdoll() || CastLeft > 0.f || Set.Hit.Num() < 4)
	{
		return; // Ausholen läuft weiter, erst ein Taumeln bricht es ab
	}
	const FVector Local = GetOwner()->GetActorTransform().InverseTransformVectorNoScale(FromDirection);
	const int32 Side = FMath::Abs(Local.X) >= FMath::Abs(Local.Y) ? (Local.X >= 0.f ? 0 : 1) : (Local.Y < 0.f ? 2 : 3); // vorn, hinten, links, rechts
	PlayClip(Set.Hit[Side], Rate, 0.05f, 0.25f);
}

bool UEwigfelsCreatureBodyComponent::PlayActivity(const FSoftObjectPath& Clip, bool bLoop)
{
	StopActivity();
	if (IsRagdoll())
	{
		return false;
	}
	// Schleifen versetzt beginnen, sonst fegen alle im Gleichschritt
	const UAnimSequenceBase* Asset = bLoop ? Cast<UAnimSequenceBase>(EwigfelsSpellVisuals::LoadIfExists(Clip)) : nullptr;
	const float Start = Asset ? FMath::FRandRange(0.f, Asset->GetPlayLength() * 0.9f) : 0.f;
	ActivityMontage = PlayClip(Clip, FMath::FRandRange(0.94f, 1.06f), 0.35f, 0.35f, Start, bLoop ? 1000 : 1);
	return ActivityMontage != nullptr;
}

void UEwigfelsCreatureBodyComponent::StopActivity()
{
	USkeletalMeshComponent* Mesh = GetSkel();
	UAnimInstance* Anim = Mesh ? Mesh->GetAnimInstance() : nullptr;
	if (Anim && ActivityMontage && Anim->Montage_IsPlaying(ActivityMontage))
	{
		Anim->Montage_Stop(0.3f, ActivityMontage);
	}
	ActivityMontage = nullptr;
}

// ---------------------------------------------------------------------------
// Ragdoll

void UEwigfelsCreatureBodyComponent::StartRagdoll(const FVector& Velocity, bool bDead)
{
	USkeletalMeshComponent* Mesh = GetSkel();
	if (!Mesh || !Mesh->GetPhysicsAsset() || (Rag == ERag::Dead && !bDead))
	{
		return;
	}
	EndCast(false);
	const bool bStart = Rag == ERag::None;
	Rag = bDead ? ERag::Dead : ERag::Air;
	RagTime = 0.f;
	if (bStart)
	{
		// Komponente bleibt an der Kapsel, nur die Knochen fallen frei
		Mesh->PhysicsTransformUpdateMode = EPhysicsTransformUpdateMode::ComponentTransformIsKinematic;
		Mesh->SetCollisionObjectType(ECC_PhysicsBody);
		Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
		Mesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		Mesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
		Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		for (FBodyInstance* Bone : Mesh->Bodies)
		{
			if (Bone && Bone->IsValidBodyInstance() && Bone->GetBodyMass() < 0.05f)
			{
				Bone->SetMassOverride(0.2f);
				Bone->UpdateMassProperties();
			}
		}
		Mesh->SetAllBodiesBelowSimulatePhysics(Pelvis, true, true);
	}
	Mesh->SetAllBodiesBelowPhysicsBlendWeight(Pelvis, 1.f, false, true);
	Mesh->SetAllPhysicsLinearVelocity(Velocity);
	Mesh->AddImpulseToAllBodiesBelow(Velocity * 0.35f, TEXT("spine_03"), true); // Oberkörper voran: kippt um statt einzuknicken
	const FVector Axis = FVector::CrossProduct(FVector::UpVector, Velocity.GetSafeNormal2D());
	Mesh->SetAllPhysicsAngularVelocityInDegrees(Axis * FMath::Clamp(Velocity.Size() * 0.28f, 60.f, 420.f));
}

void UEwigfelsCreatureBodyComponent::LandRagdoll()
{
	if (Rag == ERag::Air)
	{
		Rag = ERag::Down;
		RagTime = 0.f;
	}
}

void UEwigfelsCreatureBodyComponent::StopRagdoll()
{
	Rag = ERag::None;
	if (USkeletalMeshComponent* Mesh = GetSkel())
	{
		Mesh->SetAllBodiesBelowPhysicsBlendWeight(Pelvis, 0.f, false, true);
		Mesh->SetAllBodiesBelowSimulatePhysics(Pelvis, false, true);
		Mesh->SetCollisionProfileName(TEXT("CharacterMesh"));
	}
}

// ---------------------------------------------------------------------------
// Farbschild und Turmschild

void UEwigfelsCreatureBodyComponent::SetWard(EEwigfelsSpellCategory Ward)
{
	const FLinearColor Color = EwigfelsSpells::CategoryColor(Ward);
	const float Height = 100.f * Look.Height;
	const FVector At = GetOwner()->GetActorLocation();
	if (Ward == EEwigfelsSpellCategory::None)
	{
		if (Shell && Shell->IsVisible())
		{
			Shell->SetVisibility(false); // Splittern spielt der Gegner (FlashBreak)
		}
		return;
	}
	if (!Shell)
	{
		Shell = NewObject<UStaticMeshComponent>(GetOwner());
		Shell->SetupAttachment(GetOwner()->GetRootComponent());
		Shell->SetStaticMesh(EwigfelsSpellVisuals::GetShape(TEXT("sphere")));
		Shell->SetRelativeScale3D(FVector(1.35f, 1.35f, 2.3f * Look.Height));
		Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Shell->SetCastShadow(false);
		Shell->RegisterComponent();
		if (UMaterialInterface* Mat = Cast<UMaterialInterface>(EwigfelsSpellVisuals::LoadIfExists(ShellMaterial)))
		{
			ShellMat = Shell->CreateDynamicMaterialInstance(0, Mat);
		}
		else
		{
			ShellMat = EwigfelsSpellVisuals::ApplyGlow(Shell, Color, 0.6f);
		}
	}
	Shell->SetVisibility(true);
	if (ShellMat)
	{
		ShellMat->SetVectorParameterValue(TEXT("Color"), Color);
	}
	EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), At, FRotator::ZeroRotator, Color, FVector(0.4f), FVector(1.5f, 1.5f, Height / 40.f), 0.35f, 6000.f, 500.f);
}

void UEwigfelsCreatureBodyComponent::FlashWard()
{
	Flash = 1.f;
}

void UEwigfelsCreatureBodyComponent::SetGuardVisible(bool bUp)
{
	bGuardWanted = bUp;
	if (Guard && bUp)
	{
		Guard->SetVisibility(true);
	}
}

void UEwigfelsCreatureBodyComponent::ThrowGuardAway(const FVector& Velocity)
{
	if (!Guard || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	Guard->SetVisibility(false);
	bGuardWanted = false;
	GuardAlpha = 0.f;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AStaticMeshActor* Loose = GetWorld()->SpawnActor<AStaticMeshActor>(Guard->GetComponentLocation(), Guard->GetComponentRotation(), Params))
	{
		UStaticMeshComponent* Mesh = Loose->GetStaticMeshComponent();
		Mesh->SetMobility(EComponentMobility::Movable);
		Mesh->SetStaticMesh(Guard->GetStaticMesh());
		Mesh->SetCollisionProfileName(TEXT("PhysicsActor"));
		Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Mesh->SetSimulatePhysics(true);
		Mesh->SetPhysicsLinearVelocity(Velocity);
		Mesh->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * 420.f);
		Loose->SetLifeSpan(6.f);
	}
}

void UEwigfelsCreatureBodyComponent::UpdateBreaks(float DeltaTime)
{
	USkeletalMeshComponent* Mesh = Set.Breaks.IsEmpty() ? nullptr : GetSkel();
	UAnimInstance* Anim = Mesh ? Mesh->GetAnimInstance() : nullptr;
	if (!Anim)
	{
		return;
	}
	if (GetOwner()->GetVelocity().SizeSquared2D() > FMath::Square(15.f))
	{
		if (BreakMontage && Anim->Montage_IsPlaying(BreakMontage)) { Anim->Montage_Stop(0.25f, BreakMontage); }
		NextBreak = FMath::FRandRange(1.5f, 6.f);
	}
	else if (!Anim->IsAnyMontagePlaying() && (NextBreak -= DeltaTime) <= 0.f)
	{
		NextBreak = FMath::FRandRange(2.f, 8.f); // zählt erst nach dem Ende der Bewegung weiter
		BreakMontage = PlayClip(Set.Breaks[FMath::RandRange(0, Set.Breaks.Num() - 1)], FMath::FRandRange(0.9f, 1.1f), 0.4f, 0.45f);
	}
}

void UEwigfelsCreatureBodyComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Leuchtende Hände: je näher der Schlag, desto heller
	if (CastLeft > 0.f)
	{
		CastLeft = FMath::Max(0.001f, CastLeft - DeltaTime);
		const float A = 1.f - CastLeft / CastTotal;
		for (UMaterialInstanceDynamic* Halo : HandGlow)
		{
			Halo->SetScalarParameterValue(TEXT("Glow"), 0.25f + 1.5f * A * A);
		}
	}
	if (ShellMat && Flash > 0.f)
	{
		Flash = FMath::Max(0.f, Flash - DeltaTime * 3.5f);
		ShellMat->SetScalarParameterValue(TEXT("Flash"), Flash);
	}
	if (Prop && Wobble > 0.f)
	{
		Wobble = FMath::Max(0.f, Wobble - DeltaTime * 1.4f);
		Prop->SetRelativeRotation(FRotator(0.f, -90.f, FMath::Sin(Wobble * 26.f) * 11.f * Wobble * Wobble));
	}
	if (Guard)
	{
		// Schild schwebt vor dem Träger, sinkt beim Schlagen zur Seite
		GuardAlpha = FMath::FInterpTo(GuardAlpha, bGuardWanted ? 1.f : 0.f, DeltaTime, 9.f);
		const float T = GetWorld()->GetTimeSeconds();
		Guard->SetRelativeLocation(FMath::Lerp(FVector(28.f, -52.f, -18.f), FVector(62.f, -4.f, 4.f), GuardAlpha) + FVector(0.f, 0.f, FMath::Sin(T * 2.1f) * 2.f));
		Guard->SetRelativeRotation(FRotator(0.f, -90.f - 55.f * (1.f - GuardAlpha), 0.f));
	}

	if (Rag == ERag::None)
	{
		UpdateBreaks(DeltaTime);
		return;
	}
	USkeletalMeshComponent* Mesh = GetSkel();
	if (!Mesh)
	{
		return;
	}
	RagTime += DeltaTime;

	if (Rag == ERag::Air || Rag == ERag::Down)
	{
		// Körper folgt der Kapsel (die ist auf allen Rechnern gleich), ohne sichtbares Reißen
		FVector Delta = GetOwner()->GetActorLocation() - Mesh->GetBoneLocation(Pelvis);
		const FVector Current = Mesh->GetPhysicsLinearVelocity(Pelvis);
		const FVector Wanted = GetOwner()->GetVelocity() + Delta * 5.f;
		FVector Push = (Wanted - Current) * FMath::Min(1.f, DeltaTime * (Rag == ERag::Air ? 10.f : 4.f));
		if (Rag == ERag::Down)
		{
			Push.Z = 0.f;
		}
		Mesh->SetAllPhysicsLinearVelocity(Push, true);
		if (Rag == ERag::Down && RagTime > DownTime)
		{
			Rag = ERag::Rise;
			RagTime = 0.f;
			PlayClip(Set.GetUp, 1.35f, 0.f, 0.3f);
		}
		else if (Rag == ERag::Air && RagTime > 4.f)
		{
			LandRagdoll();
		}
	}
	else if (Rag == ERag::Rise)
	{
		const float A = FMath::Clamp(RagTime / RiseTime, 0.f, 1.f);
		Mesh->SetAllBodiesBelowPhysicsBlendWeight(Pelvis, 1.f - FMath::SmoothStep(0.f, 1.f, A), false, true);
		if (A >= 1.f)
		{
			StopRagdoll();
		}
	}
}
