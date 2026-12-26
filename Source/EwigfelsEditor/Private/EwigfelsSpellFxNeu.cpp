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
#include "NiagaraEmitter.h"
#include "NiagaraLightRendererProperties.h"
#include "NiagaraMeshRendererProperties.h"
#include "NiagaraSystem.h"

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
	FName ConeBurst(FEwigfelsVfxBuilder& V, const TCHAR* Name, int32 Count, float Range, float AngleDeg, float SizeMin, float SizeMax, float LifeMin, float LifeMax,
		const FString& Color, const TCHAR* Material, float Height, float Drag);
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
			FString::Printf(TEXT("{\"RadiusScale\":%.2f,\"bUseInverseSquaredFalloff\":false,\"DefaultExponent\":4.0,\"DiffuseScale\":0.4,\"SpecularScale\":0.4}"), RadiusScale));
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

	// ---------------------------------------------------------------- Bausteine aus Blender (zauber_sim.py, zauber_formen.py)

	enum class EFace : uint8 { Fix, Flug };

	/** Zeigt den Emitter als feste Form SM_Fx_<Mesh>. Fix: folgt dem System (Core/Flash im lokalen Raum), Flug: Spitze in Flugrichtung. */
	FName Form(B& V, FName E, const TCHAR* Mesh, float Scale, const TCHAR* Material, EFace Face = EFace::Fix, const FRotator& Turn = FRotator::ZeroRotator)
	{
		const FString Path = FCString::Strchr(Mesh, TEXT('/')) ? FString(Mesh) : FString::Printf(TEXT("/Game/VFX/Neu/Formen/SM_Fx_%s.SM_Fx_%s"), Mesh, Mesh);
		V.RemoveRenderer(E, 0);
		V.AddRenderer(E, UNiagaraMeshRendererProperties::StaticClass(), FString::Printf(
			TEXT("{\"Meshes\":[{\"mesh\":{\"refPath\":\"%s\"},\"scale\":{\"x\":%f,\"y\":%f,\"z\":%f},\"rotation\":{\"pitch\":%f,\"yaw\":%f,\"roll\":%f}}],")
			TEXT("\"FacingMode\":\"%s\",\"bOverrideMaterials\":true,\"OverrideMaterials\":[{\"explicitMat\":{\"refPath\":\"%s\"}}]}"),
			*Path, Scale, Scale, Scale, Turn.Pitch, Turn.Yaw, Turn.Roll, Face == EFace::Flug ? TEXT("Velocity") : TEXT("Default"),
			*EwigfelsFxMaterials::Path(*(FString(TEXT("M_EwFx_")) + Material))));
		if (Face == EFace::Fix)
		{
			V.EmitterData(E, TEXT("{\"bLocalSpace\":true}"));
		}
		return E;
	}

	/** Licht auf der Umgebung ohne sichtbaren Fleck. Life 0 = solange das System läuft. Kraft klein halten (1-4), sonst brennt der Boden aus. */
	void Lampe(B& V, const TCHAR* Name, float Radius, float Life, float Kraft)
	{
		const FString Color = S::Hdr(TEXT("User.GlowColor"), Kraft * 0.45f, 1.f);
		const FName E = Life > 0.f ? S::Flash(V, Name, 10.f, Life, Color) : S::Core(V, Name, 10.f, Color);
		V.RemoveRenderer(E, 0);
		Light(V, E, Radius / 10.f);
	}

	/** Brocken/Splitter: fliegen weg, fallen mit Schwerkraft. */
	FName Truemmer(B& V, const TCHAR* Name, int32 Count, const TCHAR* Mesh, float Scale, const TCHAR* Material, float SpeedMin, float SpeedMax, const FString& Color, float Life = 1.1f)
	{
		return Form(V, S::Puff(V, Name, Count, 8.f, 16.f, Life * 0.6f, Life, SpeedMin, SpeedMax, -980.f, Color), Mesh, Scale, Material, EFace::Flug);
	}

	/** Nur die Glühfarbe, weich; Helligkeit Mul. */
	FString Glueh(float Mul, float Alpha = 1.f) { return S::Hdr(TEXT("User.GlowColor"), Mul, Alpha); }
	FString Hell(float Mul, float Alpha = 1.f) { return S::Hdr(TEXT("User.Color"), Mul, Alpha); }
	FString Funke(float Mul, float Alpha = 1.f) { return S::Hdr(TEXT("User.SparkColor"), Mul, Alpha); }

	const FString Dunst = B::Col(FLinearColor(0.42f, 0.5f, 0.6f, 0.5f));  // Eisnebel, Wind
	const FString Staub = B::Col(FLinearColor(0.42f, 0.36f, 0.29f, 0.8f));
	const FString Qualm = B::Col(FLinearColor(0.06f, 0.053f, 0.049f, 0.8f));

	// ---------------------------------------------------------------- Baukasten: jede Weise = Art (Form) + Stoff (Element) + Kategorie (Farbe)

	enum class EKind : uint8 { Beam, Projectile, Cone, Area, Self, Ground, Shield };
	enum class EStoff : uint8 { Licht, Feuer, Eis, Blitz, Wind, Wasser, Erde, Schatten };

	/** 0 Schaden (Rot/Orange), 1 Kraft (Violett), 2 Kontrolle (Gelb), 3 Schutz (Blau), 4 dunkle Magie (Grün). */
	struct FLook
	{
		const TCHAR* Id;
		EKind Kind;
		int32 Cat;
		float Size; // Haupteffekt in cm (Kreis/Welle: Radius bzw. Reichweite), sonst 100
		EStoff Stoff = EStoff::Licht;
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

	/** Rauchart je Stoff: Farbe der Wolken. */
	const FString& Wolke(EStoff Stoff)
	{
		switch (Stoff)
		{
		case EStoff::Feuer: case EStoff::Blitz: case EStoff::Schatten: return Qualm;
		case EStoff::Erde: return Staub;
		default: return Dunst;
		}
	}

	/** Dauerhafter Schweif/Mantel eines Stoffs um den Ursprung; Mass = Grundgröße in cm. Dient Hand (klein) und Geschoss (groß). */
	void Mantel(B& V, EStoff Stoff, float Mass, bool bFlug)
	{
		switch (Stoff)
		{
		case EStoff::Feuer:
			Fx(V, S::Stream(V, TEXT("Flammen"), bFlug ? 110.f : 55.f, Mass * 1.1f, Mass * 1.9f, 0.18f, bFlug ? 0.42f : 0.36f, 5.f, Mass, Mass * 7.f, Glueh(3.2f), Mass * 0.18f), TEXT("Flamme"));
			if (bFlug)
			{
				Fx(V, S::Stream(V, TEXT("Qualm"), 34.f, Mass * 1.1f, Mass * 2.1f, 0.6f, 1.3f, 5.f, 30.f, 60.f, B::Col(FLinearColor(0.06f, 0.053f, 0.049f, 0.45f)), Mass * 0.2f), TEXT("Rauch"));
			}
			break;
		case EStoff::Eis:
			Fx(V, S::Stream(V, TEXT("Nebel"), bFlug ? 60.f : 22.f, Mass * 0.9f, Mass * 1.8f, 0.35f, 0.85f, 4.f, 26.f, -25.f, B::Col(FLinearColor(0.42f, 0.5f, 0.6f, 0.3f)), Mass * 0.2f), TEXT("Rauch"));
			Form(V, S::Stream(V, TEXT("Splitter"), bFlug ? 46.f : 22.f, 1.f, 1.f, 0.35f, 0.75f, 20.f, 130.f, -420.f, Glueh(1.2f), Mass * 0.3f), TEXT("Splitter0"), bFlug ? 0.55f : 0.3f, TEXT("Kristall"), EFace::Flug);
			break;
		case EStoff::Erde:
			Fx(V, S::Stream(V, TEXT("Staub"), 40.f, Mass * 1.0f, Mass * 2.0f, 0.5f, 1.1f, 10.f, 40.f, -40.f, Staub, Mass * 0.25f), TEXT("Rauch"));
			Form(V, S::Stream(V, TEXT("Kiesel"), 24.f, 1.f, 1.f, 0.4f, 0.9f, 40.f, 160.f, -900.f, Glueh(2.f), Mass * 0.4f), TEXT("Brocken0"), 0.4f, TEXT("Fels"), EFace::Flug);
			break;
		case EStoff::Blitz:
		{
			const FName Zuck = Fx(V, S::Stream(V, TEXT("Zucken"), 90.f, 1.f, 2.f, 0.05f, 0.13f, 60.f, 300.f, 0.f, Hell(14.f), Mass * 0.3f), TEXT("Streak"));
			Stretch(V, Zuck, 1.4f, Mass * 0.9f);
			break;
		}
		case EStoff::Schatten:
			Fx(V, S::Stream(V, TEXT("Schwaden"), 60.f, Mass * 1.1f, Mass * 2.0f, 0.4f, 0.95f, 5.f, 30.f, 40.f, B::Col(FLinearColor(0.03f, 0.05f, 0.035f, 0.85f)), Mass * 0.25f), TEXT("Rauch"));
			break;
		default:
			Fx(V, S::Stream(V, TEXT("Schleier"), 34.f, Mass * 0.9f, Mass * 1.7f, 0.3f, 0.7f, 5.f, 25.f, 10.f, Glueh(0.7f, 0.22f), Mass * 0.25f), TEXT("Rauch"));
			break;
		}
		// tanzende Funken in Zauberfarbe: bei allen Stoffen
		const FName Funken = Fx(V, S::Stream(V, TEXT("Funken"), bFlug ? 60.f : 34.f, 1.f, 2.f, 0.3f, 0.75f, 20.f, 90.f, Stoff == EStoff::Feuer ? 80.f : -60.f, Funke(11.f), Mass * 0.35f), TEXT("Streak"));
		Stretch(V, Funken, 1.1f, 6.f);
		Curl(V, Funken, 420.f, 0.03f);
	}

	/** Laden: der Stoff sammelt sich in der Hand, Bänder kreisen, echtes Licht. */
	bool KitCharge(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Charge"))) { return false; }
		Mantel(V, L.Stoff, 15.f, false);
		const FName Sog = S::Stream(V, TEXT("Sog"), 130.f, 1.5f, 3.f, 0.14f, 0.24f, -190.f, -110.f, 0.f, Funke(12.f), 30.f);
		V.EmitterData(Sog, TEXT("{\"bLocalSpace\":true}"));
		Fx(V, Sog, TEXT("Streak"));
		Stretch(V, Sog, 1.f, 10.f);
		Fx(V, S::Core(V, TEXT("Kern"), 13.f, Hell(9.f)), TEXT("Glow"));
		Fx(V, S::Core(V, TEXT("Schein"), 52.f, Glueh(1.4f, 0.5f)), TEXT("Glow"));
		Form(V, S::Core(V, TEXT("Kreisel"), 1.f, Glueh(7.f)), TEXT("Kreisel"), 0.42f, TEXT("Band"));
		Lampe(V, TEXT("Licht"), 260.f, 0.f, 1.2f);
		return V.Finish();
	}

	/** Auslösen: kurzer Stoß an der Hand. */
	bool KitRelease(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Release"))) { return false; }
		Fx(V, S::Flash(V, TEXT("Blitz"), 46.f, 0.07f, Hell(9.f)), TEXT("Glow"));
		Lampe(V, TEXT("Licht"), 420.f, 0.12f, 2.2f);
		if (L.Stoff == EStoff::Feuer)
		{
			Fx(V, S::Puff(V, TEXT("Stoss"), 4, 50.f, 85.f, 0.25f, 0.45f, 40.f, 160.f, 60.f, Glueh(3.f)), TEXT("Explosion"));
		}
		else
		{
			Fx(V, S::Puff(V, TEXT("Stoss"), 6, 35.f, 70.f, 0.3f, 0.6f, 40.f, 150.f, 10.f, Wolke(L.Stoff)), TEXT("Rauch"));
		}
		if (L.Stoff != EStoff::Feuer && L.Stoff != EStoff::Eis && L.Stoff != EStoff::Erde)
		{
			Form(V, S::Flash(V, TEXT("Wirbel"), 1.f, 0.22f, Glueh(5.f)), TEXT("Wirbel"), 0.45f, TEXT("Band"));
		}
		const FName Spray = Fx(V, S::Sparks(V, TEXT("Spruehen"), 30, 300.f, 900.f, 1.f, Funke(12.f)), TEXT("Streak"));
		Stretch(V, Spray, 1.f, 11.f);
		Fx(V, S::Flash(V, TEXT("Flimmern"), 60.f, 0.25f, White), TEXT("Distort"));
		return V.Finish();
	}

	/** Einschlag nach Stoff; Mass 1 = einzelnes Ziel. +X des Systems = Flächennormale. */
	void Einschlag(B& V, EStoff Stoff, float Mass)
	{
		Fx(V, S::Flash(V, TEXT("Blitz"), 150.f * Mass, 0.07f, Hell(4.f)), TEXT("Glow"));
		Lampe(V, TEXT("LichtHart"), 700.f * Mass, 0.10f, 3.6f);
		Lampe(V, TEXT("LichtNach"), 560.f * Mass, 0.5f, 0.8f);
		const FName Funken = Fx(V, S::Sparks(V, TEXT("Funken"), 80, 350.f * Mass, 1400.f * Mass, 1.f, Funke(13.f)), TEXT("Streak"));
		Stretch(V, Funken, 1.4f, 17.f);
		const FName Glut = Fx(V, S::Embers(V, TEXT("Glut"), 40, 35.f * Mass, Funke(7.f)), TEXT("Glow"));
		Curl(V, Glut, 380.f, 0.02f);
		Fx(V, S::Flash(V, TEXT("Flimmern"), 190.f * Mass, 0.35f, White), TEXT("Distort"));
		switch (Stoff)
		{
		case EStoff::Feuer:
			Fx(V, S::Puff(V, TEXT("Rauch"), 7, 130.f * Mass, 240.f * Mass, 1.4f, 2.4f, 30.f, 110.f, 60.f, Qualm), TEXT("Rauch"));
			Fx(V, S::Flash(V, TEXT("Feuerball"), 430.f * Mass, 1.25f, Glueh(2.6f)), TEXT("Explosion"));
			Fx(V, S::Puff(V, TEXT("Feuerzungen"), 5, 120.f * Mass, 210.f * Mass, 0.6f, 1.1f, 90.f * Mass, 320.f * Mass, 90.f, Glueh(3.f)), TEXT("Explosion"));
			Truemmer(V, TEXT("Brocken"), 14, TEXT("Brocken1"), 0.6f * Mass, TEXT("Fels"), 200.f, 620.f, Glueh(16.f), 1.3f);
			break;
		case EStoff::Eis:
			Fx(V, S::Puff(V, TEXT("Nebel"), 10, 90.f * Mass, 190.f * Mass, 0.8f, 1.6f, 40.f, 190.f, -30.f, Dunst), TEXT("Rauch"));
			Form(V, S::Flash(V, TEXT("Krone"), 1.f, 1.5f, Glueh(1.1f)), TEXT("Eiskrone"), 0.85f * Mass, TEXT("Kristall"));
			Truemmer(V, TEXT("Splitter"), 34, TEXT("Splitter1"), 1.1f, TEXT("Kristall"), 220.f, 760.f, Glueh(1.3f), 1.2f);
			Truemmer(V, TEXT("Scherben"), 26, TEXT("Splitter0"), 0.6f, TEXT("Kristall"), 300.f, 1000.f, Glueh(1.6f), 0.9f);
			break;
		case EStoff::Erde:
			Fx(V, S::Puff(V, TEXT("Staub"), 10, 120.f * Mass, 240.f * Mass, 0.9f, 1.9f, 60.f, 260.f, 10.f, Staub), TEXT("Rauch"));
			Truemmer(V, TEXT("Brocken"), 22, TEXT("Brocken1"), 1.2f * Mass, TEXT("Fels"), 220.f, 700.f, Glueh(5.f), 1.4f);
			Truemmer(V, TEXT("Kiesel"), 30, TEXT("Brocken0"), 0.45f * Mass, TEXT("Fels"), 260.f, 900.f, Glueh(4.f), 1.2f);
			break;
		default:
			Fx(V, S::Puff(V, TEXT("Rauch"), 7, 90.f * Mass, 190.f * Mass, 0.7f, 1.5f, 40.f, 170.f, 30.f, Wolke(Stoff)), TEXT("Rauch"));
			Fx(V, S::Puff(V, TEXT("Leuchtnebel"), 6, 80.f * Mass, 170.f * Mass, 0.3f, 0.7f, 60.f, 240.f, 10.f, Glueh(1.6f, 0.4f)), TEXT("Rauch"));
			Form(V, S::Flash(V, TEXT("Wirbel"), 1.f, 0.45f, Glueh(8.f)), TEXT("Kreisel"), 1.5f * Mass, TEXT("Band"));
			break;
		}
		Form(V, S::Flash(V, TEXT("Druck"), 1.f, 0.4f, Glueh(5.f)), TEXT("Druckring"), 1.5f * Mass, TEXT("Druck"), EFace::Fix, FRotator(-90.f, 0.f, 0.f));
	}

	bool KitImpact(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Impact"))) { return false; }
		if (L.Kind == EKind::Shield)
		{
			// Abgewehrt: Lichtring läuft über die Platten, Funken spritzen nach vorn
			Form(V, S::Flash(V, TEXT("Welle"), 1.f, 0.55f, Glueh(3.5f)), TEXT("Schild"), 1.0f, TEXT("Schildwelle"));
			Lampe(V, TEXT("Licht"), 500.f, 0.15f, 3.f);
			const FName Funken = Fx(V, S::Sparks(V, TEXT("Funken"), 60, 250.f, 900.f, 1.f, Funke(13.f)), TEXT("Streak"));
			Stretch(V, Funken, 1.2f, 13.f);
			Fx(V, S::Flash(V, TEXT("Flimmern"), 150.f, 0.3f, White), TEXT("Distort"));
			return V.Finish();
		}
		Einschlag(V, L.Stoff, 1.f);
		return V.Finish();
	}

	bool KitTracer(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Tracer"))) { return false; }
		Fx(V, S::Core(V, TEXT("Kopf"), 24.f, Hell(10.f)), TEXT("Glow"));
		Lampe(V, TEXT("Licht"), 320.f, 0.f, 1.6f);
		Fx(V, S::Trail(V, TEXT("Spur"), 900.f, 13.f, 0.2f, Glueh(7.f, 0.8f)), TEXT("Beam"));
		Fx(V, S::Trail(V, TEXT("Spurkern"), 900.f, 3.f, 0.12f, Hell(16.f)), TEXT("Beam"));
		Fx(V, S::Stream(V, TEXT("Dunst"), 260.f, 14.f, 30.f, 0.3f, 0.7f, 5.f, 25.f, 15.f, Glueh(0.8f, 0.2f), 3.f), TEXT("Rauch"));
		return V.Finish();
	}

	/** Haupteffekt je Art (NS_<id>). */
	bool KitMain(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT(""))) { return false; }
		const float R = FMath::Max(L.Size, 50.f);
		const TCHAR* Flach = TEXT("/Engine/BasicShapes/Plane.Plane");
		switch (L.Kind)
		{
		case EKind::Beam:
			V.UserVec3(TEXT("User.BeamEnd"), FVector3f(800.f, 0.f, 0.f));
			Fx(V, S::Beam(V, TEXT("Saum"), 14, 22.f, 0.2f, Glueh(6.f, 0.6f), 6.f, 0.04f), TEXT("Beam"));
			Fx(V, S::Beam(V, TEXT("Kern"), 20, 4.5f, 0.2f, Hell(22.f), 4.f, 0.04f), TEXT("Beam"));
			Fx(V, S::Beam(V, TEXT("Aeste"), 12, 1.8f, 0.12f, Funke(16.f), 14.f, 0.03f), TEXT("Beam"));
			break;
		case EKind::Projectile:
			if (L.Stoff == EStoff::Eis)
			{
				Form(V, S::Core(V, TEXT("Lanze"), 1.f, Glueh(1.6f)), TEXT("Eislanze"), 1.15f, TEXT("Lanze"));
			}
			else if (L.Stoff == EStoff::Erde)
			{
				Form(V, S::Core(V, TEXT("Fels"), 1.f, Glueh(7.f)), TEXT("Brocken1"), 5.f, TEXT("Fels"));
			}
			else
			{
				Fx(V, S::Core(V, TEXT("Kern"), 34.f, Hell(8.f)), TEXT("Glow"));
			}
			Mantel(V, L.Stoff, L.Stoff == EStoff::Feuer ? 40.f : 30.f, true);
			Fx(V, S::Core(V, TEXT("Schein"), 130.f, Glueh(1.2f, 0.5f)), TEXT("Glow"));
			if (L.Stoff != EStoff::Feuer && L.Stoff != EStoff::Eis && L.Stoff != EStoff::Erde)
			{
				Form(V, S::Core(V, TEXT("Wirbel"), 1.f, Glueh(3.5f)), TEXT("Wirbel"), 0.5f, TEXT("Band"), EFace::Fix, FRotator(0.f, 180.f, 0.f));
			}
			Lampe(V, TEXT("Licht"), 520.f, 0.f, 1.8f);
			break;
		case EKind::Cone:
			Fx(V, S::Flash(V, TEXT("Blitz"), 90.f, 0.09f, Hell(8.f)), TEXT("Glow"));
			Lampe(V, TEXT("Licht"), 700.f, 0.25f, 2.4f);
			Fx(V, S::ConeBurst(V, TEXT("Welle"), 16, R * 0.85f, 38.f, 130.f, 260.f, 0.5f, 0.95f, L.Stoff == EStoff::Feuer ? Glueh(6.f) : Wolke(L.Stoff), nullptr, 20.f, 1.6f), L.Stoff == EStoff::Feuer ? TEXT("Explosion") : TEXT("Rauch"));
			Fx(V, S::ConeBurst(V, TEXT("Leuchten"), 10, R * 0.9f, 30.f, 110.f, 210.f, 0.3f, 0.6f, Glueh(1.3f, 0.35f), nullptr, 20.f, 1.6f), TEXT("Rauch"));
			{
				const FName Front = Fx(V, S::ConeBurst(V, TEXT("Front"), 90, R, 42.f, 1.f, 2.f, 0.3f, 0.6f, Funke(11.f), nullptr, 20.f, 1.f), TEXT("Streak"));
				Stretch(V, Front, 1.4f, 26.f);
			}
			if (L.Stoff == EStoff::Eis || L.Stoff == EStoff::Erde)
			{
				Form(V, S::ConeBurst(V, TEXT("Splitter"), 40, R, 36.f, 1.f, 1.f, 0.4f, 0.8f, Glueh(1.4f), nullptr, 20.f, 0.8f),
					L.Stoff == EStoff::Eis ? TEXT("Splitter1") : TEXT("Brocken0"), 1.4f, L.Stoff == EStoff::Eis ? TEXT("Kristall") : TEXT("Fels"), EFace::Flug);
			}
			Form(V, S::Flash(V, TEXT("Wirbel"), 1.f, 0.5f, Glueh(8.f)), TEXT("Wirbel"), 2.6f, TEXT("Band"));
			Form(V, S::Flash(V, TEXT("Druck"), 1.f, 0.35f, Glueh(5.f)), TEXT("Druckring"), 2.2f, TEXT("Druck"), EFace::Fix, FRotator(-90.f, 0.f, 0.f));
			Fx(V, S::Flash(V, TEXT("Flimmern"), 220.f, 0.35f, White), TEXT("Distort"));
			break;
		case EKind::Area:
			// Druckwelle über den Boden: Ring, simulierte Staubwalze, Trümmer
			Fx(V, S::Flash(V, TEXT("Blitz"), 200.f, 0.1f, Hell(7.f)), TEXT("Glow"));
			Lampe(V, TEXT("Licht"), R * 1.8f, 0.22f, 2.6f);
			Form(V, S::Flash(V, TEXT("Druck"), 1.f, 0.6f, Glueh(6.f)), TEXT("Druckring"), R / 100.f, TEXT("Druck"));
			Form(V, S::Flash(V, TEXT("Druck2"), 1.f, 0.9f, Glueh(3.f)), TEXT("Druckring"), R / 130.f, TEXT("Druck"));
			Fx(V, S::Flash(V, TEXT("Walze"), R * 2.1f, 1.2f, Wolke(L.Stoff)), TEXT("Welle"));
			Fx(V, S::Puff(V, TEXT("Wolken"), 14, 130.f, 260.f, 0.8f, 1.6f, R * 0.35f, R * 0.8f, 20.f, Wolke(L.Stoff)), TEXT("Rauch"));
			Form(V, S::Flash(V, TEXT("Wirbel"), 1.f, 0.6f, Glueh(7.f)), TEXT("Wirbel"), 2.4f, TEXT("Band"), EFace::Fix, FRotator(90.f, 0.f, 0.f));
			Truemmer(V, TEXT("Truemmer"), 26, L.Stoff == EStoff::Eis ? TEXT("Splitter1") : TEXT("Brocken0"), 1.f, L.Stoff == EStoff::Eis ? TEXT("Kristall") : TEXT("Fels"), 220.f, 640.f, Glueh(3.f), 1.2f);
			{
				const FName Glut = Fx(V, S::Embers(V, TEXT("Glut"), 70, R * 0.5f, Funke(7.f)), TEXT("Glow"));
				Curl(V, Glut, 380.f, 0.02f);
			}
			break;
		case EKind::Self:
		{
			// Bänder steigen um den Körper auf, Lichtstaub, weicher Schein
			Form(V, S::Core(V, TEXT("Huelle"), 1.f, Glueh(4.5f)), TEXT("Wirbel"), 1.35f, TEXT("Band"), EFace::Fix, FRotator(90.f, 0.f, 0.f));
			const FName Aura = S::Stream(V, TEXT("Aura"), 60.f, 1.5f, 3.f, 0.5f, 1.1f, 20.f, 80.f, 110.f, Funke(8.f), 45.f);
			Fx(V, Aura, TEXT("Streak"));
			Stretch(V, Aura, 1.f, 7.f);
			Curl(V, Aura, 300.f, 0.02f);
			Fx(V, S::Stream(V, TEXT("Schleier"), 14.f, 60.f, 120.f, 0.6f, 1.2f, 10.f, 40.f, 30.f, Glueh(0.6f, 0.14f), 30.f), TEXT("Rauch"));
			Lampe(V, TEXT("Licht"), 380.f, 0.f, 0.8f);
			break;
		}
		case EKind::Ground:
		{
			// Runenkreis liegt flach auf dem Boden, Bänder kreisen am Rand, Licht steigt auf (endet nach vfx.duration)
			Form(V, S::Core(V, TEXT("Kreis"), 1.f, Glueh(4.f, 0.8f)), Flach, R / 50.f, TEXT("Hex"));
			Form(V, S::Core(V, TEXT("Rand"), 1.f, Glueh(4.f)), TEXT("Kreisel"), R / 48.f, TEXT("Band"), EFace::Fix, FRotator(90.f, 0.f, 0.f));
			const FName Funken = Fx(V, S::Stream(V, TEXT("Funken"), 60.f, 1.f, 2.f, 0.5f, 1.1f, 20.f, 60.f, 160.f, Funke(8.f), R * 0.7f), TEXT("Streak"));
			Disc(V, Funken, R * 0.9f, 4.f);
			Stretch(V, Funken, 1.f, 9.f);
			const FName Nebel = Fx(V, S::Stream(V, TEXT("Nebel"), 18.f, 90.f, 190.f, 0.8f, 1.5f, 5.f, 25.f, 8.f, L.Stoff == EStoff::Licht ? Glueh(0.6f, 0.16f) : Wolke(L.Stoff), R * 0.6f), TEXT("Rauch"));
			Disc(V, Nebel, R * 0.8f, 12.f);
			Lampe(V, TEXT("Licht"), R * 1.6f, 0.f, 0.9f);
			break;
		}
		case EKind::Shield:
		{
			// Gewölbte Lichtplatten vor der Figur (+X = nach vorn). Lebt 600 s, das Spiel beendet ihn sofort und spielt dann _Release.
			Form(V, S::Flash(V, TEXT("Platten"), 1.f, 600.f, Glueh(3.2f)), TEXT("Schild"), 1.f, TEXT("Schild"));
			const FName Staubkorn = S::Stream(V, TEXT("Lichtstaub"), 34.f, 1.f, 2.f, 0.5f, 1.f, 10.f, 40.f, 20.f, Funke(7.f), 55.f);
			V.EmitterData(Staubkorn, TEXT("{\"bLocalSpace\":true}"));
			Fx(V, Staubkorn, TEXT("Streak"));
			Stretch(V, Staubkorn, 0.9f, 4.f);
			Lampe(V, TEXT("Licht"), 420.f, 0.f, 0.9f);
			break;
		}
		}
		return V.Finish();
	}

	/** Schild fällt: Platten fliegen auseinander. */
	bool KitShieldBreak(const FLook& L)
	{
		B V;
		if (!Begin(V, L, TEXT("_Release"))) { return false; }
		Form(V, S::Flash(V, TEXT("Bruch"), 1.f, 0.55f, Glueh(4.f)), TEXT("Schild"), 1.f, TEXT("Schildbruch"));
		Lampe(V, TEXT("Licht"), 380.f, 0.2f, 1.2f);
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
		if (L.Kind == EKind::Shield)
		{
			bOk &= KitShieldBreak(L);
		}
		return bOk;
	}

	// Eine Zeile je Weise (Reihenfolge egal). Format: { TEXT("id"), EKind::Art, Kategorie, Größe, EStoff::Element },
	const FLook Looks[] = {
		{ TEXT("funkenstoss"), EKind::Beam, 0, 100.f, EStoff::Blitz },
		{ TEXT("glockenschild"), EKind::Shield, 3, 100.f },
		{ TEXT("reinklang_konter"), EKind::Projectile, 3, 100.f },
		{ TEXT("hammerton"), EKind::Cone, 1, 650.f, EStoff::Wind },
		{ TEXT("glutweise"), EKind::Projectile, 0, 100.f, EStoff::Feuer },
		{ TEXT("frostweise"), EKind::Projectile, 2, 100.f, EStoff::Eis },
		{ TEXT("paukenschlag"), EKind::Area, 1, 520.f, EStoff::Erde },
		{ TEXT("haltelied"), EKind::Projectile, 2, 100.f, EStoff::Licht },
		{ TEXT("ziehklang"), EKind::Beam, 1, 100.f },
		{ TEXT("sturmweise"), EKind::Beam, 0, 100.f, EStoff::Blitz },
		{ TEXT("splitterchor"), EKind::Cone, 0, 900.f, EStoff::Eis },
		{ TEXT("bassbrecher"), EKind::Area, 1, 480.f, EStoff::Erde },
		{ TEXT("wirbelschlag"), EKind::Area, 1, 420.f, EStoff::Wind },
		{ TEXT("wiegenlied"), EKind::Cone, 2, 1100.f, EStoff::Licht },
		{ TEXT("atemwende"), EKind::Self, 3, 100.f },
		{ TEXT("windstoss"), EKind::Cone, 1, 1200.f, EStoff::Wind },
		{ TEXT("flutweise"), EKind::Cone, 1, 1000.f, EStoff::Wasser },
		{ TEXT("hagelchor"), EKind::Projectile, 0, 100.f, EStoff::Eis },
		{ TEXT("donnerkeil"), EKind::Projectile, 0, 100.f, EStoff::Blitz },
		{ TEXT("wirbelflut"), EKind::Area, 1, 800.f, EStoff::Wasser },
		{ TEXT("felsfaust"), EKind::Projectile, 0, 100.f, EStoff::Erde },
		{ TEXT("glutpeitsche"), EKind::Beam, 0, 100.f, EStoff::Feuer },
		{ TEXT("prellschlag"), EKind::Projectile, 1, 100.f },
		{ TEXT("pfeilnote"), EKind::Projectile, 0, 100.f, EStoff::Feuer },
		{ TEXT("trommelfeuer"), EKind::Projectile, 0, 100.f, EStoff::Feuer },
		{ TEXT("stosskadenz"), EKind::Cone, 1, 260.f, EStoff::Wind },
		{ TEXT("spiegelklang"), EKind::Self, 3, 100.f },
		{ TEXT("gegenklang"), EKind::Projectile, 2, 100.f },
		{ TEXT("stillpunkt"), EKind::Area, 2, 400.f },
		{ TEXT("reifpfad"), EKind::Self, 2, 100.f, EStoff::Eis },
		{ TEXT("funkenregen"), EKind::Ground, 0, 350.f, EStoff::Feuer },
		{ TEXT("erdweise"), EKind::Ground, 1, 180.f, EStoff::Erde },
		{ TEXT("zerrzeichen"), EKind::Beam, 2, 100.f },
		{ TEXT("wachsschein"), EKind::Projectile, 2, 100.f },
		{ TEXT("verstummen"), EKind::Area, 4, 750.f, EStoff::Schatten },
		{ TEXT("farbraub"), EKind::Ground, 4, 600.f, EStoff::Schatten },
		{ TEXT("entzeichen"), EKind::Beam, 4, 100.f, EStoff::Schatten },
		{ TEXT("grundrune"), EKind::Area, 4, 1200.f, EStoff::Schatten },
		{ TEXT("gleitschleier"), EKind::Self, 3, 100.f },
		{ TEXT("laternenlicht"), EKind::Self, 2, 100.f },
		{ TEXT("spurschein"), EKind::Self, 2, 100.f },
		{ TEXT("schattensiegel"), EKind::Self, 4, 100.f, EStoff::Schatten },
		{ TEXT("kletterhauch"), EKind::Self, 1, 100.f },
		{ TEXT("nachbildschritt"), EKind::Self, 4, 100.f, EStoff::Schatten },
		{ TEXT("lichtwand"), EKind::Ground, 3, 260.f },
		{ TEXT("bannkreis"), EKind::Ground, 3, 420.f },
		{ TEXT("fesselkanon"), EKind::Projectile, 2, 100.f },
		{ TEXT("nebelsiegel"), EKind::Ground, 3, 800.f, EStoff::Wind },
		{ TEXT("echokoeder"), EKind::Ground, 2, 120.f },
		{ TEXT("spiegelbild"), EKind::Ground, 2, 120.f },
		{ TEXT("belebung"), EKind::Ground, 1, 220.f },
		{ TEXT("stummer_kreis"), EKind::Ground, 4, 350.f, EStoff::Schatten },
		{ TEXT("leichtschein"), EKind::Beam, 1, 100.f },
		{ TEXT("wiederschein"), EKind::Beam, 3, 100.f },
		{ TEXT("klinkenzauber"), EKind::Beam, 2, 100.f },
		{ TEXT("lockruf"), EKind::Ground, 2, 300.f },
		{ TEXT("schrumpfschein"), EKind::Beam, 1, 100.f },
		{ TEXT("formwandel"), EKind::Beam, 2, 100.f },
		{ TEXT("seelenecho"), EKind::Beam, 4, 100.f, EStoff::Schatten },
		{ TEXT("rueckschein"), EKind::Beam, 4, 100.f, EStoff::Schatten },
	};

	// ---------------------------------------------------------------- Wetter: Regen (Benchmark-Szene, kein Zauber)

	// ---------------------------------------------------------------- Zustände (NS_Status_<look>, Ursprung = Füße, Figur 180 cm)

	/** Zustand am Körper; User-Farben setzt das Spiel (UEwigfelsStatusLookComponent). */
	template <int32 Look>
	bool Status()
	{
		static const TCHAR* Namen[] = { TEXT("NS_Status_flames"), TEXT("NS_Status_ice"), TEXT("NS_Status_notes"), TEXT("NS_Status_rings") };
		B V;
		if (!V.Begin(Namen[Look], NeuFolder)) { return false; }
		const int32 Kategorie[] = { 0, 2, 2, 1 };
		FLinearColor C, G, Sp;
		CatColors(Kategorie[Look], C, G, Sp);
		S::StandardUser(V, C, G, Sp);
		// Ellipsoid um den Körper statt Kugel
		auto Koerper = [&V](FName E, float Radius, float Hoch, float Mitte)
		{
			V.Set(E, ScriptPS, TEXT("ShapeLocation"), TEXT("Sphere Radius"), B::F(Radius));
			V.Set(E, ScriptPS, TEXT("ShapeLocation"), TEXT("Non Uniform Scale"), B::V3(FVector3f(1.f, 1.f, Hoch)));
			V.SetEnum(E, ScriptPS, TEXT("ShapeLocation"), TEXT("Offset Mode"), TEXT("Default"));
			V.Set(E, ScriptPS, TEXT("ShapeLocation"), TEXT("Offset"), B::V3(FVector3f(0.f, 0.f, Mitte)));
		};
		switch (Look)
		{
		case 0:
			Koerper(Fx(V, S::Stream(V, TEXT("Rauch"), 14.f, 50.f, 110.f, 0.8f, 1.6f, 5.f, 25.f, 110.f, B::Col(FLinearColor(0.06f, 0.053f, 0.049f, 0.5f)), 22.f), TEXT("Rauch")), 22.f, 2.5f, 120.f);
			Koerper(Fx(V, S::Stream(V, TEXT("Flammen"), 70.f, 38.f, 78.f, 0.35f, 0.7f, 5.f, 30.f, 190.f, Glueh(3.f), 24.f), TEXT("Flamme")), 24.f, 3.f, 85.f);
			{
				const FName Glut = Fx(V, S::Stream(V, TEXT("Glut"), 34.f, 1.f, 2.f, 0.6f, 1.3f, 20.f, 70.f, 170.f, Funke(9.f), 26.f), TEXT("Streak"));
				Koerper(Glut, 26.f, 3.f, 90.f);
				Stretch(V, Glut, 1.f, 5.f);
				Curl(V, Glut, 420.f, 0.03f);
			}
			break;
		case 1:
			Koerper(Fx(V, S::Stream(V, TEXT("Kaelte"), 16.f, 45.f, 95.f, 0.8f, 1.6f, 5.f, 20.f, -30.f, B::Col(FLinearColor(0.42f, 0.5f, 0.6f, 0.35f)), 34.f), TEXT("Rauch")), 34.f, 2.f, 70.f);
			Koerper(Form(V, S::Stream(V, TEXT("Splitter"), 9.f, 1.f, 1.f, 0.6f, 1.1f, 5.f, 40.f, -300.f, Glueh(0.8f), 36.f), TEXT("Splitter0"), 0.45f, TEXT("Kristall"), EFace::Flug), 36.f, 2.2f, 100.f);
			break;
		case 2:
		{
			const FName Tanz = Fx(V, S::Stream(V, TEXT("Tanz"), 16.f, 1.5f, 3.f, 0.7f, 1.3f, 15.f, 40.f, 14.f, Funke(6.f), 18.f), TEXT("Streak"));
			Koerper(Tanz, 18.f, 0.3f, 196.f);
			Stretch(V, Tanz, 1.f, 5.f);
			Curl(V, Tanz, 300.f, 0.04f);
			break;
		}
		default:
		{
			const FName Auf = Fx(V, S::Stream(V, TEXT("Auftrieb"), 40.f, 1.f, 2.f, 0.4f, 0.8f, 5.f, 25.f, 210.f, Funke(8.f), 34.f), TEXT("Streak"));
			Koerper(Auf, 34.f, 0.1f, -10.f);
			Stretch(V, Auf, 1.f, 9.f);
			Form(V, S::Core(V, TEXT("Kreisel"), 1.f, Glueh(4.f)), TEXT("Kreisel"), 1.3f, TEXT("Band"), EFace::Fix, FRotator(90.f, 0.f, 0.f));
			break;
		}
		}
		return V.Finish();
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

	int32 Build(TArray<FString> Ids)
	{
		struct FEntry { const TCHAR* Id; bool (*Fn)(); };
		const FEntry All[] = { { TEXT("regen"), &Regen },
			{ TEXT("status"), &Status<0> }, { TEXT("status"), &Status<1> }, { TEXT("status"), &Status<2> }, { TEXT("status"), &Status<3> } };
		if (!EwigfelsFxMaterials::AllExist() || Ids.Contains(TEXT("materialien")))
		{
			EwigfelsFxMaterials::BuildAll();
			Ids.Remove(TEXT("materialien"));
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

	/** Lichtstärke aller fertigen Effekte nachstellen, ohne sie neu zu bauen (gleiche Werte wie in Light()). */
	void TuneLights(const TArray<FString>& Args)
	{
		const float Bright = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 0.4f;
		const float Exponent = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 4.f;
		int32 Count = 0;
		for (const FString& Path : UEditorAssetLibrary::ListAssets(TEXT("/Game/VFX/Neu"), false))
		{
			UNiagaraSystem* System = Cast<UNiagaraSystem>(UEditorAssetLibrary::LoadAsset(Path));
			bool bFound = false;
			for (const FNiagaraEmitterHandle& Handle : System ? System->GetEmitterHandles() : TArray<FNiagaraEmitterHandle>())
			{
				for (UNiagaraRendererProperties* Renderer : Handle.GetEmitterData() ? Handle.GetEmitterData()->GetRenderers() : TArray<UNiagaraRendererProperties*>())
				{
					if (UNiagaraLightRendererProperties* Lamp = Cast<UNiagaraLightRendererProperties>(Renderer))
					{
						Lamp->DefaultExponent = Exponent;
						Lamp->DiffuseScale = Lamp->SpecularScale = Bright;
						bFound = true;
					}
				}
			}
			if (bFound)
			{
				System->MarkPackageDirty();
				UEditorAssetLibrary::SaveLoadedAsset(System, false);
				++Count;
			}
		}
		UE_LOG(LogTemp, Display, TEXT("[Ewigfels FX] Licht %.2f/%.1f in %d Effekten gesetzt"), Bright, Exponent, Count);
	}

	FAutoConsoleCommand GLicht(TEXT("Ewigfels.FX.Licht"),
		TEXT("Ewigfels.FX.Licht [Helligkeit] [Exponent]: Lichter aller Effekte in /Game/VFX/Neu nachstellen"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args) { TuneLights(Args); }));

	FAutoConsoleCommand GNotify(TEXT("Ewigfels.FX.Notify"),
		TEXT("Ewigfels.FX.Notify <Montage> [l|b]: 'Zauber los' auf den schnellsten Moment der Fingerspitze setzen"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args) { PlaceNotify(Args); }));
}
