// Copyright Ewigfels. Alle Rechte vorbehalten.

// Test-Befehl "Ewigfels.Test.Weisen [id ...] [bilder] [quit]" (bilder: Zeitlupe, Bilder je Phase + 3. Kettenschlag): legt jede Weise auf Platz 1, wirkt sie und macht zwei Screenshots
// (Saved/Screenshots/Weisen/<id>_a/_b). Ohne ids: alle Weisen aus Kampfweisen3.json. Atem wird vorher aufgefüllt.
// Ohne Maus/Tastatur, damit er per -ExecCmds im Hintergrund laufen kann. Nur Entwicklungs-Builds.

#include "Character/EwigfelsCharacter.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Appearance/EwigfelsAppearanceTypes.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Magic/EwigfelsSpellCasterComponent.h"
#include "Magic/EwigfelsSpellVisuals.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "UI/EwigfelsCharacterCreator.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING

namespace EwigfelsSpellTest
{
	void SpellShot(const FString& Name)
	{
		const FString File = FPaths::ProjectSavedDir() / TEXT("Screenshots/Weisen") / (Name + TEXT(".png"));
		FScreenshotRequest::RequestScreenshot(File, true, false);
	}

	void RunSpells(UWorld* World, TArray<FName> Ids, bool bQuit, bool bBilder = false, int32 Tries = 0)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		AEwigfelsCharacter* Char = PC ? Cast<AEwigfelsCharacter>(PC->GetPawn()) : nullptr;
		if (!Char || World->GetTimeSeconds() < 4.f)
		{
			if (World && Tries < 60)
			{
				FTimerHandle Retry;
				TWeakObjectPtr<UWorld> WeakWorld(World);
				World->GetTimerManager().SetTimer(Retry, FTimerDelegate::CreateLambda([WeakWorld, Ids, bQuit, bBilder, Tries]()
				{
					if (WeakWorld.IsValid())
					{
						RunSpells(WeakWorld.Get(), Ids, bQuit, bBilder, Tries + 1);
					}
				}), 1.f, false);
			}
			return;
		}
		if (ULocalPlayer* LP = PC->GetLocalPlayer())
		{
			if (UEwigfelsCreatorSubsystem* Creator = LP->GetSubsystem<UEwigfelsCreatorSubsystem>(); Creator && Creator->IsOpen())
			{
				Creator->Edit([](FEwigfelsAppearance& Look) { Look.Name = TEXT("Testfigur"); });
				Creator->Confirm();
			}
		}
		TWeakObjectPtr<AEwigfelsCharacter> Weak(Char);
		FTimerManager& Timers = World->GetTimerManager();
		auto At = [&Timers](float Seconds, TFunction<void()> Fn)
		{
			FTimerHandle Handle;
			Timers.SetTimer(Handle, FTimerDelegate::CreateLambda(MoveTemp(Fn)), Seconds, false);
		};

		float T = 2.f;
		for (const FName Id : Ids)
		{
			At(T, [Weak, Id]()
			{
				if (!Weak.IsValid())
				{
					return;
				}
				UEwigfelsSpellCasterComponent* Caster = Weak->GetCaster();
				Caster->LearnSpell(Id);
				Caster->RequestSelectSet(0);
				Caster->RequestSetSlot(0, 1, Id);
				Caster->RestoreAtem(1000.f);
			});
			At(T + 0.3f, [Weak, Id]()
			{
				if (!Weak.IsValid())
				{
					return;
				}
				const FName Slot = Weak->GetCaster()->GetSlotSpell(1);
				Weak->TestCastSlot(Slot == Id ? 1 : 0); // Grundweise (Funkenstoß) liegt nicht im Rad: linke Maus
				UE_LOG(LogTemp, Display, TEXT("[Weisen-Test] %s: Platz1=%s"), *Id.ToString(), *Slot.ToString());
			});
			if (bBilder)
			{
				// Zeitlupe 0,2: Laden (0,12 s) und Einschlag sind sonst kürzer als ein Bild-Abstand. Timer laufen mit.
				At(T + 0.25f, [Weak]() { if (Weak.IsValid()) { Weak->GetWorldSettings()->SetTimeDilation(0.2f); } });
				At(T + 0.3f + 0.04f, [Id]() { SpellShot(Id.ToString() + TEXT("_1_Laden")); });
				At(T + 0.3f + 0.13f, [Id]() { SpellShot(Id.ToString() + TEXT("_2_Ausloesen")); });
				At(T + 0.3f + 0.19f, [Id]() { SpellShot(Id.ToString() + TEXT("_3_Strahl")); });
				At(T + 0.3f + 0.27f, [Id]() { SpellShot(Id.ToString() + TEXT("_4_Einschlag")); });
				// Kette: 2. und 3. Schlag im Kettenfenster (0,7 s nach dem Auslösen)
				At(T + 0.85f, [Weak]() { if (Weak.IsValid()) { Weak->TestCastSlot(0); } });
				At(T + 0.85f + 0.2f, [Id]() { SpellShot(Id.ToString() + TEXT("_6_Kette2")); }); // linke Hand
				At(T + 1.4f, [Weak]() { if (Weak.IsValid()) { Weak->TestCastSlot(0); } });
				At(T + 1.4f + 0.2f, [Id]() { SpellShot(Id.ToString() + TEXT("_6_Kette3")); });
				At(T + 1.4f + 0.3f, [Id]() { SpellShot(Id.ToString() + TEXT("_6_Kette3b")); });
				At(T + 1.4f + 1.1f, [Id]() { SpellShot(Id.ToString() + TEXT("_5_Danach")); }); // ~1 s nach dem 3. Schlag
				// Schuss auf den Boden (Brandfleck/Rauch): Blick 25° nach unten
				At(T + 2.9f, [Weak]()
				{
					if (Weak.IsValid() && Weak->GetController())
					{
						FRotator R = Weak->GetController()->GetControlRotation();
						R.Pitch = -25.f;
						Weak->GetController()->SetControlRotation(R);
					}
				});
				At(T + 3.1f, [Weak]() { if (Weak.IsValid()) { Weak->TestCastSlot(0); } });
				At(T + 3.1f + 0.3f, [Id]() { SpellShot(Id.ToString() + TEXT("_7_Boden")); });
				At(T + 3.1f + 1.2f, [Id]() { SpellShot(Id.ToString() + TEXT("_8_Boden_danach")); });
				// Diagnose: Strahl und Mündungsblitz frei in der Welt (nicht an der Hand), quer vor der Kamera
				At(T + 4.6f, [Weak, Id]()
				{
					const FEwigfelsSpellDef* Def = Weak.IsValid() ? Weak->GetCaster()->FindSpellDef(Id) : nullptr;
					if (!Def)
					{
						return;
					}
					const FVector Fwd = Weak->GetActorForwardVector();
					const FVector Right = Weak->GetActorRightVector();
					const FVector Mid = Weak->GetActorLocation() + Fwd * 500.f + FVector(0.f, 0.f, 60.f);
					const FVector End = Mid + Right * 300.f;
					UNiagaraComponent* Beam = EwigfelsSpellVisuals::SpawnNiagaraAt(Weak->GetWorld(), Def->Visual.Niagara, Mid - Right * 300.f, Right.Rotation(),
						Def->Visual.Color, 1.f, Def->Visual.GlowColor, Def->Visual.SparkColor, &End);
					UE_LOG(LogTemp, Display, TEXT("[Weisen-Test] frei: Strahl-Komponente=%s aktiv=%d System=%s gueltig=%d"), Beam ? TEXT("ja") : TEXT("nein"),
						Beam ? Beam->IsActive() : 0, Beam && Beam->GetAsset() ? *Beam->GetAsset()->GetName() : TEXT("-"),
						Beam && Beam->GetAsset() ? Beam->GetAsset()->IsValid() : 0);
					EwigfelsSpellVisuals::SpawnNiagaraAt(Weak->GetWorld(), Def->Visual.ReleaseNiagara, Mid + FVector(0.f, 0.f, 120.f), (-Fwd).Rotation(),
						Def->Visual.Color, 1.f, Def->Visual.GlowColor, Def->Visual.SparkColor, nullptr);
				});
				At(T + 4.6f + 0.05f, [Id]() { SpellShot(Id.ToString() + TEXT("_9_frei")); });
				At(T + 5.2f, [Weak]() { if (Weak.IsValid()) { Weak->GetWorldSettings()->SetTimeDilation(1.f); } });
				T += 5.6f;
				continue;
			}
			At(T + 0.36f, [Id]() { SpellShot(Id.ToString() + TEXT("_0")); });
			At(T + 0.4f, [Weak, Id]()
			{
				const UAnimInstance* Anim = Weak.IsValid() && Weak->GetMesh() ? Weak->GetMesh()->GetAnimInstance() : nullptr;
				const UAnimMontage* Montage = Anim ? Anim->GetCurrentActiveMontage() : nullptr;
				UE_LOG(LogTemp, Display, TEXT("[Weisen-Test] %s: nach 0,1 s Montage=%s"), *Id.ToString(), Montage ? *Montage->GetName() : TEXT("-"));
			});
			At(T + 0.6f, [Weak, Id]()
			{
				const UAnimInstance* Anim = Weak.IsValid() && Weak->GetMesh() ? Weak->GetMesh()->GetAnimInstance() : nullptr;
				const UAnimMontage* Montage = Anim ? Anim->GetCurrentActiveMontage() : nullptr;
				FText Msg; FLinearColor Color; float Alpha = 0.f;
				const bool bMsg = Weak.IsValid() && Weak->GetMessage(Msg, Color, Alpha);
				UE_LOG(LogTemp, Display, TEXT("[Weisen-Test] %s: Abklingzeit=%.1f Atem=%.0f Montage=%s Hinweis=%s"), *Id.ToString(),
					Weak.IsValid() ? Weak->GetCaster()->GetCooldownRemaining(Id) : -1.f, Weak.IsValid() ? Weak->GetCaster()->GetAtem() : -1.f,
					Montage ? *Montage->GetName() : TEXT("-"), bMsg ? *Msg.ToString() : TEXT("-"));
				SpellShot(Id.ToString() + TEXT("_a"));
			});
			At(T + 1.2f, [Id]() { SpellShot(Id.ToString() + TEXT("_b")); });
			T += 2.6f;
		}
		At(T + 0.5f, [bQuit]()
		{
			UE_LOG(LogTemp, Display, TEXT("[Weisen-Test] fertig"));
			if (bQuit)
			{
				FPlatformMisc::RequestExit(false);
			}
		});
	}

	FAutoConsoleCommandWithWorldAndArgs GTestSpells(
		TEXT("Ewigfels.Test.Weisen"),
		TEXT("Weisen nacheinander auf Platz 1 legen und wirken, Screenshots nach Saved/Screenshots/Weisen (ids als Argumente, quit = danach beenden)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			TArray<FName> Ids;
			for (const FString& A : Args)
			{
				if (A != TEXT("quit") && A != TEXT("bilder"))
				{
					Ids.Add(FName(*A));
				}
			}
			if (Ids.Num() == 0)
			{
				// Neueste Gruppe (Kampfweisen3.json); ältere Gruppen per Namen angeben
				for (const TCHAR* Id : { TEXT("prellschlag"), TEXT("pfeilnote"), TEXT("trommelfeuer"), TEXT("stosskadenz"), TEXT("spiegelklang"),
					TEXT("gegenklang"), TEXT("stillpunkt"), TEXT("reifpfad"), TEXT("funkenregen"), TEXT("erdweise") })
				{
					Ids.Add(FName(Id));
				}
			}
			RunSpells(World, Ids, Args.Contains(TEXT("quit")), Args.Contains(TEXT("bilder")));
		}));
}

#endif
