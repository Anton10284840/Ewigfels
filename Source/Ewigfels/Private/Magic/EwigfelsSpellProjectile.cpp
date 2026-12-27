// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "Magic/EwigfelsSpellProjectile.h"
#include "Ewigfels.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellSubsystem.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Net/UnrealNetwork.h"
#include "NiagaraComponent.h"

static constexpr float WorldRadius = 6.f;

AEwigfelsSpellProjectile::AEwigfelsSpellProjectile()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	bReplicates = true;
	SetReplicatingMovement(true);
	SetCanBeDamaged(false);

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(15.f);
	Collision->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Collision->SetCollisionObjectType(ECC_WorldDynamic);
	Collision->SetCollisionResponseToAllChannels(ECR_Ignore);
	Collision->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	Collision->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	Collision->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Collision->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Overlap);
	Collision->SetGenerateOverlapEvents(true);
	Collision->bReturnMaterialOnMove = false;
	Collision->CanCharacterStepUpOn = ECB_No;
	RootComponent = Collision;

	Core = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Core"));
	Core->SetupAttachment(Collision);
	Core->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Core->SetCastShadow(false);
	Core->SetMobility(EComponentMobility::Movable);

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Collision);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetIntensityUnits(ELightUnits::Lumens);
	Light->SetIntensity(300.f);
	Light->SetAttenuationRadius(450.f);
	Light->SetCastShadows(false);

	Movement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
	Movement->UpdatedComponent = Collision;
	Movement->bRotationFollowsVelocity = true;
	Movement->bShouldBounce = false;
	Movement->ProjectileGravityScale = 0.f;
	Movement->InitialSpeed = 3000.f;
	Movement->MaxSpeed = 8000.f;
}

void AEwigfelsSpellProjectile::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsSpellProjectile, SpellId, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AEwigfelsSpellProjectile, bChainEnd, COND_InitialOnly);
}

void AEwigfelsSpellProjectile::InitSpell(FName InSpellId, bool bInChainEnd, AActor* InHomingTarget)
{
	SpellId = InSpellId;
	bChainEnd = bInChainEnd;
	HomingTarget = InHomingTarget;
}

const FEwigfelsSpellDef* AEwigfelsSpellProjectile::GetSpell() const
{
	const UWorld* World = GetWorld();
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	const UEwigfelsSpellSubsystem* Spells = GI ? GI->GetSubsystem<UEwigfelsSpellSubsystem>() : nullptr;
	return Spells ? Spells->FindSpell(SpellId) : nullptr;
}

void AEwigfelsSpellProjectile::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	// Server: InitSpell lief schon (deferred spawn). Client: SpellId kommt evtl. erst per OnRep.
	ConfigureMovement();
}

void AEwigfelsSpellProjectile::ConfigureMovement()
{
	const FEwigfelsSpellDef* Spell = GetSpell();
	if (!Spell || bMovementConfigured)
	{
		return;
	}
	bMovementConfigured = true;
	const auto& D = Spell->Delivery;
	// An der Welt nur dünn, sonst bleiben dicke Geschosse an Bänken und Mauerkanten hängen. Ziele trifft SweepTargets mit voller Dicke.
	Collision->SetSphereRadius(FMath::Clamp(D.Radius, 2.f, WorldRadius));
	Movement->InitialSpeed = D.Speed;
	Movement->MaxSpeed = FMath::Max(D.Speed * 1.5f, 100.f);
	Movement->ProjectileGravityScale = D.Gravity;
	Movement->Velocity = GetActorForwardVector() * D.Speed;
	AActor* Target = HomingTarget.Get();
	if (D.Homing > 0.f && Target && Target->GetRootComponent())
	{
		Movement->bIsHomingProjectile = true;
		Movement->HomingTargetComponent = Target->GetRootComponent();
		Movement->HomingAccelerationMagnitude = D.Homing * D.Speed * 6.f;
	}
	PierceLeft = D.Pierce;
	if (D.WallBounces > 0)
	{
		// Prellschlag: die Bewegung prallt selbst ab, OnBlockingHit zählt mit
		Movement->bShouldBounce = true;
		Movement->Bounciness = 1.f;
		Movement->Friction = 0.f;
		Movement->BounceVelocityStopSimulatingThreshold = 10.f;
	}
}

void AEwigfelsSpellProjectile::BeginPlay()
{
	Super::BeginPlay();

	if (AActor* Caster = GetOwner())
	{
		Collision->IgnoreActorWhenMoving(Caster, true);
	}
	// Geschosse fliegen aneinander vorbei
	for (TActorIterator<AEwigfelsSpellProjectile> It(GetWorld()); It; ++It)
	{
		if (*It != this)
		{
			Collision->IgnoreActorWhenMoving(*It, true);
			It->Collision->IgnoreActorWhenMoving(this, true);
		}
	}
	if (HasAuthority())
	{
		LastSweep = GetActorLocation();
		AddTickPrerequisiteComponent(Movement);
		SetActorTickEnabled(true);
		Collision->OnComponentBeginOverlap.AddDynamic(this, &AEwigfelsSpellProjectile::OnOverlap);
		Collision->OnComponentHit.AddDynamic(this, &AEwigfelsSpellProjectile::OnBlockingHit);
		if (const FEwigfelsSpellDef* Spell = GetSpell())
		{
			const double Reach = HomingTarget.IsValid() ? FMath::Max<double>(Spell->Delivery.Range, 1.3 * GetDistanceTo(HomingTarget.Get())) : Spell->Delivery.Range;
			SetLifeSpan(Reach / FMath::Max(100.f, Spell->Delivery.Speed) + 0.1f);
		}
		else
		{
			SetLifeSpan(2.f);
		}
	}
	ApplyVisuals();
}

void AEwigfelsSpellProjectile::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SweepTargets();
	SteerToTarget(DeltaSeconds);
}

void AEwigfelsSpellProjectile::SteerToTarget(float DeltaSeconds)
{
	const AActor* Target = HomingTarget.Get();
	const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Target);
	const UEwigfelsCombatComponent* Own = UEwigfelsCombatComponent::Find(GetOwner());
	if (bImpacted || bReflected || !Combat || Combat->IsDead() || !Own || Own->GetTeam() != EEwigfelsTeam::Player || AlreadyHit.Contains(Target))
	{
		return;
	}
	Movement->bIsHomingProjectile = false;
	const FVector To = Target->GetActorLocation() - GetActorLocation();
	const double Speed = Movement->Velocity.Size();
	// Je näher, desto enger die Kurve: sonst kreist ein schnelles Geschoss um sein Ziel
	const double DegPerSecond = 240.0 + FMath::RadiansToDegrees(4.0 * Speed / FMath::Max(To.Size(), 50.0));
	Movement->Velocity = FMath::VInterpNormalRotationTo(Movement->Velocity.GetSafeNormal(), To.GetSafeNormal(), DeltaSeconds, DegPerSecond) * Speed;
}

void AEwigfelsSpellProjectile::SweepTargets()
{
	const FEwigfelsSpellDef* Spell = GetSpell();
	const FVector From = LastSweep;
	LastSweep = GetActorLocation();
	if (bImpacted || !Spell || Spell->Delivery.Radius <= WorldRadius)
	{
		return; // dünne Geschosse trifft die eigene Bewegung schon
	}
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(EwigfelsProjectile), false, this);
	TArray<FHitResult> Hits;
	GetWorld()->SweepMultiByObjectType(Hits, From, LastSweep, FQuat::Identity, Objects, FCollisionShape::MakeSphere(Spell->Delivery.Radius), Params);
	Hits.Sort([](const FHitResult& A, const FHitResult& B) { return A.Distance < B.Distance; });
	for (const FHitResult& H : Hits)
	{
		const bool bWasReflected = bReflected;
		OnOverlap(Collision, H.GetActor(), H.GetComponent(), H.Item, !H.bStartPenetrating, H);
		if (bImpacted || bReflected != bWasReflected)
		{
			return;
		}
	}
}

void AEwigfelsSpellProjectile::OnRep_SpellId()
{
	ConfigureMovement();
	ApplyVisuals();
}

void AEwigfelsSpellProjectile::ApplyVisuals()
{
	const FEwigfelsSpellDef* Spell = GetSpell();
	if (!Spell || bVisualsApplied || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	bVisualsApplied = true;
	const FLinearColor Color = Spell->Visual.Color;
	Light->SetLightColor(Color);

	Trail = EwigfelsSpellVisuals::SpawnNiagaraAttached(Collision, Spell->Visual.Niagara, Color, Spell->Visual.Scale,
		Spell->Visual.GlowColor, Spell->Visual.SparkColor);
	if (!Trail)
	{
		// Gegner ohne eigenen Effekt: Weise des gleichen Elements in den Farben des Zaubers
		Trail = EwigfelsSpellVisuals::SpawnNiagaraAttached(Collision, EwigfelsSpellVisuals::ElementEffect(*Spell, false), Color, Spell->Visual.Scale,
			Spell->Visual.GlowColor, Spell->Visual.SparkColor);
	}
	if (Trail)
	{
		Light->SetVisibility(false); // der Effekt bringt sein eigenes Licht mit
		Core->SetVisibility(false);
		return;
	}
	// Platzhalter: leuchtende Kugel bzw. Eislanze
	const bool bLance = Spell->Visual.Shape == TEXT("lance");
	Core->SetStaticMesh(EwigfelsSpellVisuals::GetShape(bLance ? FName(TEXT("cylinder")) : FName(TEXT("sphere"))));
	const float S = Spell->Visual.Scale;
	if (bLance)
	{
		// Zylinder liegt auf der Z-Achse: um 90° kippen, damit er in Flugrichtung zeigt
		Core->SetRelativeRotation(FRotator(90.f, 0.f, 0.f));
		Core->SetRelativeScale3D(FVector(0.12f * S, 0.12f * S, 1.1f * S));
	}
	else
	{
		Core->SetRelativeScale3D(FVector(S * 0.5f));
	}
	EwigfelsSpellVisuals::ApplyGlow(Core, Color, 40.f);
	// Weicher Halo in der Glühfarbe (2. Grundton): macht aus der Kugel ein leuchtendes Licht statt Plastik
	EwigfelsSpellVisuals::AddHalo(Collision, Spell->Visual.GlowColor, (bLance ? 90.f : 140.f) * S, 6.f);
}

void AEwigfelsSpellProjectile::OnOverlap(UPrimitiveComponent* OverlappedComp, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	if (bImpacted || !OtherActor || OtherActor == GetOwner())
	{
		return;
	}
	if (!UEwigfelsCombatComponent::AreHostile(GetOwner(), OtherActor))
	{
		return; // Verbündete und Neutrale werden durchflogen
	}
	const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(OtherActor);
	if (!Combat || Combat->IsDead() || AlreadyHit.Contains(OtherActor))
	{
		return;
	}
	const FVector Location = bFromSweep ? FVector(SweepResult.ImpactPoint) : GetActorLocation();
	if (!bReflected && Combat->ReflectsProjectiles())
	{
		Reflect(OtherActor, Location);
		return;
	}
	HitTarget(OtherActor, Location);

	const FEwigfelsSpellDef* Spell = GetSpell();
	if (Spell && Spell->Delivery.ExplodeRadius <= 0.f && PierceLeft > 0)
	{
		--PierceLeft;
		Multicast_Impact(Location, -GetActorForwardVector());
		return;
	}
	Impact(Location, -GetActorForwardVector());
}

void AEwigfelsSpellProjectile::OnBlockingHit(UPrimitiveComponent* HitComp, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	FVector NormalImpulse, const FHitResult& Hit)
{
	if (bImpacted)
	{
		return;
	}
	SweepTargets(); // wer knapp vor der Wand steht, wird noch getroffen
	if (bImpacted)
	{
		return;
	}
	const FEwigfelsSpellDef* Spell = GetSpell();
	if (Spell && WallBouncesUsed < Spell->Delivery.WallBounces)
	{
		// Abprall: kleiner Einschlag-Funke, Bewegung prallt von selbst ab
		++WallBouncesUsed;
		Multicast_Impact(Hit.ImpactPoint, Hit.ImpactNormal);
		return;
	}
	UE_LOG(LogEwigfels, Verbose, TEXT("[Geschoss] %s endet an %s (%s) bei %s"), *SpellId.ToString(), *GetNameSafe(OtherActor), *GetNameSafe(OtherComp), *Hit.ImpactPoint.ToCompactString());
	Impact(Hit.ImpactPoint, Hit.ImpactNormal);
}

void AEwigfelsSpellProjectile::Reflect(AActor* NewOwner, const FVector& Location)
{
	if (!HasAuthority() || !NewOwner)
	{
		return;
	}
	bReflected = true;
	LastSweep = GetActorLocation();
	AActor* OldOwner = GetOwner();
	if (OldOwner)
	{
		Collision->IgnoreActorWhenMoving(OldOwner, false);
	}
	SetOwner(NewOwner);
	SetInstigator(Cast<APawn>(NewOwner));
	Collision->IgnoreActorWhenMoving(NewOwner, true);
	AlreadyHit.Reset();

	// Zurück zum Absender (Brusthöhe), sonst einfach umkehren
	const float Speed = FMath::Max(Movement->Velocity.Size(), 1000.f) * 1.15f;
	FVector Dir = -Movement->Velocity.GetSafeNormal();
	if (OldOwner && UEwigfelsCombatComponent::AreHostile(NewOwner, OldOwner))
	{
		Dir = (OldOwner->GetActorLocation() - Location).GetSafeNormal();
		Movement->bIsHomingProjectile = true;
		Movement->HomingTargetComponent = OldOwner->GetRootComponent();
		Movement->HomingAccelerationMagnitude = Speed * 4.f;
	}
	else
	{
		Movement->bIsHomingProjectile = false;
		Movement->HomingTargetComponent = nullptr;
	}
	Movement->Velocity = Dir * Speed;
	SetActorRotation(Dir.Rotation());
	if (const FEwigfelsSpellDef* Spell = GetSpell())
	{
		SetLifeSpan(Spell->Delivery.Range / Speed + 0.2f);
	}
	Multicast_Impact(Location, -Dir);
}

void AEwigfelsSpellProjectile::HitTarget(AActor* Target, const FVector& Location)
{
	const FEwigfelsSpellDef* Spell = GetSpell();
	if (!Spell)
	{
		return;
	}
	AlreadyHit.Add(Target);
	FEwigfelsSpellHit Hit;
	Hit.Caster = GetOwner();
	Hit.Target = Target;
	Hit.Location = Location;
	Hit.Direction = GetVelocity().GetSafeNormal();
	Hit.bChainEnd = bChainEnd;
	Hit.DamageScale = FMath::Pow(Spell->Delivery.BounceMultiplier, static_cast<float>(WallBouncesUsed));
	EwigfelsSpellEffects::ApplyEffects(*Spell, Spell->Effects, Hit);
}

void AEwigfelsSpellProjectile::Impact(const FVector& Location, const FVector& Normal)
{
	if (bImpacted || !HasAuthority())
	{
		return;
	}
	bImpacted = true;

	const FEwigfelsSpellDef* Spell = GetSpell();
	if (Spell && Spell->Delivery.ExplodeRadius > 0.f)
	{
		for (AActor* Target : EwigfelsSpellEffects::GatherSphere(GetOwner(), Location, Spell->Delivery.ExplodeRadius))
		{
			if (!AlreadyHit.Contains(Target))
			{
				HitTarget(Target, Target->GetActorLocation());
			}
		}
	}

	Multicast_Impact(Location, Normal);
	Movement->StopMovementImmediately();
	Collision->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetActorHiddenInGame(true);
	// Kurz am Leben lassen, damit der Multicast sicher ankommt
	SetLifeSpan(0.3f);
}

void AEwigfelsSpellProjectile::Multicast_Impact_Implementation(FVector_NetQuantize Location, FVector_NetQuantizeNormal Normal)
{
	if (const FEwigfelsSpellDef* Spell = GetSpell())
	{
		EwigfelsSpellVisuals::PlayImpact(GetWorld(), *Spell, Location, Normal);
	}
}
