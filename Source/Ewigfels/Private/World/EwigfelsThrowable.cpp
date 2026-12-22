// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "World/EwigfelsThrowable.h"
#include "World/EwigfelsSpellTargetComponent.h"
#include "Ewigfels.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellEffects.h"
#include "Magic/EwigfelsSpellTypes.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	constexpr float ThrowSpeed = 2300.f;
	constexpr float HoldSeconds = 7.f;
	constexpr float GrabRange = 1300.f;

	FString ThrowableFile()
	{
		return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Data"), TEXT("World"), TEXT("Wurfobjekte.json"));
	}

	FVector ReadThrowVector(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		return Obj->TryGetArrayField(Field, A) && A->Num() == 3
			? FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber()) : FVector::ZeroVector;
	}
}

bool FEwigfelsThrowableData::Parse(const FString& JsonText, FEwigfelsThrowableData& Out, FString& OutError)
{
	Out = FEwigfelsThrowableData();
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid() || !Root->TryGetArrayField(TEXT("objects"), List))
	{
		OutError = TEXT("kein gueltiges JSON oder 'objects' fehlt: ") + Reader->GetErrorMessage();
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *List)
	{
		const TSharedPtr<FJsonObject>* O = nullptr;
		FString S;
		if (!Value->TryGetObject(O) || !(*O)->TryGetStringField(TEXT("id"), S))
		{
			OutError = TEXT("objects: Eintrag ohne id");
			return false;
		}
		FEwigfelsThrowableDef Def;
		Def.Id = FName(*S);
		if ((*O)->TryGetStringField(TEXT("mesh"), S)) { Def.Mesh = FSoftObjectPath(S); }
		if ((*O)->TryGetStringField(TEXT("splinter_material"), S)) { Def.SplinterMaterial = FSoftObjectPath(S); }
		if ((*O)->TryGetStringField(TEXT("shape"), S)) { Def.Shape = FName(*S); }
		double N = 0.0;
		if ((*O)->TryGetNumberField(TEXT("damage"), N)) { Def.Damage = static_cast<float>(N); }
		if ((*O)->TryGetNumberField(TEXT("radius"), N)) { Def.Radius = static_cast<float>(N); }
		if ((*O)->TryGetNumberField(TEXT("half_height"), N)) { Def.HalfHeight = static_cast<float>(N); }
		Out.Objects.Add(Def.Id, Def);
	}
	if (Root->TryGetArrayField(TEXT("arena"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject>* O = nullptr;
			FString S;
			if (Value->TryGetObject(O) && (*O)->TryGetStringField(TEXT("id"), S))
			{
				double Yaw = 0.0;
				(*O)->TryGetNumberField(TEXT("yaw"), Yaw);
				if (!Out.Objects.Contains(FName(*S)))
				{
					OutError = FString::Printf(TEXT("arena: '%s' gibt es nicht in objects"), *S);
					return false;
				}
				Out.Arena.Emplace(FName(*S), FTransform(FRotator(0.0, Yaw, 0.0), ReadThrowVector(*O, TEXT("loc"))));
			}
		}
	}
	return true;
}

const FEwigfelsThrowableData& FEwigfelsThrowableData::Get()
{
	static FEwigfelsThrowableData Data;
	static bool bLoaded = false;
	if (!bLoaded)
	{
		bLoaded = true;
		FString Text;
		FString Error;
		if (!FFileHelper::LoadFileToString(Text, *ThrowableFile()) || !Parse(Text, Data, Error))
		{
			UE_LOG(LogEwigfels, Error, TEXT("Wurfobjekte.json: %s"), *Error);
		}
	}
	return Data;
}

AEwigfelsThrowable::AEwigfelsThrowable()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicateMovement(true);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("PhysicsActor"));
	Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Mesh->SetNotifyRigidBodyCollision(true);
	Mesh->BodyInstance.bUseCCD = true;
	Mesh->SetCanEverAffectNavigation(false);

	SpellTarget = CreateDefaultSubobject<UEwigfelsSpellTargetComponent>(TEXT("SpellTarget"));
	SpellTarget->bLevitates = true;
	SpellTarget->bResizable = true;
	SpellTarget->bRewindable = true;
}

void AEwigfelsThrowable::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AEwigfelsThrowable, ObjectId, COND_InitialOnly);
	DOREPLIFETIME(AEwigfelsThrowable, Holder);
}

AEwigfelsThrowable* AEwigfelsThrowable::Spawn(UWorld* World, FName Id, const FTransform& Ground)
{
	const FEwigfelsThrowableDef* Def = FEwigfelsThrowableData::Get().Objects.Find(Id);
	if (!World || !Def)
	{
		return nullptr;
	}
	FTransform At = Ground;
	At.AddToTranslation(FVector(0.0, 0.0, Def->HalfHeight + 2.f));
	AEwigfelsThrowable* Object = World->SpawnActorDeferred<AEwigfelsThrowable>(StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (Object)
	{
		Object->ObjectId = Id;
		UGameplayStatics::FinishSpawningActor(Object, At);
	}
	return Object;
}

void AEwigfelsThrowable::BeginPlay()
{
	Super::BeginPlay();
	ApplyLook();
	if (HasAuthority())
	{
		Mesh->SetSimulatePhysics(true);
		Mesh->SetMassOverrideInKg(NAME_None, 45.f);
		Mesh->PutRigidBodyToSleep();
	}
}

void AEwigfelsThrowable::OnRep_ObjectId()
{
	ApplyLook();
}

void AEwigfelsThrowable::ApplyLook()
{
	const FEwigfelsThrowableDef* Def = FEwigfelsThrowableData::Get().Objects.Find(ObjectId);
	if (!Def || Mesh->GetStaticMesh())
	{
		return;
	}
	if (UStaticMesh* Asset = Cast<UStaticMesh>(EwigfelsSpellVisuals::LoadIfExists(Def->Mesh)))
	{
		Mesh->SetStaticMesh(Asset);
		return;
	}
	Mesh->SetStaticMesh(EwigfelsSpellVisuals::GetShape(Def->Shape)); // ohne Baukasten: Grundform
	Mesh->SetRelativeScale3D(FVector(Def->HalfHeight / 50.f));
	EwigfelsSpellVisuals::ApplySolid(Mesh, FLinearColor(0.16f, 0.09f, 0.04f));
}

FVector AEwigfelsThrowable::ThrowVelocity(const FVector& From, const FVector& To, float Speed, float Gravity)
{
	const FVector Delta = To - From;
	const float Time = FMath::Clamp(static_cast<float>(Delta.Size()) / FMath::Max(1.f, Speed), 0.12f, 1.6f);
	return Delta / Time + FVector(0.0, 0.0, 0.5f * Gravity * Time);
}

FVector AEwigfelsThrowable::AimPoint(AActor* Caster, const FVector& Direction, AActor* LockedTarget)
{
	const FVector Eye = Caster->GetActorLocation();
	const FVector Aim = Direction.GetSafeNormal();
	// Ziel: angepeilt, sonst der Nächste vor der Nase, sonst geradeaus
	AActor* Target = LockedTarget;
	if (!Target)
	{
		float Best = FLT_MAX;
		for (AActor* Candidate : EwigfelsSpellEffects::GatherCone(Caster, Eye, Aim, 2600.f, 50.f))
		{
			const float Dist = FVector::DistSquared(Eye, Candidate->GetActorLocation());
			if (Dist < Best)
			{
				Best = Dist;
				Target = Candidate;
			}
		}
	}
	return Target ? Target->GetActorLocation() : Eye + Aim * 1800.f;
}

bool AEwigfelsThrowable::ThrowHeld(AActor* Caster, const FVector& Direction, AActor* LockedTarget, FVector& OutPoint)
{
	for (TActorIterator<AEwigfelsThrowable> It(Caster->GetWorld()); It; ++It)
	{
		if (It->Holder == Caster && !It->bBroken)
		{
			OutPoint = It->GetActorLocation();
			It->ThrowAt(Caster, AimPoint(Caster, Direction, LockedTarget));
			return true;
		}
	}
	return false;
}

bool AEwigfelsThrowable::HandleSpell(AActor* Caster, const FEwigfelsSpellDef& Spell, const FVector& Direction, AActor* LockedTarget)
{
	UWorld* World = Caster && Caster->HasAuthority() ? Caster->GetWorld() : nullptr;
	const bool bForce = Spell.Category == EEwigfelsSpellCategory::Force;
	const bool bAttack = Spell.Category == EEwigfelsSpellCategory::None || Spell.Category == EEwigfelsSpellCategory::Damage;
	if (!World || (!bForce && !bAttack) || Spell.Delivery.Type == EEwigfelsSpellDelivery::Self
		|| Spell.Delivery.Type == EEwigfelsSpellDelivery::Object || Spell.Delivery.Type == EEwigfelsSpellDelivery::Ally || Spell.Delivery.Type == EEwigfelsSpellDelivery::Touch
		|| Spell.Delivery.Type == EEwigfelsSpellDelivery::Shield)
	{
		return false;
	}
	const FVector Eye = Caster->GetActorLocation();
	const FVector Aim = Direction.GetSafeNormal();
	const bool bPull = bForce && Spell.Effects.ContainsByPredicate([](const FEwigfelsSpellEffect& E) { return E.Type == EEwigfelsSpellEffectType::Pull; });

	const FVector Point = AimPoint(Caster, Direction, LockedTarget);

	AEwigfelsThrowable* Nearest = nullptr;
	float NearestDist = FMath::Square(GrabRange);
	bool bHandled = false;
	for (TActorIterator<AEwigfelsThrowable> It(World); It; ++It)
	{
		AEwigfelsThrowable* Object = *It;
		if (Object->bBroken || Object->bFlying)
		{
			continue;
		}
		if (Object->Holder == Caster)
		{
			if (!bPull)
			{
				Object->ThrowAt(Caster, Point);
				bHandled = true;
			}
			continue;
		}
		if (!bForce || Object->Holder)
		{
			continue;
		}
		const FVector To = Object->GetActorLocation() - Eye;
		const float Dist = To.SizeSquared();
		const float Facing = FVector::DotProduct(Aim.GetSafeNormal2D(), To.GetSafeNormal2D());
		if (bPull)
		{
			// Mit angepeiltem Gegner nur greifen, wenn man genau auf den Gegenstand schaut
			if (Facing > (LockedTarget ? 0.985f : 0.85f) && Dist < NearestDist)
			{
				NearestDist = Dist;
				Nearest = Object;
			}
		}
		else if (Facing > 0.7f && Dist < FMath::Square(FMath::Clamp(Spell.Delivery.Range, 350.f, 750.f)))
		{
			Object->ThrowAt(Caster, Point);
			bHandled = true;
		}
	}
	if (Nearest)
	{
		Nearest->Grab(Caster);
		bHandled = true;
	}
	return bHandled;
}

void AEwigfelsThrowable::Grab(AActor* NewHolder)
{
	Holder = NewHolder;
	HoldUntil = GetWorld()->GetTimeSeconds() + HoldSeconds;
	Mesh->SetSimulatePhysics(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ForceNetUpdate();
}

void AEwigfelsThrowable::OnRep_Holder()
{
	Mesh->SetCollisionEnabled(Holder || bBroken ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
}

void AEwigfelsThrowable::Drop()
{
	Holder = nullptr;
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Mesh->SetSimulatePhysics(true);
}

void AEwigfelsThrowable::ThrowAt(AActor* InThrower, const FVector& Point)
{
	Drop();
	Thrower = InThrower;
	bFlying = true;
	FlyTime = 0.f;
	Mesh->SetPhysicsLinearVelocity(ThrowVelocity(GetActorLocation(), Point, ThrowSpeed, -GetWorld()->GetGravityZ()));
	Mesh->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * 420.f);
	ForceNetUpdate();
}

void AEwigfelsThrowable::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!HasAuthority())
	{
		return;
	}
	if (Holder)
	{
		const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Holder);
		if (GetWorld()->GetTimeSeconds() > HoldUntil || !Combat || Combat->IsDead())
		{
			Drop();
			return;
		}
		// Schwebt rechts über der Schulter und dreht sich langsam
		const FRotator Yaw(0.0, Holder->GetActorRotation().Yaw, 0.0);
		const float T = GetWorld()->GetTimeSeconds();
		const FVector Spot = Holder->GetActorLocation() + Yaw.RotateVector(FVector(70.0, 95.0, 105.0 + FMath::Sin(T * 2.4f) * 7.f));
		SetActorLocation(FMath::VInterpTo(GetActorLocation(), Spot, DeltaSeconds, 7.f));
		AddActorWorldRotation(FRotator(22.f * DeltaSeconds, 48.f * DeltaSeconds, 0.f));
	}
	else if (bFlying)
	{
		FlyTime += DeltaSeconds;
		if (FlyTime > 3.f)
		{
			bFlying = false; // nichts getroffen, liegt wieder normal herum
		}
	}
	if (GetActorLocation().Z < -3000.f)
	{
		Destroy();
	}
}

void AEwigfelsThrowable::NotifyHit(UPrimitiveComponent* MyComp, AActor* Other, UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation,
	FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit)
{
	Super::NotifyHit(MyComp, Other, OtherComp, bSelfMoved, HitLocation, HitNormal, NormalImpulse, Hit);
	if (!HasAuthority() || !bFlying || bBroken || Other == Thrower.Get() || FlyTime < 0.02f)
	{
		return;
	}
	Shatter(HitLocation, Other);
}

void AEwigfelsThrowable::Shatter(const FVector& At, AActor* DirectHit)
{
	bBroken = true;
	bFlying = false;
	AActor* Source = Thrower.Get();
	const FEwigfelsThrowableDef* Def = FEwigfelsThrowableData::Get().Objects.Find(ObjectId);
	const FVector Flight = Mesh->GetPhysicsLinearVelocity();
	UE_LOG(LogEwigfels, Verbose, TEXT("Wurfobjekt %s trifft %s nach %.2f s"), *ObjectId.ToString(), *GetNameSafe(DirectHit), FlyTime);
	if (Def && Source)
	{
		TArray<AActor*> Victims = EwigfelsSpellEffects::GatherSphere(Source, GetActorLocation(), Def->Radius);
		if (DirectHit && UEwigfelsCombatComponent::AreHostile(Source, DirectHit))
		{
			Victims.AddUnique(DirectHit);
		}
		for (AActor* Victim : Victims)
		{
			UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Victim);
			if (!Combat || Combat->IsDead() || Combat->TestDefense(EEwigfelsSpellCategory::Force, Source, At) == EEwigfelsDefense::Absorbed)
			{
				continue;
			}
			FEwigfelsDamageInfo Info;
			Info.Amount = Def->Damage * (Victim == DirectHit ? 1.f : 0.6f);
			Info.Element = TEXT("Grund");
			Info.Instigator = Source;
			Info.Source = TEXT("wurfobjekt");
			Info.HitLocation = At;
			Combat->ApplyDamage(Info);
			const FVector Away = (Victim->GetActorLocation() - Source->GetActorLocation()).GetSafeNormal2D();
			Combat->ApplyImpulse(Away * 950.f + FVector(0.0, 0.0, 380.0));
		}
	}
	Multicast_Shatter(GetActorLocation(), Flight * 0.25f);
	SetActorEnableCollision(false);
	Mesh->SetSimulatePhysics(false);
	SetLifeSpan(0.3f); // Multicast noch rauslassen
}

void AEwigfelsThrowable::Multicast_Shatter_Implementation(FVector_NetQuantize At, FVector_NetQuantize Drift)
{
	SetActorHiddenInGame(true);
	UWorld* World = GetWorld();
	if (!World || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const FEwigfelsThrowableDef* Def = FEwigfelsThrowableData::Get().Objects.Find(ObjectId);
	UMaterialInterface* Wood = Def ? Cast<UMaterialInterface>(EwigfelsSpellVisuals::LoadIfExists(Def->SplinterMaterial)) : nullptr;
	EwigfelsSpellVisuals::SpawnFlash(World, TEXT("sphere"), At, FRotator::ZeroRotator, FLinearColor(0.75f, 0.55f, 0.35f), FVector(0.4f), FVector(2.2f), 0.22f, 7000.f, 600.f);
	if (AEwigfelsSparkBurst* Sparks = World->SpawnActor<AEwigfelsSparkBurst>())
	{
		Sparks->Setup(At, FVector::UpVector, EwigfelsSpells::CategoryColor(EEwigfelsSpellCategory::Force), 18, 650.f);
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (int32 i = 0; i < 12; ++i)
	{
		const FVector Offset = FMath::VRand() * 26.f;
		AStaticMeshActor* Piece = World->SpawnActor<AStaticMeshActor>(At + Offset, FMath::VRand().Rotation(), Params);
		if (!Piece)
		{
			continue;
		}
		UStaticMeshComponent* C = Piece->GetStaticMeshComponent();
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(EwigfelsSpellVisuals::GetShape(TEXT("cube")));
		if (Wood)
		{
			C->SetMaterial(0, Wood);
		}
		Piece->SetActorScale3D(FVector(FMath::FRandRange(0.16f, 0.42f), FMath::FRandRange(0.05f, 0.1f), 0.025f));
		C->SetCollisionProfileName(TEXT("PhysicsActor"));
		C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		C->SetSimulatePhysics(true);
		C->SetPhysicsLinearVelocity(Drift + Offset * 14.f + FVector(0.0, 0.0, FMath::FRandRange(120.f, 380.f)));
		C->SetPhysicsAngularVelocityInDegrees(FMath::VRand() * 600.f);
		Piece->SetLifeSpan(FMath::FRandRange(2.5f, 4.5f));
	}
}
