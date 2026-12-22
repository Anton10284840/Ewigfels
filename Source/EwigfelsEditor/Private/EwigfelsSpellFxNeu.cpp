// Copyright Ewigfels. Alle Rechte vorbehalten.

// Neuer Zauber-Look (docs/ZAUBER_LOOK.md), komplett selbst gebaut: Systeme in /Game/VFX/Neu, Materialien M_EwFx_* ohne fremde Texturen.
// Je Weise fünf Phasen: _Charge (Laden an der Fingerspitze), _Release (Mündungsblitz), NS_<id> (Strahl/Geschoss), _Impact (Einschlag
// mit Rauch, Glut, Hitzeflimmern) und der Brandfleck M_EwFx_Scorch (Nachglühen, Decal aus C++).
// Befehle:  Ewigfels.FX.Neu [id ...]            baut Materialien (falls nötig) + Systeme (auch "regen" = /Game/VFX/Wetter/NS_Regen)
//           Ewigfels.FX.Notify <Montage> [l|b]   setzt "Zauber los" auf den schnellsten Moment der Fingerspitze

#include "EwigfelsFxMaterials.h"
#include "EwigfelsVfxBuilder.h"
#include "AnimationBlueprintLibrary.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "EditorAssetLibrary.h"
#include "HAL/IConsoleManager.h"
#include "Misc/PackageName.h"
#include "Magic/EwigfelsAnimNotify_SpellRelease.h"
#include "NiagaraLightRendererProperties.h"

// Bausteine aus EwigfelsSpellVfx.cpp (dort mit Standardwerten definiert; hier ohne, damit Unity-Builds nicht doppelt definieren)
namespace EwigfelsSpellVfx
{
	void StandardUser(FEwigfelsVfxBuilder& V, const FLinearColor& Color, const FLinearColor& Glow, const FLinearColor& Spark);
	FString Hdr(const TCHAR* Param, float Mul, float Alpha);
	FName Beam(FEwigfelsVfxBuilder& V, const TCHAR* Name, int32 Points, float Width, float Life, const FString& Color, float Jitter, float JitterDelay);
	FName Flash(FEwigfelsVfxBuilder& V, const TCHAR* Name, float Size, float Life, const FString& Color);
	FName Sparks(FEwigfelsVfxBuilder& V, const TCHAR* Name, int32 Count, float SpeedMin, float SpeedMax, float Size, const FString& Color);
	FName Embers(FEwigfelsVfxBuilder& V, const TCHAR* Name, int32 Count, float Radius, const FString& Color);
	FName Puff(FEwigfelsVfxBuilder& V, const TCHAR* Name, int32 Count, float SizeMin, float SizeMax, float LifeMin, float LifeMax, float SpeedMin, float SpeedMax,
		float GravityZ, const FString& Color);
	FName Stream(FEwigfelsVfxBuilder& V, const TCHAR* Name, float Rate, float SizeMin, float SizeMax, float LifeMin, float LifeMax, float SpeedMin, float SpeedMax,
		float GravityZ, const FString& Color, float Radius);
	FName Core(FEwigfelsVfxBuilder& V, const TCHAR* Name, float Size, const FString& Color);
	FName Trail(FEwigfelsVfxBuilder& V, const TCHAR* Name, float Rate, float Width, float Life, const FString& Color);
}

namespace EwigfelsFxNeu
{
	using B = FEwigfelsVfxBuilder;
	namespace S = EwigfelsSpellVfx;

	const TCHAR* NeuFolder = TEXT("/Game/VFX/Neu");
	const TCHAR* ScriptPS = TEXT("ParticleSpawnScript");
	const TCHAR* ScriptPU = TEXT("ParticleUpdateScript");

	/** Material M_EwFx_<Name> auf Renderer 0; Streak richtet sich an der Flugrichtung aus. */
	FName Fx(B& V, FName E, const TCHAR* Name)
	{
		const FString Path = EwigfelsFxMaterials::Path(*(FString(TEXT("M_EwFx_")) + Name));
		const bool bStretch = FCString::Strcmp(Name, TEXT("Streak")) == 0;
		V.Renderer(E, 0, FString::Printf(TEXT("{\"Material\":{\"refPath\":\"%s\"}%s}"), *Path, bStretch ? TEXT(",\"Alignment\":\"VelocityAligned\"") : TEXT("")));
		return E;
	}

	/** Gestreckte Funken: schmal und lang (Breite × Länge in cm), Länge zeigt in Flugrichtung. */
	void Stretch(B& V, FName E, float Width, float Length)
	{
		V.SetEnum(E, ScriptPS, TEXT("InitializeParticle"), TEXT("Sprite Size Mode"), TEXT("Non-Uniform"));
		V.Set(E, ScriptPS, TEXT("InitializeParticle"), TEXT("Sprite Size"), B::V2(FVector2f(Width, Length)));
	}

	/** Echtes Punktlicht aus den Partikeln (Niagara-Licht-Renderer): Radius = Partikelgröße × RadiusScale. */
	void Light(B& V, FName E, float RadiusScale)
	{
		V.AddRenderer(E, UNiagaraLightRendererProperties::StaticClass(),
			FString::Printf(TEXT("{\"RadiusScale\":%.2f,\"bUseInverseSquaredFalloff\":false,\"DefaultExponent\":2.0}"), RadiusScale));
	}

	/** Wirbel statt gerader Bahnen (Curl Noise): Glut und Funken tanzen. */
	void Curl(B& V, FName E, float Strength, float Frequency)
	{
		const FName M = V.AddModule(E, ScriptPU, TEXT("/Niagara/Modules/Update/Forces/CurlNoiseForce"));
		V.Set(E, ScriptPU, *M.ToString(), TEXT("Noise Strength"), B::F(Strength));
		V.Set(E, ScriptPU, *M.ToString(), TEXT("Noise Frequency"), B::F(Frequency));
	}

	const FString White = B::Col(FLinearColor(1.f, 1.f, 1.f, 1.f));
	const FString Soot = B::Col(FLinearColor(0.16f, 0.14f, 0.13f, 0.85f));

	// ---------------------------------------------------------------- Funkenstoß (Scintivox): Schaden = Rot/Orange

	bool Funkenstoss()
	{
		// Kern fast weiß (heiß), Glühen rot-orange, Funken orange-gelb
		const FLinearColor Core(1.f, 0.82f, 0.6f), Glow(1.f, 0.26f, 0.04f), Spark(1.f, 0.55f, 0.15f);
		bool bOk = true;
		{
			// Laden: Energie zieht sich an der Fingerspitze zusammen, Kern flackert, kleine Hex-Rune, echtes Licht
			B V;
			if (!V.Begin(TEXT("NS_funkenstoss_Charge"), NeuFolder)) { return false; }
			S::StandardUser(V, Core, Glow, Spark);
			const FName Sog = S::Stream(V, TEXT("Sog"), 180.f, 1.5f, 3.f, 0.14f, 0.22f, -180.f, -110.f, 0.f, S::Hdr(TEXT("User.SparkColor"), 16.f, 1.f), 28.f);
			V.EmitterData(Sog, TEXT("{\"bLocalSpace\":true}"));
			Fx(V, Sog, TEXT("Streak"));
			Stretch(V, Sog, 1.2f, 9.f);
			Fx(V, S::Core(V, TEXT("Kern"), 10.f, S::Hdr(TEXT("User.Color"), 18.f, 1.f)), TEXT("Glow"));
			const FName Halo = Fx(V, S::Core(V, TEXT("Halo"), 40.f, S::Hdr(TEXT("User.GlowColor"), 3.f, 0.5f)), TEXT("Glow"));
			Light(V, Halo, 4.f);
			Fx(V, S::Core(V, TEXT("Rune"), 40.f, S::Hdr(TEXT("User.GlowColor"), 8.f, 1.f)), TEXT("Hex"));
			bOk &= V.Finish();
		}
		{
			// Auslösen: weißer Blitz an den Fingern, Hex-Rune blitzt auf, Funken sprühen nach vorn, Luft flimmert
			B V;
			if (!V.Begin(TEXT("NS_funkenstoss_Release"), NeuFolder)) { return false; }
			S::StandardUser(V, Core, Glow, Spark);
			const FName Blitz = Fx(V, S::Flash(V, TEXT("Blitz"), 40.f, 0.06f, S::Hdr(TEXT("User.Color"), 14.f, 1.f)), TEXT("Glow"));
			Light(V, Blitz, 5.f);
			Fx(V, S::Flash(V, TEXT("Rune"), 80.f, 0.22f, S::Hdr(TEXT("User.GlowColor"), 9.f, 1.f)), TEXT("Hex"));
			const FName Spray = Fx(V, S::Sparks(V, TEXT("Spruehen"), 26, 400.f, 1000.f, 1.f, S::Hdr(TEXT("User.SparkColor"), 14.f, 1.f)), TEXT("Streak"));
			Stretch(V, Spray, 1.2f, 12.f);
			Fx(V, S::Flash(V, TEXT("Flimmern"), 40.f, 0.25f, White), TEXT("Distort"));
			bOk &= V.Finish();
		}
		{
			// Strahl: dünner weißer Kern, rot-oranger Saum, zuckende Äste (End-Punkt = User.BeamEnd)
			B V;
			if (!V.Begin(TEXT("NS_funkenstoss"), NeuFolder)) { return false; }
			S::StandardUser(V, Core, Glow, Spark);
			V.UserVec3(TEXT("User.BeamEnd"), FVector3f(800.f, 0.f, 0.f));
			Fx(V, S::Beam(V, TEXT("Saum"), 14, 26.f, 0.16f, S::Hdr(TEXT("User.GlowColor"), 8.f, 0.6f), 6.f, 0.04f), TEXT("Beam"));
			Fx(V, S::Beam(V, TEXT("Kern"), 20, 5.f, 0.16f, S::Hdr(TEXT("User.Color"), 30.f, 1.f), 4.f, 0.04f), TEXT("Beam"));
			Fx(V, S::Beam(V, TEXT("Aeste"), 12, 2.f, 0.1f, S::Hdr(TEXT("User.SparkColor"), 20.f, 1.f), 14.f, 0.03f), TEXT("Beam"));
			bOk &= V.Finish();
		}
		{
			// Leuchtkopf: fliegt in 0,07 s zum Ziel (C++ bewegt ihn), zieht eine Spur – so ist der Strahl auch von hinten lesbar
			B V;
			if (!V.Begin(TEXT("NS_funkenstoss_Tracer"), NeuFolder)) { return false; }
			S::StandardUser(V, Core, Glow, Spark);
			const FName Kopf = Fx(V, S::Core(V, TEXT("Kopf"), 20.f, S::Hdr(TEXT("User.Color"), 16.f, 1.f)), TEXT("Glow"));
			Light(V, Kopf, 4.f);
			Fx(V, S::Trail(V, TEXT("Spur"), 900.f, 12.f, 0.14f, S::Hdr(TEXT("User.GlowColor"), 9.f, 0.8f)), TEXT("Beam"));
			Fx(V, S::Trail(V, TEXT("Spurkern"), 900.f, 3.f, 0.1f, S::Hdr(TEXT("User.Color"), 24.f, 1.f)), TEXT("Beam"));
			bOk &= V.Finish();
		}
		{
			// Einschlag: Lichtblitz, holografischer Hex-Ring, gestreckte Funken, tanzende Glut, Rauch, Hitzeflimmern
			B V;
			if (!V.Begin(TEXT("NS_funkenstoss_Impact"), NeuFolder)) { return false; }
			S::StandardUser(V, Core, Glow, Spark);
			const FName Blitz = Fx(V, S::Flash(V, TEXT("Blitz"), 120.f, 0.08f, S::Hdr(TEXT("User.Color"), 12.f, 1.f)), TEXT("Glow"));
			Light(V, Blitz, 4.f);
			Fx(V, S::Flash(V, TEXT("Ring"), 200.f, 0.35f, S::Hdr(TEXT("User.GlowColor"), 9.f, 1.f)), TEXT("Hex"));
			const FName Funken = Fx(V, S::Sparks(V, TEXT("Funken"), 90, 500.f, 1600.f, 1.f, S::Hdr(TEXT("User.SparkColor"), 16.f, 1.f)), TEXT("Streak"));
			Stretch(V, Funken, 1.5f, 18.f);
			const FName Glut = Fx(V, S::Embers(V, TEXT("Glut"), 30, 20.f, S::Hdr(TEXT("User.SparkColor"), 8.f, 1.f)), TEXT("Glow"));
			Curl(V, Glut, 300.f, 0.02f);
			Fx(V, S::Puff(V, TEXT("Rauch"), 8, 70.f, 150.f, 1.0f, 1.8f, 30.f, 110.f, 40.f, Soot), TEXT("Smoke"));
			Fx(V, S::Flash(V, TEXT("Flimmern"), 90.f, 0.3f, White), TEXT("Distort"));
			bOk &= V.Finish();
		}
		return bOk;
	}

	// ---------------------------------------------------------------- Baukasten: alle übrigen Weisen im Funkenstoß-Stil
	// Eine Zeile in Looks[] = eine Weise. Kategorie bestimmt die Farbe, Art die Form des Haupteffekts.

	enum class EKind : uint8 { Beam, Projectile, Cone, Area, Self, Ground, Shield };

	/** 0 Schaden (Rot/Orange), 1 Kraft (Violett), 2 Kontrolle (Gelb), 3 Schutz (Blau), 4 dunkle Magie (Grün). */
	struct FLook
	{
		const TCHAR* Id;
		EKind Kind;
		int32 Cat;
		float Size; // Haupteffekt in cm (Kreis/Welle: Radius bzw. Reichweite), sonst 100
	};

	void CatColors(int32 Cat, FLinearColor& C, FLinearColor& G, FLinearColor& Sp)
	{
		switch (Cat)
		{
		case 1:  C = FLinearColor(0.92f, 0.84f, 1.f); G = FLinearColor(0.45f, 0.1f, 1.f);  Sp = FLinearColor(0.75f, 0.5f, 1.f);  break;
		case 2:  C = FLinearColor(1.f, 0.96f, 0.78f); G = FLinearColor(1.f, 0.72f, 0.06f); Sp = FLinearColor(1.f, 0.88f, 0.4f);  break;
		case 3:  C = FLinearColor(0.84f, 0.93f, 1.f); G = FLinearColor(0.08f, 0.42f, 1.f); Sp = FLinearColor(0.45f, 0.72f, 1.f); break;
		case 4:  C = FLinearColor(0.82f, 1.f, 0.86f); G = FLinearColor(0.1f, 0.85f, 0.25f); Sp = FLinearColor(0.5f, 1.f, 0.55f); break;
		default: C = FLinearColor(1.f, 0.82f, 0.6f);  G = FLinearColor(1.f, 0.26f, 0.04f); Sp = FLinearColor(1.f, 0.55f, 0.15f); break;
		}
	}

	bool Begin(B& V, const FLook& L, const TCHAR* Suffix)
	{
		if (!V.Begin(FString::Printf(TEXT("NS_%s%s"), L.Id, Suffix), NeuFolder))
		{
			return false;
		}
		FLinearColor C, G, Sp;
		CatColors(L.Cat, C, G, Sp);
		S::StandardUser(V, C, G, Sp);
		return true;
	}

	bool KitCharge(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Charge"))) { return false; }
		const FName Sog = S::Stream(V, TEXT("Sog"), 180.f, 1.5f, 3.f, 0.14f, 0.22f, -180.f, -110.f, 0.f, S::Hdr(TEXT("User.SparkColor"), 16.f, 1.f), 28.f);
		V.EmitterData(Sog, TEXT("{\"bLocalSpace\":true}"));
		Fx(V, Sog, TEXT("Streak"));
		Stretch(V, Sog, 1.2f, 9.f);
		Fx(V, S::Core(V, TEXT("Kern"), 10.f, S::Hdr(TEXT("User.Color"), 18.f, 1.f)), TEXT("Glow"));
		const FName Halo = Fx(V, S::Core(V, TEXT("Halo"), 40.f, S::Hdr(TEXT("User.GlowColor"), 3.f, 0.5f)), TEXT("Glow"));
		Light(V, Halo, 4.f);
		Fx(V, S::Core(V, TEXT("Rune"), 40.f, S::Hdr(TEXT("User.GlowColor"), 8.f, 1.f)), TEXT("Hex"));
		return V.Finish();
	}

	bool KitRelease(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Release"))) { return false; }
		const FName Blitz = Fx(V, S::Flash(V, TEXT("Blitz"), 40.f, 0.06f, S::Hdr(TEXT("User.Color"), 14.f, 1.f)), TEXT("Glow"));
		Light(V, Blitz, 5.f);
		Fx(V, S::Flash(V, TEXT("Rune"), 80.f, 0.22f, S::Hdr(TEXT("User.GlowColor"), 9.f, 1.f)), TEXT("Hex"));
		const FName Spray = Fx(V, S::Sparks(V, TEXT("Spruehen"), 26, 400.f, 1000.f, 1.f, S::Hdr(TEXT("User.SparkColor"), 14.f, 1.f)), TEXT("Streak"));
		Stretch(V, Spray, 1.2f, 12.f);
		Fx(V, S::Flash(V, TEXT("Flimmern"), 40.f, 0.25f, White), TEXT("Distort"));
		return V.Finish();
	}

	bool KitImpact(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Impact"))) { return false; }
		const FName Blitz = Fx(V, S::Flash(V, TEXT("Blitz"), 120.f, 0.08f, S::Hdr(TEXT("User.Color"), 12.f, 1.f)), TEXT("Glow"));
		Light(V, Blitz, 4.f);
		Fx(V, S::Flash(V, TEXT("Ring"), 200.f, 0.35f, S::Hdr(TEXT("User.GlowColor"), 9.f, 1.f)), TEXT("Hex"));
		const FName Funken = Fx(V, S::Sparks(V, TEXT("Funken"), 70, 500.f, 1500.f, 1.f, S::Hdr(TEXT("User.SparkColor"), 16.f, 1.f)), TEXT("Streak"));
		Stretch(V, Funken, 1.5f, 18.f);
		const FName Glut = Fx(V, S::Embers(V, TEXT("Glut"), 24, 20.f, S::Hdr(TEXT("User.SparkColor"), 8.f, 1.f)), TEXT("Glow"));
		Curl(V, Glut, 300.f, 0.02f);
		Fx(V, S::Puff(V, TEXT("Rauch"), 6, 70.f, 150.f, 1.0f, 1.8f, 30.f, 110.f, 40.f, Soot), TEXT("Smoke"));
		return V.Finish();
	}

	bool KitTracer(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Tracer"))) { return false; }
		const FName Kopf = Fx(V, S::Core(V, TEXT("Kopf"), 20.f, S::Hdr(TEXT("User.Color"), 16.f, 1.f)), TEXT("Glow"));
		Light(V, Kopf, 4.f);
		Fx(V, S::Trail(V, TEXT("Spur"), 900.f, 12.f, 0.14f, S::Hdr(TEXT("User.GlowColor"), 9.f, 0.8f)), TEXT("Beam"));
		Fx(V, S::Trail(V, TEXT("Spurkern"), 900.f, 3.f, 0.1f, S::Hdr(TEXT("User.Color"), 24.f, 1.f)), TEXT("Beam"));
		return V.Finish();
	}

	/** Haupteffekt je Art (NS_<id>). */
	bool KitMain(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT(""))) { return false; }
		const float R = FMath::Max(L.Size, 50.f);
		switch (L.Kind)
		{
		case EKind::Beam:
			V.UserVec3(TEXT("User.BeamEnd"), FVector3f(800.f, 0.f, 0.f));
			Fx(V, S::Beam(V, TEXT("Saum"), 14, 26.f, 0.2f, S::Hdr(TEXT("User.GlowColor"), 8.f, 0.6f), 6.f, 0.04f), TEXT("Beam"));
			Fx(V, S::Beam(V, TEXT("Kern"), 20, 5.f, 0.2f, S::Hdr(TEXT("User.Color"), 30.f, 1.f), 4.f, 0.04f), TEXT("Beam"));
			Fx(V, S::Beam(V, TEXT("Aeste"), 12, 2.f, 0.12f, S::Hdr(TEXT("User.SparkColor"), 20.f, 1.f), 14.f, 0.03f), TEXT("Beam"));
			break;
		case EKind::Projectile:
		{
			// Geschoss: heller Kern, Halo mit Licht, drehende Hex-Rune, Leuchtspur, fallende Funken
			Fx(V, S::Core(V, TEXT("Kern"), 14.f, S::Hdr(TEXT("User.Color"), 16.f, 1.f)), TEXT("Glow"));
			const FName Halo = Fx(V, S::Core(V, TEXT("Halo"), 50.f, S::Hdr(TEXT("User.GlowColor"), 3.f, 0.5f)), TEXT("Glow"));
			Light(V, Halo, 5.f);
			Fx(V, S::Core(V, TEXT("Rune"), 36.f, S::Hdr(TEXT("User.GlowColor"), 7.f, 1.f)), TEXT("Hex"));
			Fx(V, S::Trail(V, TEXT("Spur"), 120.f, 12.f, 0.25f, S::Hdr(TEXT("User.GlowColor"), 8.f, 0.8f)), TEXT("Beam"));
			Fx(V, S::Trail(V, TEXT("Spurkern"), 120.f, 3.f, 0.15f, S::Hdr(TEXT("User.Color"), 20.f, 1.f)), TEXT("Beam"));
			const FName Funken = Fx(V, S::Stream(V, TEXT("Funken"), 40.f, 1.f, 2.f, 0.3f, 0.5f, 20.f, 60.f, -200.f, S::Hdr(TEXT("User.SparkColor"), 10.f, 1.f), 6.f), TEXT("Streak"));
			Stretch(V, Funken, 1.f, 8.f);
			break;
		}
		case EKind::Cone:
		{
			// Welle nach vorn: Funkenfront, farbiger Nebel, große Hex-Rune vor der Hand
			const FName Blitz = Fx(V, S::Flash(V, TEXT("Blitz"), 80.f, 0.1f, S::Hdr(TEXT("User.Color"), 10.f, 1.f)), TEXT("Glow"));
			Light(V, Blitz, 4.f);
			Fx(V, S::Flash(V, TEXT("Rune"), 160.f, 0.3f, S::Hdr(TEXT("User.GlowColor"), 8.f, 1.f)), TEXT("Hex"));
			const FName Welle = Fx(V, S::Sparks(V, TEXT("Welle"), 120, R * 1.2f, R * 2.5f, 1.f, S::Hdr(TEXT("User.SparkColor"), 12.f, 1.f)), TEXT("Streak"));
			Stretch(V, Welle, 1.5f, 20.f);
			Fx(V, S::Puff(V, TEXT("Nebel"), 14, 80.f, 160.f, 0.5f, 0.8f, R * 0.8f, R * 1.6f, 0.f, S::Hdr(TEXT("User.GlowColor"), 1.5f, 0.35f)), TEXT("Smoke"));
			break;
		}
		case EKind::Area:
		{
			// Kreis um die Figur: großer Hex-Ring, Glut im Radius, Staub
			const FName Blitz = Fx(V, S::Flash(V, TEXT("Blitz"), R * 0.8f, 0.12f, S::Hdr(TEXT("User.Color"), 8.f, 1.f)), TEXT("Glow"));
			Light(V, Blitz, 3.f);
			Fx(V, S::Flash(V, TEXT("Ring"), R * 2.f, 0.5f, S::Hdr(TEXT("User.GlowColor"), 7.f, 1.f)), TEXT("Hex"));
			const FName Glut = Fx(V, S::Embers(V, TEXT("Glut"), 60, R * 0.6f, S::Hdr(TEXT("User.SparkColor"), 8.f, 1.f)), TEXT("Glow"));
			Curl(V, Glut, 300.f, 0.02f);
			Fx(V, S::Puff(V, TEXT("Staub"), 12, 100.f, 200.f, 0.8f, 1.4f, 200.f, 500.f, 30.f, Soot), TEXT("Smoke"));
			break;
		}
		case EKind::Self:
		{
			// Aura am Körper: aufsteigende Funken, Hex-Rune, weiches Licht (endet nach vfx.duration)
			const FName Aura = S::Stream(V, TEXT("Aura"), 60.f, 1.5f, 3.f, 0.5f, 0.9f, 40.f, 120.f, 150.f, S::Hdr(TEXT("User.SparkColor"), 8.f, 1.f), 40.f);
			V.EmitterData(Aura, TEXT("{\"bLocalSpace\":true}"));
			Fx(V, Aura, TEXT("Streak"));
			Stretch(V, Aura, 1.f, 8.f);
			Fx(V, S::Core(V, TEXT("Rune"), 120.f, S::Hdr(TEXT("User.GlowColor"), 5.f, 0.8f)), TEXT("Hex"));
			const FName Halo = Fx(V, S::Core(V, TEXT("Halo"), 90.f, S::Hdr(TEXT("User.GlowColor"), 2.f, 0.4f)), TEXT("Glow"));
			Light(V, Halo, 4.f);
			break;
		}
		case EKind::Ground:
		{
			// Vorwarnung am Boden: Hex-Kreis im Radius, aufsteigende Funken (endet nach vfx.duration)
			const FName Warn = Fx(V, S::Core(V, TEXT("Warnung"), R * 2.f, S::Hdr(TEXT("User.GlowColor"), 4.f, 0.7f)), TEXT("Hex"));
			Light(V, Warn, 1.f);
			const FName Funken = Fx(V, S::Stream(V, TEXT("Funken"), 30.f, 1.f, 2.f, 0.4f, 0.8f, 60.f, 160.f, 120.f, S::Hdr(TEXT("User.SparkColor"), 8.f, 1.f), R * 0.6f), TEXT("Streak"));
			Stretch(V, Funken, 1.f, 8.f);
			break;
		}
		case EKind::Shield:
		{
			// Schild vor der Hand: großes Hex-Sechseck, heller Kern in der Handfläche, kreisende Funken
			Fx(V, S::Core(V, TEXT("Schild"), 120.f, S::Hdr(TEXT("User.GlowColor"), 4.f, 0.9f)), TEXT("Hex"));
			const FName Kern = Fx(V, S::Core(V, TEXT("Kern"), 40.f, S::Hdr(TEXT("User.Color"), 6.f, 1.f)), TEXT("Glow"));
			Light(V, Kern, 4.f);
			const FName Funken = S::Stream(V, TEXT("Funken"), 40.f, 1.f, 2.f, 0.3f, 0.6f, 20.f, 60.f, 0.f, S::Hdr(TEXT("User.SparkColor"), 8.f, 1.f), 70.f);
			V.EmitterData(Funken, TEXT("{\"bLocalSpace\":true}"));
			Fx(V, Funken, TEXT("Streak"));
			break;
		}
		}
		return V.Finish();
	}

	bool KitBuild(const FLook& L)
	{
		bool bOk = KitCharge(L) && KitMain(L) && KitImpact(L);
		if (L.Kind == EKind::Beam || L.Kind == EKind::Projectile)
		{
			bOk &= KitRelease(L);
		}
		if (L.Kind == EKind::Beam)
		{
			bOk &= KitTracer(L);
		}
		return bOk;
	}

	// Eine Zeile je Weise (Reihenfolge egal). Format: { TEXT("id"), EKind::Art, Kategorie, Größe },
	const FLook Looks[] = {
		{ TEXT("glockenschild"), EKind::Shield, 3, 100.f },
		{ TEXT("reinklang_konter"), EKind::Projectile, 3, 100.f },
		{ TEXT("hammerton"), EKind::Cone, 1, 650.f },
		{ TEXT("glutweise"), EKind::Projectile, 0, 100.f },
		{ TEXT("frostweise"), EKind::Projectile, 2, 100.f },
		{ TEXT("paukenschlag"), EKind::Area, 1, 520.f },
		{ TEXT("haltelied"), EKind::Projectile, 2, 100.f },
		{ TEXT("ziehklang"), EKind::Beam, 1, 100.f },
		{ TEXT("sturmweise"), EKind::Beam, 0, 100.f },
		{ TEXT("splitterchor"), EKind::Cone, 0, 900.f },
		{ TEXT("bassbrecher"), EKind::Area, 1, 480.f },
		{ TEXT("wirbelschlag"), EKind::Area, 1, 420.f },
		{ TEXT("wiegenlied"), EKind::Cone, 2, 1100.f },
		{ TEXT("atemwende"), EKind::Self, 3, 100.f },
		{ TEXT("windstoss"), EKind::Cone, 1, 1200.f },
		{ TEXT("flutweise"), EKind::Cone, 1, 1000.f },
		{ TEXT("hagelchor"), EKind::Projectile, 0, 100.f },
		{ TEXT("donnerkeil"), EKind::Projectile, 0, 100.f },
		{ TEXT("wirbelflut"), EKind::Area, 1, 800.f },
		{ TEXT("felsfaust"), EKind::Projectile, 0, 100.f },
		{ TEXT("glutpeitsche"), EKind::Beam, 0, 100.f },
		{ TEXT("prellschlag"), EKind::Projectile, 1, 100.f },
		{ TEXT("pfeilnote"), EKind::Projectile, 0, 100.f },
		{ TEXT("trommelfeuer"), EKind::Projectile, 0, 100.f },
		{ TEXT("stosskadenz"), EKind::Cone, 1, 260.f },
		{ TEXT("spiegelklang"), EKind::Self, 3, 100.f },
		{ TEXT("gegenklang"), EKind::Projectile, 2, 100.f },
		{ TEXT("stillpunkt"), EKind::Area, 2, 400.f },
		{ TEXT("reifpfad"), EKind::Self, 2, 100.f },
		{ TEXT("funkenregen"), EKind::Ground, 0, 350.f },
		{ TEXT("erdweise"), EKind::Ground, 1, 180.f },
		{ TEXT("zerrzeichen"), EKind::Beam, 2, 100.f },
		{ TEXT("wachsschein"), EKind::Projectile, 2, 100.f },
		{ TEXT("verstummen"), EKind::Area, 4, 750.f },
		{ TEXT("farbraub"), EKind::Ground, 4, 600.f },
		{ TEXT("entzeichen"), EKind::Beam, 4, 100.f },
		{ TEXT("grundrune"), EKind::Area, 4, 1200.f },
		{ TEXT("gleitschleier"), EKind::Self, 3, 100.f },
		{ TEXT("laternenlicht"), EKind::Self, 2, 100.f },
		{ TEXT("spurschein"), EKind::Self, 2, 100.f },
		{ TEXT("schattensiegel"), EKind::Self, 4, 100.f },
		{ TEXT("kletterhauch"), EKind::Self, 1, 100.f },
		{ TEXT("nachbildschritt"), EKind::Self, 4, 100.f },
		{ TEXT("lichtwand"), EKind::Ground, 3, 260.f },
		{ TEXT("bannkreis"), EKind::Ground, 3, 420.f },
		{ TEXT("fesselkanon"), EKind::Projectile, 2, 100.f },
		{ TEXT("nebelsiegel"), EKind::Ground, 3, 800.f },
		{ TEXT("echokoeder"), EKind::Ground, 2, 120.f },
		{ TEXT("spiegelbild"), EKind::Ground, 2, 120.f },
		{ TEXT("belebung"), EKind::Ground, 1, 220.f },
		{ TEXT("stummer_kreis"), EKind::Ground, 4, 350.f },
		{ TEXT("leichtschein"), EKind::Beam, 1, 100.f },
		{ TEXT("wiederschein"), EKind::Beam, 3, 100.f },
		{ TEXT("klinkenzauber"), EKind::Beam, 2, 100.f },
		{ TEXT("lockruf"), EKind::Ground, 2, 300.f },
		{ TEXT("schrumpfschein"), EKind::Beam, 1, 100.f },
		{ TEXT("formwandel"), EKind::Beam, 2, 100.f },
		{ TEXT("seelenecho"), EKind::Beam, 4, 100.f },
		{ TEXT("rueckschein"), EKind::Beam, 4, 100.f },
	};

	// ---------------------------------------------------------------- Wetter: Regen (Benchmark-Szene, kein Zauber)

	/** Flache Scheibe statt Kugel: Partikel entstehen auf einer Ebene (Radius in cm), optional nach unten versetzt. */
	void Disc(B& V, FName E, float Radius, float OffsetZ)
	{
		V.Set(E, ScriptPS, TEXT("ShapeLocation"), TEXT("Sphere Radius"), B::F(Radius));
		V.Set(E, ScriptPS, TEXT("ShapeLocation"), TEXT("Non Uniform Scale"), B::V3(FVector3f(1.f, 1.f, 0.01f)));
		if (OffsetZ != 0.f)
		{
			V.SetEnum(E, ScriptPS, TEXT("ShapeLocation"), TEXT("Offset Mode"), TEXT("Default"));
			V.Set(E, ScriptPS, TEXT("ShapeLocation"), TEXT("Offset"), B::V3(FVector3f(0.f, 0.f, OffsetZ)));
		}
	}

	/** NS_Regen: Tropfen fallen aus 25 m Höhe als dünne Striche, am Boden kurze Spritzer. Actor bei Z = 2500 setzen. */
	bool Regen()
	{
		B V;
		if (!V.Begin(TEXT("NS_Regen"), TEXT("/Game/VFX/Wetter"))) { return false; }
		const FString Tropfen = B::Col(FLinearColor(0.75f, 0.8f, 0.88f, 0.35f));
		const FString Spritzer = B::Col(FLinearColor(0.8f, 0.85f, 0.9f, 0.45f));
		const FName T = S::Stream(V, TEXT("Tropfen"), 4000.f, 1.f, 1.f, 1.35f, 1.45f, 0.f, 0.f, -2600.f, Tropfen, 2500.f);
		Disc(V, T, 2500.f, 0.f);
		Fx(V, T, TEXT("Streak"));
		Stretch(V, T, 0.5f, 55.f);
		const FName P = S::Stream(V, TEXT("Spritzer"), 1200.f, 1.f, 1.f, 0.1f, 0.18f, 60.f, 140.f, -980.f, Spritzer, 2500.f);
		Disc(V, P, 2500.f, -2490.f);
		Fx(V, P, TEXT("Streak"));
		Stretch(V, P, 0.6f, 5.f);
		return V.Finish();
	}

	int32 Build(const TArray<FString>& Ids)
	{
		struct FEntry { const TCHAR* Id; bool (*Fn)(); };
		const FEntry All[] = { { TEXT("funkenstoss"), &Funkenstoss }, { TEXT("regen"), &Regen } };
		if (!EwigfelsFxMaterials::AllExist() || Ids.Contains(TEXT("materialien")))
		{
			EwigfelsFxMaterials::BuildAll();
		}
		int32 Built = 0;
		for (const FEntry& Entry : All)
		{
			if (Ids.Num() == 0 || Ids.Contains(Entry.Id))
			{
				Built += Entry.Fn() ? 1 : 0;
			}
		}
		for (const FLook& L : Looks)
		{
			if (Ids.Num() == 0 || Ids.Contains(L.Id))
			{
				Built += KitBuild(L) ? 1 : 0;
			}
		}
		UE_LOG(LogTemp, Display, TEXT("[Ewigfels FX] neuer Look: %d Weise(n) ohne Fehler"), Built);
		return Built;
	}

	// ---------------------------------------------------------------- Anim Notify "Zauber los"

	/** Setzt "Zauber los" in die Montage: auf den Moment, in dem sich die Fingerspitze am schnellsten bewegt (= Wurf). */
	void PlaceNotify(const TArray<FString>& Args)
	{
		if (Args.Num() == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Ewigfels FX] Aufruf: Ewigfels.FX.Notify /Game/.../AM_Name [l|b]"));
			return;
		}
		FString Path = Args[0];
		if (!Path.Contains(TEXT(".")))
		{
			Path += TEXT(".") + FPackageName::GetShortName(Path);
		}
		const EEwigfelsCastHand Hand = Args.Num() > 1 && Args[1].StartsWith(TEXT("l")) ? EEwigfelsCastHand::Left
			: (Args.Num() > 1 && Args[1].StartsWith(TEXT("b")) ? EEwigfelsCastHand::Both : EEwigfelsCastHand::Right);
		UAnimMontage* Montage = LoadObject<UAnimMontage>(nullptr, *Path);
		if (!Montage || Montage->SlotAnimTracks.Num() == 0 || Montage->SlotAnimTracks[0].AnimTrack.AnimSegments.Num() == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Ewigfels FX] Montage %s fehlt oder ist leer"), *Path);
			return;
		}
		const FAnimSegment& Seg = Montage->SlotAnimTracks[0].AnimTrack.AnimSegments[0];
		UAnimSequence* Seq = Cast<UAnimSequence>(Seg.GetAnimReference());
		const USkeleton* Skeleton = Seq ? Seq->GetSkeleton() : nullptr;
		if (!Skeleton)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Ewigfels FX] %s: keine Animation mit Skelett im ersten Abschnitt"), *Path);
			return;
		}
		// Knochenkette Wurzel → Fingerspitze (lokale Posen werden aufmultipliziert = Position im Mesh-Raum)
		const FReferenceSkeleton& Ref = Skeleton->GetReferenceSkeleton();
		const bool bLeft = Hand == EEwigfelsCastHand::Left;
		int32 Bone = Ref.FindBoneIndex(bLeft ? TEXT("index_03_l") : TEXT("index_03_r"));
		if (Bone == INDEX_NONE)
		{
			Bone = Ref.FindBoneIndex(bLeft ? TEXT("hand_l") : TEXT("hand_r"));
		}
		TArray<FName> Chain;
		for (int32 I = Bone; I != INDEX_NONE; I = Ref.GetParentIndex(I))
		{
			Chain.Insert(Ref.GetBoneName(I), 0);
		}
		if (Chain.Num() == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Ewigfels FX] %s: Finger-Knochen nicht gefunden"), *Path);
			return;
		}
		const float Step = 1.f / 60.f;
		const float From = Seg.AnimStartTime;
		const float To = FMath::Max(Seg.AnimEndTime, From + Step);
		FVector Prev = FVector::ZeroVector;
		float BestSpeed = -1.f;
		float BestTime = From;
		for (float T = From; T <= To; T += Step)
		{
			TArray<FTransform> Poses;
			UAnimationBlueprintLibrary::GetBonePosesForTime(Seq, Chain, T, false, Poses);
			FTransform Acc = FTransform::Identity;
			for (const FTransform& P : Poses)
			{
				Acc = P * Acc;
			}
			const FVector Pos = Acc.GetLocation();
			if (T > From + 0.04f)
			{
				const float Speed = FVector::Dist(Pos, Prev) / Step;
				if (Speed > BestSpeed)
				{
					BestSpeed = Speed;
					BestTime = T;
				}
			}
			Prev = Pos;
		}
		const float Rate = FMath::IsNearlyZero(Seg.AnimPlayRate) ? 1.f : Seg.AnimPlayRate;
		const float MontageTime = Seg.StartPos + (BestTime - From) / Rate;

		const FName Track(TEXT("Zauber"));
		if (UAnimationBlueprintLibrary::IsValidAnimNotifyTrackName(Montage, Track))
		{
			UAnimationBlueprintLibrary::RemoveAnimationNotifyEventsByTrack(Montage, Track);
		}
		else
		{
			UAnimationBlueprintLibrary::AddAnimationNotifyTrack(Montage, Track, FLinearColor(1.f, 0.4f, 0.1f));
		}
		UEwigfelsAnimNotify_SpellRelease* Notify = Cast<UEwigfelsAnimNotify_SpellRelease>(
			UAnimationBlueprintLibrary::AddAnimationNotifyEvent(Montage, Track, MontageTime, UEwigfelsAnimNotify_SpellRelease::StaticClass()));
		if (Notify)
		{
			Notify->Hand = Hand;
		}
		Montage->MarkPackageDirty();
		UEditorAssetLibrary::SaveLoadedAsset(Montage, false);
		UE_LOG(LogTemp, Display, TEXT("[Ewigfels FX] %s: 'Zauber los' bei %.3f s (Fingertempo %.0f cm/s)"), *Path, MontageTime, BestSpeed);
	}

	FAutoConsoleCommand GBuildNeu(TEXT("Ewigfels.FX.Neu"),
		TEXT("Neuer Zauber-Look: Ewigfels.FX.Neu [id ...] -> /Game/VFX/Neu/NS_<id>(_Charge/_Release/_Impact)"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args) { Build(Args); }));

	FAutoConsoleCommand GMatNeu(TEXT("Ewigfels.FX.Materialien"),
		TEXT("Materialien des neuen Looks /Game/VFX/Neu/Materials/M_EwFx_* neu bauen"),
		FConsoleCommandDelegate::CreateLambda([]() { EwigfelsFxMaterials::BuildAll(); }));

	FAutoConsoleCommand GNotify(TEXT("Ewigfels.FX.Notify"),
		TEXT("Ewigfels.FX.Notify <Montage> [l|b]: 'Zauber los' auf den schnellsten Moment der Fingerspitze setzen"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args) { PlaceNotify(Args); }));
}
