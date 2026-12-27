// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Magic/EwigfelsSpellObject.h"
#include "AI/EwigfelsCreatureTypes.h"
#include "AI/EwigfelsEnemy.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

namespace
{
	constexpr float WallHeight = 300.f;
	constexpr float WallThickness = 24.f;
	/** So nah sieht man sich auch im Nebel. */
	constexpr float MistSight = 260.f;
	constexpr float FireWallReach = 170.f;
}

AEwigfelsSpellObject::AEwigfelsSpellObject()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.15f;
	bReplicates = true;
	SetCanBeDamaged(false);

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	Barrier = CreateDefaultSubobject<UBoxComponent>(TEXT("Barrier"));
	Barrier->SetupAttachment(RootComponent);
	Barrier->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Barrier->SetCollisionObjectType(ECC_WorldDynamic);
	Barrier->SetCollisionResponseToAllChannels(ECR_Block);
	Barrier->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Barrier->SetCanEverAffectNavigation(false);

	Figure = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Figure"));
	Figure->SetupAttachment(RootComponent);
	Figure->InitCapsuleSize(38.f, 90.f);
	Figure->SetRelativeLocation(FVector(0.0, 0.0, 90.0));
	Figure->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Figure->SetCollisionObjectType(ECC_Pawn);
	Figure->SetCollisionResponseToAllChannels(ECR_Ignore);
	Figure->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Overlap); // Geschosse
	Figure->SetGenerateOverlapEvents(true);
	Figure->SetCanEverAffectNavigation(false);

	Combat = CreateDefaultSubobject<UEwigfelsCombatComponent>(TEXT("Combat"));
	Combat->SetTeam(EEwigfelsTeam::Neutral);
}

void AEwigfelsSpellObject::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsSpellObject, SpellId, COND_InitialOnly);
	DOREPLIFETIME(AEwigfelsSpellObject, bBurning);
}

const FEwigfelsSpellDef* AEwigfelsSpellObject::GetSpell() const
{
	const UWorld* World = GetWorld();
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	const UEwigfelsSpellSubsystem* Spells = GI ? GI->GetSubsystem<UEwigfelsSpellSubsystem>() : nullptr;
	return Spells ? Spells->FindSpell(SpellId) : nullptr;
}

EEwigfelsSpellObject AEwigfelsSpellObject::GetKind() const
{
	const FEwigfelsSpellDef* Spell = GetSpell();
	return Spell ? Spell->Delivery.Object : EEwigfelsSpellObject::Lure;
}

void AEwigfelsSpellObject::Place(AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& Point)
{
	UWorld* World = Caster && Caster->HasAuthority() ? Caster->GetWorld() : nullptr;
	if (!World)
	{
		return;
	}
	const FRotator Facing(0.0, (Point - Caster->GetActorLocation()).GetSafeNormal2D().IsNearlyZero()
		? Caster->GetActorRotation().Yaw : (Point - Caster->GetActorLocation()).Rotation().Yaw, 0.0);
	if (Spell.Delivery.Object == EEwigfelsSpellObject::Helper)
	{
		for (int32 i = 0; i < Spell.Delivery.Count; ++i)
		{
			const FVector Side = Facing.RotateVector(FVector(0.0, (i - (Spell.Delivery.Count - 1) * 0.5) * 190.0, 100.0));
			AEwigfelsEnemy::SpawnHelper(Caster, Spell.Delivery.Creature, FTransform(Facing, Point + Side), Spell.Delivery.Duration);
		}
		return;
	}
	for (TActorIterator<AEwigfelsSpellObject> It(World); It; ++It)
	{
		if (It->GetOwner() == Caster && It->SpellId == Spell.Id)
		{
			It->Destroy();
		}
	}
	const FTransform At(Facing, Point);
	AEwigfelsSpellObject* Object = World->SpawnActorDeferred<AEwigfelsSpellObject>(StaticClass(), At, Caster, Cast<APawn>(Caster), ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (Object)
	{
		Object->SpellId = Spell.Id;
		if (Spell.Delivery.Object == EEwigfelsSpellObject::Double)
		{
			const UEwigfelsCombatComponent* Own = UEwigfelsCombatComponent::Find(Caster);
			Object->Combat->SetTeam(Own ? Own->GetTeam() : EEwigfelsTeam::Player);
		}
		UGameplayStatics::FinishSpawningActor(Object, At);
		Object->SetLifeSpan(Spell.Delivery.Duration);
	}
}

void AEwigfelsSpellObject::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		Combat->OnDied.AddDynamic(this, &AEwigfelsSpellObject::HandleDied);
	}
	Configure();
}

void AEwigfelsSpellObject::OnRep_SpellId()
{
	if (HasActorBegunPlay())
	{
		Configure();
	}
}

void AEwigfelsSpellObject::Configure()
{
	const FEwigfelsSpellDef* Spell = GetSpell();
	if (!Spell || bConfigured)
	{
		return;
	}
	bConfigured = true;
	switch (Spell->Delivery.Object)
	{
	case EEwigfelsSpellObject::Wall:
		// Auf allen Maschinen gleich, sonst ruckelt die eigene Figur an der Wand
		Barrier->SetBoxExtent(FVector(WallThickness * 0.5f, Spell->Delivery.Radius, WallHeight * 0.5f));
		Barrier->SetRelativeLocation(FVector(0.0, 0.0, WallHeight * 0.5));
		Barrier->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		break;
	case EEwigfelsSpellObject::Double:
		Figure->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		break;
	default:
		break;
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		BuildLook(*Spell);
	}
}

void AEwigfelsSpellObject::HandleDied(AActor* Killer)
{
	SetLifeSpan(0.2f); // Treffer-Meldung noch rauslassen
}

void AEwigfelsSpellObject::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	const FEwigfelsSpellDef* Spell = GetSpell();
	if (Spell && EndPlayReason == EEndPlayReason::Destroyed && GetNetMode() != NM_DedicatedServer)
	{
		EwigfelsSpellVisuals::SpawnFlash(GetWorld(), TEXT("sphere"), GetActorLocation() + FVector(0.0, 0.0, 80.0), FRotator::ZeroRotator, Spell->Visual.GlowColor,
			FVector(1.2f), FVector(0.1f), 0.3f, 2500.f, 400.f);
	}
	Super::EndPlay(EndPlayReason);
}

// ---------------------------------------------------------------------------
// Regeln (Server)

void AEwigfelsSpellObject::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const FEwigfelsSpellDef* Spell = HasAuthority() ? GetSpell() : nullptr;
	if (!Spell)
	{
		return;
	}
	if (Spell->Delivery.Object == EEwigfelsSpellObject::Ward)
	{
		PushOut(*Spell);
	}
	else if (bBurning)
	{
		// Feuerwand: wer an ihr steht, brennt
		const FVector Side = GetActorRightVector() * Spell->Delivery.Radius;
		for (AActor* Target : EwigfelsSpellEffects::GatherSphere(GetOwner(), GetActorLocation() + FVector(0.0, 0.0, 60.0), Spell->Delivery.Radius + FireWallReach, this))
		{
			UEwigfelsCombatComponent* Other = UEwigfelsCombatComponent::Find(Target);
			const float Dist = FMath::PointDistToSegment(Target->GetActorLocation(), GetActorLocation() - Side + FVector(0.0, 0.0, 90.0), GetActorLocation() + Side + FVector(0.0, 0.0, 90.0));
			if (Other && Dist < FireWallReach && !Other->HasStatus(TEXT("burning")))
			{
				Other->ApplyStatus(TEXT("burning"), 2.f, GetOwner());
			}
		}
	}
}

void AEwigfelsSpellObject::PushOut(const FEwigfelsSpellDef& Spell) const
{
	for (TActorIterator<AEwigfelsEnemy> It(GetWorld()); It; ++It)
	{
		const FEwigfelsCreatureDef* Def = It->GetCreatureDef();
		const FVector Away = It->GetActorLocation() - GetActorLocation();
		if (Def && Def->Faction == Spell.Delivery.Repels && !It->IsDefeated() && Away.Size2D() < Spell.Delivery.Radius + 40.f && FMath::Abs(Away.Z) < 350.f)
		{
			const FVector Out = Away.IsNearlyZero() ? FVector::ForwardVector : Away.GetSafeNormal2D();
			It->GetCombat()->ApplyImpulse(Out * 620.f + FVector(0.0, 0.0, 60.0));
		}
	}
}

void AEwigfelsSpellObject::HandleSpell(AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& AimPoint)
{
	const bool bFire = Spell.Effects.ContainsByPredicate([](const FEwigfelsSpellEffect& E)
	{
		return E.Type == EEwigfelsSpellEffectType::Damage && E.Element == FName(TEXT("Glut"));
	});
	if (!bFire || !Caster || !Caster->HasAuthority())
	{
		return;
	}
	for (TActorIterator<AEwigfelsSpellObject> It(Caster->GetWorld()); It; ++It)
	{
		const FEwigfelsSpellDef* Own = It->GetSpell();
		const EEwigfelsSpellObject Kind = It->GetKind();
		if (!Own || (Kind != EEwigfelsSpellObject::Mist && Kind != EEwigfelsSpellObject::Wall))
		{
			continue;
		}
		const float Dist = FMath::PointDistToSegment(It->GetActorLocation(), Caster->GetActorLocation(), AimPoint);
		if (Dist > Own->Delivery.Radius)
		{
			continue;
		}
		if (Kind == EEwigfelsSpellObject::Wall)
		{
			It->bBurning = true;
			It->OnRep_Burning();
			continue;
		}
		for (AActor* Target : EwigfelsSpellEffects::GatherSphere(Caster, It->GetActorLocation() + FVector(0.0, 0.0, 60.0), Own->Delivery.Radius))
		{
			UEwigfelsCombatComponent::Find(Target)->ApplyStatus(TEXT("stunned"), 2.f, Caster);
		}
		It->Destroy();
	}
}

bool AEwigfelsSpellObject::IsInMist(const UWorld* World, const FVector& From, const FVector& To)
{
	if (!World || FVector::DistSquared(From, To) < FMath::Square(MistSight))
	{
		return false;
	}
	for (TActorIterator<AEwigfelsSpellObject> It(World); It; ++It)
	{
		const FEwigfelsSpellDef* Spell = It->GetSpell();
		if (Spell && Spell->Delivery.Object == EEwigfelsSpellObject::Mist
			&& FMath::PointDistToSegment(It->GetActorLocation() + FVector(0.0, 0.0, 90.0), From, To) < Spell->Delivery.Radius)
		{
			return true;
		}
	}
	return false;
}

AActor* AEwigfelsSpellObject::FindDouble(const AActor* Seeker, float MaxDistance)
{
	AActor* Best = nullptr;
	float BestDist = MaxDistance;
	for (TActorIterator<AEwigfelsSpellObject> It(Seeker->GetWorld()); It; ++It)
	{
		const float Dist = FVector::Dist(Seeker->GetActorLocation(), It->GetActorLocation());
		if (Dist < BestDist && It->GetKind() == EEwigfelsSpellObject::Double && !It->Combat->IsDead() && UEwigfelsCombatComponent::AreHostile(Seeker, *It))
		{
			Best = *It;
			BestDist = Dist;
		}
	}
	return Best;
}

bool AEwigfelsSpellObject::FindLure(const AActor* Listener, FVector& OutPoint)
{
	float BestDist = FLT_MAX;
	for (TActorIterator<AEwigfelsSpellObject> It(Listener->GetWorld()); It; ++It)
	{
		const FEwigfelsSpellDef* Spell = It->GetSpell();
		const float Dist = FVector::Dist(Listener->GetActorLocation(), It->GetActorLocation());
		if (Spell && Spell->Delivery.Object == EEwigfelsSpellObject::Lure && Dist < Spell->Delivery.Radius && Dist < BestDist
			&& UEwigfelsCombatComponent::AreHostile(Listener, It->GetOwner()))
		{
			BestDist = Dist;
			OutPoint = It->GetActorLocation();
		}
	}
	return BestDist < FLT_MAX;
}

// ---------------------------------------------------------------------------
// Optik (jede Maschine selbst)

void AEwigfelsSpellObject::BuildLook(const FEwigfelsSpellDef& Spell)
{
	// Stoff leer = Leuchtstoff der Zauber
	auto Add = [this](FName Shape, const FVector& Offset, const FRotator& Turn, const FVector& Scale, const TCHAR* Stuff, const FLinearColor& Color, float Glow, float Opacity)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
		Part->SetStaticMesh(EwigfelsSpellVisuals::GetShape(Shape));
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCastShadow(false);
		Part->SetupAttachment(RootComponent);
		Part->SetRelativeLocationAndRotation(Offset, Turn);
		Part->SetRelativeScale3D(Scale);
		Part->RegisterComponent();
		UMaterialInstanceDynamic* Mat = EwigfelsSpellVisuals::ApplyGlow(Part, Color, Glow);
		if (UMaterialInterface* Base = Stuff ? Cast<UMaterialInterface>(EwigfelsSpellVisuals::LoadIfExists(FSoftObjectPath(Stuff))) : nullptr)
		{
			Mat = UMaterialInstanceDynamic::Create(Base, Part);
			Mat->SetVectorParameterValue(TEXT("Color"), Color);
			Mat->SetScalarParameterValue(TEXT("Glow"), Glow);
			Part->SetMaterial(0, Mat);
		}
		if (Mat)
		{
			Mat->SetScalarParameterValue(TEXT("Opacity"), Opacity);
		}
		return Part;
	};
	const TCHAR* WallStuff = TEXT("/Game/VFX/Materials/M_Zauber_Wand.M_Zauber_Wand");
	const TCHAR* Haze = TEXT("/Game/VFX/Materials/M_Zauber_Nebel.M_Zauber_Nebel");
	const TCHAR* Circle = TEXT("/Game/Environment/Materials/M_Akad_Runenkreis.M_Akad_Runenkreis");
	const float R = Spell.Delivery.Radius;
	const FEwigfelsSpellVisual& V = Spell.Visual;
	switch (Spell.Delivery.Object)
	{
	case EEwigfelsSpellObject::Wall:
	{
		// Platte aufrecht: U läuft über die Breite, V von oben nach unten
		const FRotator Upright = FRotationMatrix::MakeFromXY(FVector::YAxisVector, -FVector::ZAxisVector).Rotator();
		Add(TEXT("plane"), FVector(0.0, 0.0, WallHeight * 0.5), Upright, FVector(R * 2.f, WallHeight, 100.f) / 100.f, WallStuff, V.GlowColor, 5.f, 1.f);
		break;
	}
	case EEwigfelsSpellObject::Ward:
		Add(TEXT("plane"), FVector(0.0, 0.0, 3.0), FRotator::ZeroRotator, FVector(R / 50.f, R / 50.f, 1.f), Circle, V.GlowColor, 1.f, 1.f);
		break;
	case EEwigfelsSpellObject::Mist:
		for (int32 i = 0; i < 9; ++i)
		{
			const float A = i * 2.4f;
			const float Far = R * 0.62f * FMath::Sqrt(i / 9.f);
			Add(TEXT("sphere"), FVector(FMath::Cos(A) * Far, FMath::Sin(A) * Far, 60.f + (i % 3) * 45.f), FRotator::ZeroRotator, FVector(R / 85.f, R / 85.f, 3.6f), Haze, V.Color, 0.55f, 0.5f);
		}
		break;
	case EEwigfelsSpellObject::Lure:
		EwigfelsSpellVisuals::AddHalo(Add(TEXT("sphere"), FVector(0.0, 0.0, 60.0), FRotator::ZeroRotator, FVector(0.10f), nullptr, V.Color, 18.f, 1.f), V.GlowColor, 90.f, 3.f);
		Add(TEXT("plane"), FVector(0.0, 0.0, 3.0), FRotator::ZeroRotator, FVector(2.2f, 2.2f, 1.f), Circle, V.GlowColor, 1.f, 1.f);
		break;
	case EEwigfelsSpellObject::Double:
		BuildDouble(Spell);
		break;
	default:
		break;
	}
}

void AEwigfelsSpellObject::BuildDouble(const FEwigfelsSpellDef& Spell)
{
	const AActor* Caster = GetOwner();
	if (!Caster)
	{
		return;
	}
	// Haltung der Zaubernden einfrieren, alles in Licht
	const FTransform Base(Caster->GetActorRotation(), Caster->GetActorLocation());
	TInlineComponentArray<USkeletalMeshComponent*> Parts(Caster);
	for (USkeletalMeshComponent* Part : Parts)
	{
		if (!Part->GetSkeletalMeshAsset() || !Part->IsVisible())
		{
			continue;
		}
		UPoseableMeshComponent* Copy = NewObject<UPoseableMeshComponent>(this);
		Copy->SetSkinnedAssetAndUpdate(Part->GetSkeletalMeshAsset());
		Copy->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Copy->SetCastShadow(false);
		Copy->SetupAttachment(Figure);
		Copy->SetRelativeTransform(Part->GetComponentTransform().GetRelativeTransform(Base));
		Copy->RegisterComponent();
		Copy->CopyPoseFromSkeletalComponent(Part);
		if (UMaterialInstanceDynamic* Mat = EwigfelsSpellVisuals::ApplyGlow(Copy, Spell.Visual.GlowColor, 2.2f))
		{
			Mat->SetScalarParameterValue(TEXT("Opacity"), 0.55f);
			for (int32 i = 1; i < Copy->GetNumMaterials(); ++i)
			{
				Copy->SetMaterial(i, Mat);
			}
		}
	}
}

void AEwigfelsSpellObject::OnRep_Burning()
{
	const FEwigfelsSpellDef* Spell = GetSpell();
	if (!bBurning || !Spell || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	TInlineComponentArray<UStaticMeshComponent*> Parts(this);
	for (UStaticMeshComponent* Part : Parts)
	{
		if (UMaterialInstanceDynamic* Mat = Cast<UMaterialInstanceDynamic>(Part->GetMaterial(0)))
		{
			Mat->SetVectorParameterValue(TEXT("Color"), FLinearColor(1.f, 0.3f, 0.05f));
		}
	}
}
