// Copyright Ewigfels. Alle Rechte vorbehalten.

// Neuer Zauber-Look (docs/ZAUBER_LOOK.md): Materialien ohne fremde Texturen. Jede Form wird im Shader berechnet
// (Custom-HLSL), Farbe und Helligkeit kommen aus der Partikelfarbe (HDR aus Niagara), Ausblenden über das Partikelalter.
// - additiv: Glow (heller Kern + Glühen, flackert), Streak (gestreckter Funke), Beam (Strahl mit weißem Kern), Hex (holografische Rune)
// - durchscheinend: Smoke (Rauch aus Rauschen, löst sich mit dem Alter auf), Distort (Hitzeflimmern per Lichtbrechung)
// - simuliert (Bildfolgen aus Blender): Explosion, Flamme, Rauch, Welle
// - feste Formen aus Blender: Kristall, Lanze, Fels, Band, Druck, Schild, Schildwelle, Schildbruch
// - Decal: Scorch (Brandfleck mit nachglühendem Rand, Parameter "Color")

#include "EwigfelsFxMaterials.h"

#include "AssetToolsModule.h"
#include "EditorAssetLibrary.h"
#include "Factories/MaterialFactoryNew.h"
#include "MaterialEditingLibrary.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionAdd.h"
#include "Materials/MaterialExpressionComponentMask.h"
#include "Materials/MaterialExpressionConstant.h"
#include "Materials/MaterialExpressionConstant3Vector.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionDecalLifetimeOpacity.h"
#include "Materials/MaterialExpressionDepthFade.h"
#include "Materials/MaterialExpressionMultiply.h"
#include "Materials/MaterialExpressionParticleColor.h"
#include "Materials/MaterialExpressionParticleRandom.h"
#include "Materials/MaterialExpressionParticleRelativeTime.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionTime.h"
#include "Materials/MaterialExpressionFresnel.h"
#include "Materials/MaterialExpressionParticlePositionWS.h"
#include "Materials/MaterialExpressionSubtract.h"
#include "Materials/MaterialExpressionTextureObject.h"
#include "Materials/MaterialExpressionTruncateLWC.h"
#include "Materials/MaterialExpressionVertexColor.h"
#include "Materials/MaterialExpressionVertexNormalWS.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialExpressionVectorParameter.h"

namespace EwigfelsFxMaterials
{
	const TCHAR* Folder = TEXT("/Game/VFX/Neu/Materials");

	/** Rausch-Helfer für alle Custom-Knoten (HLSL erlaubt Methoden in lokalen Structs). */
	const TCHAR* NoiseLib =
		TEXT("struct EwN {\n")
		TEXT("  float h(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }\n")
		TEXT("  float n(float2 p) { float2 i = floor(p); float2 f = frac(p); float2 u = f * f * (3.0 - 2.0 * f);\n")
		TEXT("    return lerp(lerp(h(i), h(i + float2(1, 0)), u.x), lerp(h(i + float2(0, 1)), h(i + float2(1, 1)), u.x), u.y); }\n")
		TEXT("  float fbm(float2 p) { float v = 0.0; float a = 0.5; for (int k = 0; k < 4; k++) { v += a * n(p); p = p * 2.03 + 17.1; a *= 0.5; } return v; }\n")
		TEXT("};\n")
		TEXT("EwN N;\n");

	enum class EMode : uint8 { Additive, Translucent, Distort, Decal, Composite, Lit };

	struct FSpec
	{
		const TCHAR* Name;
		EMode Mode;
		const TCHAR* Code; // Composite: rgb vormultipliziert + Deckkraft; Lit: Leuchten rgb + Rauheit; sonst gibt float4 zurück (Additiv: rgb; Durchscheinend: rgb + Deckkraft; Distort: Normale xyz + Stärke; Decal: Leuchten rgb + Deckkraft)
		const TCHAR* Texture = nullptr; // Bildfolge 8x8 aus Scripts/Blender/zauber_sim.py
		const TCHAR* Offset = nullptr;  // float3: verschiebt die Punkte einer Form (LP = Lage zum Partikel in cm)
		FLinearColor Base = FLinearColor::Black; // nur Lit
	};

	// Bildfolge weich abspielen: n = Bildnummer (0..63), sm = Rauch im Licht, gl = Glut, a = Dichte
#define EW_SIM(BILD, ZOOM) \
	TEXT("float2 u = (UV - 0.5) / (" ZOOM ") + 0.5; if (Rnd > 0.5) u.x = 1.0 - u.x; u = saturate(u);\n") \
	TEXT("float n = " BILD "; float f0 = floor(n), f1 = min(f0 + 1.0, 63.0);\n") \
	TEXT("float2 dx = ddx(u) / 8.0, dy = ddy(u) / 8.0;\n") \
	TEXT("float4 t = lerp(Tex.SampleGrad(TexSampler, (u + float2(fmod(f0, 8.0), floor(f0 / 8.0))) / 8.0, dx, dy),\n") \
	TEXT("  Tex.SampleGrad(TexSampler, (u + float2(fmod(f1, 8.0), floor(f1 / 8.0))) / 8.0, dx, dy), n - f0);\n") \
	TEXT("float sm = t.r * 0.85 + t.b * 0.45 + 0.10; float gl = t.g; float lum = max(PC.r, max(PC.g, PC.b));\n")
	const TCHAR* SimFolder = TEXT("/Game/VFX/Neu/Sim");

	const FSpec Specs[] = {
		{ TEXT("M_EwFx_Glow"), EMode::Additive, TEXT(
			"float2 p = (UV - 0.5) * 2.0; float g = 1.0 - saturate(length(p));\n"
			"float glow = g * g * g; float core = pow(g, 10.0);\n"
			"float fl = 0.85 + 0.3 * N.n(float2(Tm * 22.0 + Rnd * 13.0, Rnd * 7.0));\n"
			"float lum = max(PC.r, max(PC.g, PC.b));\n"
			"return float4((PC.rgb * glow + lum * core * 0.3) * PC.a * fl, 1.0);") },
		{ TEXT("M_EwFx_Streak"), EMode::Additive, TEXT(
			"float ax = abs(UV.x - 0.5) * 2.0; float ay = abs(UV.y - 0.5) * 2.0;\n"
			"float m = pow(saturate(1.0 - ax), 3.0) * pow(saturate(1.0 - ay), 1.5);\n"
			"float core = pow(saturate(1.0 - ax), 12.0) * pow(saturate(1.0 - ay), 3.0);\n"
			"float lum = max(PC.r, max(PC.g, PC.b));\n"
			"return float4((PC.rgb * m + lum * core * 0.5) * PC.a * (1.0 - Age * Age), 1.0);") },
		{ TEXT("M_EwFx_Beam"), EMode::Additive, TEXT(
			"float ac = abs(UV.y - 0.5) * 2.0;\n"
			"float glow = pow(saturate(1.0 - ac), 2.0); float core = pow(saturate(1.0 - ac), 9.0);\n"
			"float fl = 0.6 + 0.8 * N.n(float2(UV.x * 10.0 - Tm * 45.0, Rnd * 31.0));\n"
			"float lum = max(PC.r, max(PC.g, PC.b));\n"
			"return float4((PC.rgb * glow * fl + lum * core * 0.35) * PC.a, 1.0);") },
		{ TEXT("M_EwFx_Hex"), EMode::Additive, TEXT(
			"float2 p = (UV - 0.5) * 2.0; float r = length(p); float ang = atan2(p.y, p.x);\n"
			"float rot = Tm * 1.6 + Rnd * 6.2831853;\n"
			"float2 a = abs(p); float hx = max(a.x * 0.8660254 + a.y * 0.5, a.y);\n"
			"float hexLine = exp(-pow((hx - 0.62) * 28.0, 2.0));\n"
			"float ring = exp(-pow((r - 0.86) * 30.0, 2.0));\n"
			"float ticks = step(0.55, frac((ang + rot) / 6.2831853 * 24.0)) * exp(-pow((r - 0.75) * 40.0, 2.0));\n"
			"float seg = frac((ang - rot * 1.7) / 6.2831853 * 6.0);\n"
			"float runes = step(0.15, seg) * step(seg, 0.45) * exp(-pow((r - 0.95) * 45.0, 2.0));\n"
			"float scan = 0.8 + 0.2 * sin(p.y * 60.0 + Tm * 20.0);\n"
			"float fl = 0.9 + 0.1 * sin(Tm * 50.0 + Rnd * 20.0);\n"
			"float m = (hexLine + ring * 0.8 + ticks * 0.9 + runes) * scan * fl * saturate(1.1 - r * 0.9);\n"
			"float lum = max(PC.r, max(PC.g, PC.b));\n"
			"return float4((PC.rgb * m + lum * m * m * m * 0.3) * PC.a, 1.0);") },
		{ TEXT("M_EwFx_Smoke"), EMode::Translucent, TEXT(
			"float2 p = (UV - 0.5) * 2.0; float r = length(p);\n"
			"float2 q = UV * 2.2 + float2(Rnd * 9.0, Rnd * 5.0) + float2(0.0, -Age * 0.6);\n"
			"float f = N.fbm(q * 1.6);\n"
			"float dens = saturate(saturate(1.0 - r) * 1.4 * f * 1.8 - Age * 0.9);\n"
			"float shade = 0.55 + 0.45 * saturate(f * 1.5 - p.y * 0.3);\n"
			"return float4(PC.rgb * shade, dens * PC.a);") },
		{ TEXT("M_EwFx_Distort"), EMode::Distort, TEXT(
			"float2 p = (UV - 0.5) * 2.0; float r = saturate(length(p));\n"
			"float m = (1.0 - r) * (1.0 - r) * PC.a * (1.0 - Age);\n"
			"float2 q = UV * 4.0 + float2(Rnd * 11.0, Tm * 1.5);\n"
			"float nx = N.n(q) - 0.5; float ny = N.n(q + 7.3) - 0.5;\n"
			"return float4(normalize(float3(nx * m * 2.0, ny * m * 2.0, 1.0)), m);") },
		{ TEXT("M_EwFx_Scorch"), EMode::Decal, TEXT(
			"float2 p = (UV - 0.5) * 2.0; float r = length(p);\n"
			"float f = N.fbm(UV * 5.0 + 3.7);\n"
			"float burn = saturate((1.0 - r) * 1.6 - f * 0.7);\n"
			"float m = smoothstep(0.05, 0.4, burn);\n"
			"float edge = saturate(1.0 - abs(burn - 0.25) * 6.0) * step(0.001, burn);\n"
			"float hot = Life * Life * Life;\n"
			"float3 em = Col.rgb * (edge * 25.0 + pow(burn, 3.0) * 8.0) * hot;\n"
			"return float4(em, m * Life);") },
		// --- simuliertes Feuer und Rauch
		{ TEXT("M_EwFx_Explosion"), EMode::Composite, EW_SIM("saturate(Age) * 62.99", "lerp(0.8, 1.0, Age)")
			TEXT("float3 feuer = (PC.rgb * pow(gl, 1.5) + lum * pow(gl, 4.0) * float3(0.35, 0.24, 0.07)) * lerp(0.18, 1.35, saturate(t.r * 1.3)) * PC.a;\n"
			"float a = t.a * (1.0 - smoothstep(0.55, 1.0, Age)) * PC.a * DF;\n"
			"return float4(float3(0.07, 0.062, 0.057) * sm * a + feuer * DF, a * (1.0 - gl * 0.6));"), TEXT("T_Fx_explosion") },
		{ TEXT("M_EwFx_Flamme"), EMode::Composite, EW_SIM("frac(Tm * 0.7 + Rnd) * 62.99", "lerp(0.75, 1.1, Age)")
			TEXT("float zerfall = saturate(1.25 - Age * 1.3); gl = saturate(gl * 1.15 - Age * 0.55) * saturate(Age * 12.0);\n"
			"float3 feuer = (PC.rgb * pow(gl, 1.4) + lum * pow(gl, 5.0) * float3(0.35, 0.24, 0.08)) * PC.a;\n"
			"float a = t.a * zerfall * saturate(Age * 8.0) * 0.35 * PC.a * DF;\n"
			"return float4(float3(0.12, 0.11, 0.10) * sm * a + feuer * DF, a);"), TEXT("T_Fx_flamme") },
		{ TEXT("M_EwFx_Rauch"), EMode::Composite, EW_SIM("(0.12 + saturate(Age) * 0.88) * 62.99", "lerp(0.75, 1.0, Age)")
			TEXT("float a = saturate(t.a * 1.2) * PC.a * saturate(Age * 10.0) * (1.0 - Age * Age) * DF;\n"
			"return float4(PC.rgb * sm * a, a);"), TEXT("T_Fx_rauch") },
		{ TEXT("M_EwFx_Welle"), EMode::Composite, EW_SIM("saturate(Age) * 62.99", "lerp(0.7, 1.0, Age)")
			TEXT("float rand = smoothstep(0.0, 0.16, u.x) * smoothstep(1.0, 0.84, u.x); float a = saturate(t.a * 1.2) * rand * PC.a * (1.0 - Age * Age) * DF;\n"
			"return float4(PC.rgb * sm * a, a);"), TEXT("T_Fx_welle") },
		// --- feste Formen aus Scripts/Blender/zauber_formen.py
		{ TEXT("M_EwFx_Kristall"), EMode::Lit, TEXT(
			"float rand = pow(Fr, 2.0); float ader = pow(N.fbm(UV * float2(5.0, 9.0) + VC.r * 17.0), 3.0);\n"
			"return float4(PC.rgb * (rand * 0.9 + ader * 0.7 + VC.b * 0.25) + float3(0.5, 0.75, 1.0) * rand * 0.35, 0.10 + ader * 0.35);"), nullptr,
			TEXT("float auf = saturate(Age * 14.0); auf = 1.0 - pow(1.0 - auf, 3.0); float weg = saturate((Age - 0.72) / 0.28); return LP * (auf * (1.0 - weg * weg) - 1.0);"),
			FLinearColor(0.42f, 0.62f, 0.78f) },
		{ TEXT("M_EwFx_Lanze"), EMode::Lit, TEXT(
			"float rand = pow(Fr, 2.0); float ader = pow(N.fbm(UV * float2(5.0, 9.0) + VC.r * 17.0), 3.0);\n"
			"return float4(PC.rgb * (rand + ader * 0.9 + VC.b * 0.4) + float3(0.5, 0.75, 1.0) * rand * 0.4, 0.08 + ader * 0.3);"), nullptr, nullptr, FLinearColor(0.42f, 0.62f, 0.78f) },
		{ TEXT("M_EwFx_Fels"), EMode::Lit, TEXT(
			"float k = N.fbm(LP.xy * 0.9 + LP.z * 0.7 + Rnd * 9.0); float riss = pow(saturate(1.0 - abs(k - 0.5) * 7.0), 3.0);\n"
			"return float4(PC.rgb * riss * pow(1.0 - Age, 2.0), 0.9);"), nullptr,
			TEXT("return LP * (1.0 - smoothstep(0.8, 1.0, Age) - 1.0);"), FLinearColor(0.045f, 0.04f, 0.036f) },
		{ TEXT("M_EwFx_Band"), EMode::Additive, TEXT(
			"float quer = 1.0 - abs(UV.y - 0.5) * 2.0; float lauf = UV.x * 1.6 - Tm * 2.6 + VC.r * 7.0;\n"
			"float f = N.fbm(float2(lauf * 3.0, UV.y * 2.0 + VC.r * 11.0)); float zug = pow(0.5 + 0.5 * sin(lauf * 6.2831853), 1.5);\n"
			"float m = pow(saturate(quer), 1.4) * smoothstep(0.32, 0.75, f + zug * 0.3) * sin(3.14159 * saturate(UV.x));\n"
			"float lum = max(PC.r, max(PC.g, PC.b));\n"
			"return float4((PC.rgb * m + lum * pow(saturate(quer), 8.0) * m * 0.5) * PC.a * saturate(Age * 10.0) * (1.0 - Age * Age), 1.0);") },
		{ TEXT("M_EwFx_Druck"), EMode::Additive, TEXT(
			"float kante = pow(saturate(UV.y), 3.0) * saturate((1.0 - UV.y) * 6.0);\n"
			"float f = N.fbm(float2(UV.x * 42.0, UV.y * 3.0 - Tm * 2.0)); float weg = 1.0 - Age;\n"
			"float m = kante * smoothstep(0.25 + Age * 0.4, 0.8, f + 0.25) * weg * weg;\n"
			"float lum = max(PC.r, max(PC.g, PC.b));\n"
			"return float4((PC.rgb * m + lum * m * m * 0.4) * PC.a, 1.0);"), nullptr,
			TEXT("float g = 1.0 - pow(1.0 - saturate(Age), 3.0); return LP * (lerp(0.12, 1.0, g) - 1.0) * float3(1.0, 1.0, 1.0);") },
		// Schild: Platten setzen sich von der Mitte aus zusammen, Kanten leuchten, Wellen laufen nach außen. Der Partikel lebt 600 s (Age * 600 = Sekunden).
		{ TEXT("M_EwFx_Schild"), EMode::Composite, TEXT(
			"float t = Age * 600.0 - VC.g * 0.22 - VC.r * 0.08; float da = saturate(t / 0.10); float blitz = exp(-max(t, 0.0) * 9.0) * da;\n"
			"float2 q = (UV - 0.5) * 2.0; float r = length(q); float kante = pow(VC.b, 1.5);\n"
			"float rune = smoothstep(0.03, 0.0, abs(max(abs(q.x) * 0.866 + abs(q.y) * 0.5, abs(q.y)) - 0.42)) * step(0.62, VC.r);\n"
			"float welle = exp(-pow((VC.g - frac(Tm * 0.42) * 1.5) * 8.0, 2.0)); float puls = 0.75 + 0.5 * N.n(float2(Tm * 1.7 + VC.r * 40.0, VC.r * 9.0));\n"
			"float nebel = N.fbm(LP.yz * 0.035 + Tm * 0.25); float lum = max(PC.r, max(PC.g, PC.b));\n"
			"float hell = kante * (0.55 + welle * 1.3) * puls + rune * (0.35 + welle) + nebel * 0.10 + welle * 0.12 + blitz * 1.6 + pow(Fr, 3.0) * 0.4;\n"
			"float3 c = PC.rgb * hell + lum * pow(kante, 4.0) * (0.10 + welle * 0.35);\n"
			"return float4(c * da * PC.a, da * (0.05 + kante * 0.18 + nebel * 0.06));"), nullptr,
			TEXT("float t = Age * 600.0 - VC.g * 0.22 - VC.r * 0.08; float zu = 1.0 - saturate(t / 0.16); return LP * zu * zu * (0.35 + VC.r * 0.5);") },
		// Treffer auf dem Schild: ein heller Ring läuft über die Platten
		{ TEXT("M_EwFx_Schildwelle"), EMode::Additive, TEXT(
			"float ring = exp(-pow((VC.g - Age * 1.35) * 5.0, 2.0)); float kante = pow(VC.b, 1.3); float lum = max(PC.r, max(PC.g, PC.b));\n"
			"float m = ring * (0.35 + kante * 1.4) * (1.0 - Age);\n"
			"return float4((PC.rgb * m + lum * ring * pow(kante, 3.0) * 0.4) * PC.a, 1.0);"), nullptr,
			TEXT("float ring = exp(-pow((VC.g - Age * 1.35) * 5.0, 2.0)); return Nw * ring * 5.0;") },
		// Schild fällt: Platten fliegen auseinander und verglühen
		{ TEXT("M_EwFx_Schildbruch"), EMode::Additive, TEXT(
			"float kante = pow(VC.b, 1.4); float weg = saturate(1.0 - Age * (1.1 + VC.r)); float lum = max(PC.r, max(PC.g, PC.b));\n"
			"return float4((PC.rgb * (kante * 1.2 + 0.08) + lum * pow(kante, 4.0) * 0.25) * weg * weg * PC.a, 1.0);"), nullptr,
			TEXT("float g = 1.0 - pow(1.0 - Age, 2.0); return LP * g * (0.25 + VC.r * 0.55) + float3(0.0, 0.0, -45.0 * Age * Age * (0.5 + VC.r));") },
	};

	template <typename T>
	T* Node(UMaterial* M, int32 X, int32 Y)
	{
		return Cast<T>(UMaterialEditingLibrary::CreateMaterialExpression(M, T::StaticClass(), X, Y));
	}

	UMaterial* LoadOrCreate(const FString& Name, TArray<FString>& Errors)
	{
		const FString Path = FString(Folder) / Name;
		if (UEditorAssetLibrary::DoesAssetExist(Path))
		{
			UMaterial* Existing = Cast<UMaterial>(UEditorAssetLibrary::LoadAsset(Path));
			if (Existing)
			{
				UMaterialEditingLibrary::DeleteAllMaterialExpressions(Existing);
			}
			return Existing;
		}
		IAssetTools& Tools = FModuleManager::LoadModuleChecked<FAssetToolsModule>("AssetTools").Get();
		UMaterial* M = Cast<UMaterial>(Tools.CreateAsset(Name, Folder, UMaterial::StaticClass(), NewObject<UMaterialFactoryNew>()));
		if (!M)
		{
			Errors.Add(Name + TEXT(": ließ sich nicht anlegen"));
		}
		return M;
	}

	void AddInput(UMaterialExpressionCustom* C, const TCHAR* Name, UMaterialExpression* From, int32 Output = 0)
	{
		FCustomInput In;
		In.InputName = Name;
		In.Input.Connect(Output, From);
		C->Inputs.Add(In);
	}

	UMaterialExpressionComponentMask* Mask(UMaterial* M, UMaterialExpression* From, bool R, bool G, bool B, bool A, int32 Y)
	{
		UMaterialExpressionComponentMask* Out = Node<UMaterialExpressionComponentMask>(M, 0, Y);
		Out->Input.Connect(0, From);
		Out->R = R;
		Out->G = G;
		Out->B = B;
		Out->A = A;
		return Out;
	}

	/** LP = Punkt relativ zum Partikel (cm), VC = Farbe der Form, Nw = Normale. */
	void AddShapeInputs(UMaterial* M, UMaterialExpressionCustom* C)
	{
		UMaterialExpressionSubtract* Sub = Node<UMaterialExpressionSubtract>(M, -950, 400);
		Sub->A.Connect(0, Node<UMaterialExpressionWorldPosition>(M, -1150, 400));
		Sub->B.Connect(0, Node<UMaterialExpressionParticlePositionWS>(M, -1150, 500));
		UMaterialExpressionTruncateLWC* Cut = Node<UMaterialExpressionTruncateLWC>(M, -850, 400);
		Cut->Input.Connect(0, Sub);
		AddInput(C, TEXT("LP"), Cut);
		AddInput(C, TEXT("VC"), Node<UMaterialExpressionVertexColor>(M, -800, 500));
	}

	bool BuildOne(const FSpec& S, TArray<FString>& Errors)
	{
		UMaterial* M = LoadOrCreate(S.Name, Errors);
		if (!M)
		{
			return false;
		}
		const bool bDecal = S.Mode == EMode::Decal;
		M->MaterialDomain = bDecal ? MD_DeferredDecal : MD_Surface;
		M->BlendMode = S.Mode == EMode::Additive ? BLEND_Additive : S.Mode == EMode::Composite ? BLEND_AlphaComposite : S.Mode == EMode::Lit ? BLEND_Opaque : BLEND_Translucent;
		M->SetShadingModel(S.Mode == EMode::Additive || S.Mode == EMode::Translucent || S.Mode == EMode::Composite ? MSM_Unlit : MSM_DefaultLit);
		M->TwoSided = !bDecal;
		if (!bDecal)
		{
			M->bUsedWithNiagaraSprites = true;
			M->bUsedWithNiagaraRibbons = true;
			M->bUsedWithNiagaraMeshParticles = true;
		}

		UMaterialExpressionCustom* C = Node<UMaterialExpressionCustom>(M, -400, 0);
		C->Description = S.Name;
		C->OutputType = CMOT_Float4;
		C->Code = FString(NoiseLib) + S.Code;
		C->Inputs.Reset();
		AddInput(C, TEXT("UV"), Node<UMaterialExpressionTextureCoordinate>(M, -800, -200));
		UMaterialExpressionTime* Time = Node<UMaterialExpressionTime>(M, -800, 0);
		AddInput(C, TEXT("Tm"), Time);
		if (bDecal)
		{
			AddInput(C, TEXT("Life"), Node<UMaterialExpressionDecalLifetimeOpacity>(M, -800, 100));
			UMaterialExpressionVectorParameter* Col = Node<UMaterialExpressionVectorParameter>(M, -800, 200);
			Col->ParameterName = TEXT("Color");
			Col->DefaultValue = FLinearColor(1.f, 0.35f, 0.08f);
			AddInput(C, TEXT("Col"), Col);
		}
		else
		{
			AddInput(C, TEXT("PC"), Node<UMaterialExpressionParticleColor>(M, -800, 100), 5); // Ausgang 5 = RGBA (0 ist nur RGB)
			AddInput(C, TEXT("Age"), Node<UMaterialExpressionParticleRelativeTime>(M, -800, 200));
			AddInput(C, TEXT("Rnd"), Node<UMaterialExpressionParticleRandom>(M, -800, 300));
			if (S.Mode != EMode::Distort)
			{
				AddShapeInputs(M, C);
				AddInput(C, TEXT("Fr"), Node<UMaterialExpressionFresnel>(M, -800, 600));
			}
			if (S.Mode == EMode::Composite)
			{
				UMaterialExpressionDepthFade* Soft = Node<UMaterialExpressionDepthFade>(M, -800, 700);
				Soft->FadeDistanceDefault = 35.f;
				AddInput(C, TEXT("DF"), Soft);
			}
			if (S.Texture)
			{
				UMaterialExpressionTextureObject* Tex = Node<UMaterialExpressionTextureObject>(M, -800, 800);
				Tex->Texture = Cast<UTexture>(UEditorAssetLibrary::LoadAsset(FString(SimFolder) / S.Texture));
				Tex->SamplerType = SAMPLERTYPE_LinearColor;
				if (!Tex->Texture)
				{
					Errors.Add(FString(S.Texture) + TEXT(": Bildfolge fehlt (Scripts/Python/build_zauber.py)"));
				}
				AddInput(C, TEXT("Tex"), Tex);
			}
		}

		UMaterialEditorOnlyData* Data = M->GetEditorOnlyData();
		UMaterialExpressionComponentMask* Rgb = Mask(M, C, true, true, true, false, -100);
		UMaterialExpressionComponentMask* A = Mask(M, C, false, false, false, true, 100);
		switch (S.Mode)
		{
		case EMode::Additive:
			Data->EmissiveColor.Connect(0, Rgb);
			break;
		case EMode::Composite:
			Data->EmissiveColor.Connect(0, Rgb);
			Data->Opacity.Connect(0, A);
			break;
		case EMode::Lit:
		{
			UMaterialExpressionConstant3Vector* Base = Node<UMaterialExpressionConstant3Vector>(M, 200, -250);
			Base->Constant = S.Base;
			Data->BaseColor.Connect(0, Base);
			Data->EmissiveColor.Connect(0, Rgb);
			Data->Roughness.Connect(0, A);
			break;
		}
		case EMode::Translucent:
		{
			Data->EmissiveColor.Connect(0, Rgb);
			UMaterialExpressionDepthFade* Fade = Node<UMaterialExpressionDepthFade>(M, 200, 100);
			Fade->InOpacity.Connect(0, A);
			Fade->FadeDistanceDefault = 50.f;
			Data->Opacity.Connect(0, Fade);
			break;
		}
		case EMode::Distort:
		{
			// Lichtbrechung: Normale aus Rauschen, Brechzahl 1 + 0,25 × Stärke; selbst unsichtbar (Deckkraft 0)
			Data->Normal.Connect(0, Rgb);
			UMaterialExpressionMultiply* Ior = Node<UMaterialExpressionMultiply>(M, 200, 100);
			Ior->A.Connect(0, A);
			Ior->ConstB = 0.25f;
			UMaterialExpressionAdd* One = Node<UMaterialExpressionAdd>(M, 350, 100);
			One->A.Connect(0, Ior);
			One->ConstB = 1.f;
			Data->Refraction.Connect(0, One);
			UMaterialExpressionConstant* Zero = Node<UMaterialExpressionConstant>(M, 200, 250);
			Zero->R = 0.f;
			Data->Opacity.Connect(0, Zero);
			break;
		}
		case EMode::Decal:
		{
			// Verkohlter Grund, Rand glüht in der Zauberfarbe nach und erlischt mit der Decal-Lebenszeit
			UMaterialExpressionConstant3Vector* Char = Node<UMaterialExpressionConstant3Vector>(M, 200, -250);
			Char->Constant = FLinearColor(0.02f, 0.017f, 0.014f);
			Data->BaseColor.Connect(0, Char);
			UMaterialExpressionConstant* Rough = Node<UMaterialExpressionConstant>(M, 200, -150);
			Rough->R = 0.95f;
			Data->Roughness.Connect(0, Rough);
			Data->EmissiveColor.Connect(0, Rgb);
			Data->Opacity.Connect(0, A);
			break;
		}
		}

		if (S.Offset)
		{
			UMaterialExpressionCustom* W = Node<UMaterialExpressionCustom>(M, -400, 900);
			W->OutputType = CMOT_Float3;
			W->Code = S.Offset;
			W->Inputs.Reset();
			AddInput(W, TEXT("Age"), Node<UMaterialExpressionParticleRelativeTime>(M, -800, 900));
			AddInput(W, TEXT("Nw"), Node<UMaterialExpressionVertexNormalWS>(M, -800, 1000));
			AddShapeInputs(M, W);
			Data->WorldPositionOffset.Connect(0, W);
		}

		const TArray<FString> CompileErrors = UMaterialEditingLibrary::RecompileMaterial(M);
		for (const FString& E : CompileErrors)
		{
			Errors.Add(FString::Printf(TEXT("%s: %s"), S.Name, *E));
		}
		UEditorAssetLibrary::SaveLoadedAsset(M, false);
		return CompileErrors.Num() == 0;
	}

	int32 BuildAll()
	{
		TArray<FString> Errors;
		int32 Ok = 0;
		for (const FSpec& S : Specs)
		{
			Ok += BuildOne(S, Errors) ? 1 : 0;
		}
		for (const FString& E : Errors)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Ewigfels FX] Material %s"), *E);
		}
		UE_LOG(LogTemp, Display, TEXT("[Ewigfels FX] Materialien: %d von %d ohne Fehler"), Ok, UE_ARRAY_COUNT(Specs));
		return Ok;
	}

	FString Path(const TCHAR* Name)
	{
		return FString::Printf(TEXT("%s/%s.%s"), Folder, Name, Name);
	}

	bool AllExist()
	{
		for (const FSpec& S : Specs)
		{
			if (!UEditorAssetLibrary::DoesAssetExist(FString(Folder) / S.Name))
			{
				return false;
			}
		}
		return true;
	}
}
