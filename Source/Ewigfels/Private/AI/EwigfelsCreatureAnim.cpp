// Copyright Ewigfels. Alle Rechte vorbehalten.

#include "AI/EwigfelsCreatureAnim.h"
#include "AI/EwigfelsEnemy.h"
#include "Combat/EwigfelsCombatComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNode_SequencePlayer.h"
#include "Animation/AnimSequenceBase.h"
#include "AnimNodes/AnimNode_MultiWayBlend.h"
#include "AnimNodes/AnimNode_Slot.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
	/**
	 * Slot ohne den Sequencer-Mischer am Ende: der verlangt ein Subsystem, das nur AnimBP-Klassen haben,
	 * und stürzt bei einer reinen C++-Instanz ab.
	 */
	struct FCreatureSlot : public FAnimNode_Slot
	{
		virtual void Evaluate_AnyThread(FPoseContext& Output) override
		{
			if (WeightData.SlotNodeWeight <= ZERO_ANIMWEIGHT_THRESH)
			{
				Source.Evaluate(Output);
				return;
			}
			FPoseContext SourceContext(Output);
			if (WeightData.SourceWeight > ZERO_ANIMWEIGHT_THRESH)
			{
				Source.Evaluate(SourceContext);
			}
			const FAnimationPoseData SourcePose(SourceContext);
			FAnimationPoseData OutputPose(Output);
			Output.AnimInstanceProxy->SlotEvaluatePose(SlotName, SourcePose, WeightData.SourceWeight, OutputPose, WeightData.SlotNodeWeight, WeightData.TotalNodeWeight);
		}
	};

	/** Knoten: 8 Clips → Mischer → Slot. */
	struct FCreatureAnimProxy : public FAnimInstanceProxy
	{
		explicit FCreatureAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

		FAnimNode_SequencePlayer_Standalone Players[UEwigfelsCreatureAnim::PoseCount];
		FAnimNode_MultiWayBlend Blend;
		FCreatureSlot Slot;
		float Weights[UEwigfelsCreatureAnim::PoseCount] = { 1.f };
		bool bLinked = false;
		float LastYaw = 0.f;
		float TurnRate = 0.f; // Grad je Sekunde, geglättet

		static bool IsStep(int32 i)
		{
			return (i >= UEwigfelsCreatureAnim::Fwd && i <= UEwigfelsCreatureAnim::Right) || i == UEwigfelsCreatureAnim::Run;
		}

		void Link()
		{
			if (bLinked)
			{
				return;
			}
			bLinked = true;
			for (int32 i = 0; i < UEwigfelsCreatureAnim::PoseCount; ++i)
			{
				Blend.AddPose();
				if (IsStep(i))
				{
					Players[i].SetGroupName(TEXT("Lauf")); // Schritte bleiben beim Richtungswechsel im Takt
					Players[i].SetGroupMethod(EAnimSyncMethod::SyncGroup);
				}
			}
			for (int32 i = 0; i < UEwigfelsCreatureAnim::PoseCount; ++i)
			{
				Blend.Poses[i].SetLinkNode(&Players[i]);
			}
			Blend.DesiredAlphas[0] = 1.f;
			Slot.SlotName = TEXT("DefaultSlot");
			Slot.Source.SetLinkNode(&Blend);
		}

		virtual void Initialize(UAnimInstance* Instance) override
		{
			Link();
			FAnimInstanceProxy::Initialize(Instance);
		}

		virtual FAnimNode_Base* GetCustomRootNode() override { return &Slot; }

		virtual void GetCustomNodes(TArray<FAnimNode_Base*>& OutNodes) override
		{
			for (FAnimNode_SequencePlayer_Standalone& P : Players)
			{
				OutNodes.Add(&P);
			}
			OutNodes.Add(&Blend);
			OutNodes.Add(&Slot);
		}

		virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
			const UEwigfelsCreatureAnim* Anim = CastChecked<UEwigfelsCreatureAnim>(Instance);
			for (int32 i = 0; i < UEwigfelsCreatureAnim::PoseCount; ++i)
			{
				Players[i].SetSequence(Anim->Clips.IsValidIndex(i) ? Anim->Clips[i] : nullptr);
			}
			const ACharacter* Character = Cast<ACharacter>(Instance->TryGetPawnOwner());
			const UCharacterMovementComponent* Move = Character ? Character->GetCharacterMovement() : nullptr;
			if (!Move)
			{
				return;
			}
			float Target[UEwigfelsCreatureAnim::PoseCount] = { 0.f };
			const UEwigfelsCombatComponent* Combat = UEwigfelsCombatComponent::Find(Character);
			const AEwigfelsEnemy* Enemy = Cast<AEwigfelsEnemy>(Character);
			FVector Local = Character->GetActorTransform().InverseTransformVectorNoScale(Move->Velocity);
			const float Yaw = Character->GetActorRotation().Yaw;
			if (DeltaSeconds > UE_SMALL_NUMBER)
			{
				TurnRate = FMath::FInterpTo(TurnRate, FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / DeltaSeconds, DeltaSeconds, 10.f);
			}
			LastYaw = Yaw;
			if (Local.SizeSquared2D() < FMath::Square(60.0) && FMath::Abs(TurnRate) > 40.f)
			{
				// Drehen im Stand: kleine Seitschritte statt über den Boden zu rutschen
				Local.Y += FMath::Clamp(TurnRate * 0.6f, -110.f, 110.f);
			}
			if (Move->IsFalling() || Move->IsFlying())
			{
				Target[UEwigfelsCreatureAnim::Air] = 1.f;
			}
			else if ((Enemy && Enemy->IsSurrendered()) || (Combat && Combat->HasStatus(TEXT("stunned"))))
			{
				Target[UEwigfelsCreatureAnim::Stun] = 1.f;
			}
			else
			{
				UEwigfelsCreatureAnim::MoveWeights(FVector2D(Local.X, Local.Y), 160.f, Target);
			}
			const float Rate = FMath::Clamp(Local.Size2D() / FMath::Max(1.f, Anim->ClipSpeed), 0.45f, 1.7f);
			float RunRate = Rate;
			if (Anim->RunSpeed > 0.f)
			{
				// Vierbeiner: ab der Mitte zwischen beiden Tempi vom Schritt in den Galopp wechseln
				const float Gallop = static_cast<float>(FMath::SmoothStep<double>(Anim->ClipSpeed * 1.15, FMath::Lerp(Anim->ClipSpeed, Anim->RunSpeed, 0.6), Local.Size2D()));
				Target[UEwigfelsCreatureAnim::Run] = Target[UEwigfelsCreatureAnim::Fwd] * Gallop;
				Target[UEwigfelsCreatureAnim::Fwd] *= 1.f - Gallop;
				RunRate = FMath::Clamp(Local.Size2D() / Anim->RunSpeed, 0.6f, 1.6f);
			}
			for (int32 i = 0; i < UEwigfelsCreatureAnim::PoseCount; ++i)
			{
				Weights[i] = FMath::FInterpTo(Weights[i], Target[i], DeltaSeconds, 9.f);
				Blend.DesiredAlphas[i] = Weights[i];
				if (IsStep(i))
				{
					Players[i].SetPlayRate(i == UEwigfelsCreatureAnim::Run ? RunRate : Rate);
				}
			}
		}
	};
}

FAnimInstanceProxy* UEwigfelsCreatureAnim::CreateAnimInstanceProxy()
{
	return new FCreatureAnimProxy(this);
}

void UEwigfelsCreatureAnim::SetClips(const FEwigfelsAnimSet& Set)
{
	Clips.Reset();
	for (const FSoftObjectPath& Path : { Set.Idle, Set.Fwd, Set.Bwd, Set.Left, Set.Right, Set.Air, Set.Stun, Set.Run })
	{
		UAnimSequenceBase* Clip = Cast<UAnimSequenceBase>(EwigfelsSpellVisuals::LoadIfExists(Path));
		Clips.Add(Clip ? Clip : (Clips.Num() > 0 ? Clips[0].Get() : nullptr));
	}
	ClipSpeed = Set.ClipSpeed;
	RunSpeed = Set.Run.IsNull() ? 0.f : Set.RunSpeed;
}

void UEwigfelsCreatureAnim::MoveWeights(const FVector2D& V, float FullSpeed, float OutWeights[PoseCount])
{
	for (int32 i = 0; i < PoseCount; ++i)
	{
		OutWeights[i] = 0.f;
	}
	const float Speed = V.Size();
	const float Moving = FMath::Clamp(Speed / FMath::Max(1.f, FullSpeed), 0.f, 1.f);
	OutWeights[Idle] = 1.f - Moving;
	if (Speed < 1.f)
	{
		return;
	}
	const float Sum = FMath::Abs(V.X) + FMath::Abs(V.Y);
	OutWeights[V.X >= 0.f ? Fwd : Bwd] = Moving * FMath::Abs(V.X) / Sum;
	OutWeights[V.Y >= 0.f ? Right : Left] = Moving * FMath::Abs(V.Y) / Sum;
}
