// Copyright Ewigfels. Alle Rechte vorbehalten.

// Neuer Zauber-Look (docs/ZAUBER_LOOK.md): Materialien ohne fremde Texturen. Jede Form wird im Shader berechnet
// (Custom-HLSL), Farbe und Helligkeit kommen aus der Partikelfarbe (HDR aus Niagara), Ausblenden über das Partikelalter.
// - additiv: Glow (heller Kern + Glühen, flackert), Streak (gestreckter Funke), Beam (Strahl mit weißem Kern), Hex (holografische Rune)
// - durchscheinend: Smoke (Rauch aus Rauschen, löst sich mit dem Alter auf), Distort (Hitzeflimmern per Lichtbrechung)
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

	enum class EMode : uint8 { Additive, Translucent, Distort, Decal };

	struct FSpec
	{
		const TCHAR* Name;
		EMode Mode;
		const TCHAR* Code; // gibt float4 zurück (Additiv: rgb; Durchscheinend: rgb + Deckkraft; Distort: Normale xyz + Stärke; Decal: Leuchten rgb + Deckkraft)
	};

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

	bool BuildOne(const FSpec& S, TArray<FString>& Errors)
	{
		UMaterial* M = LoadOrCreate(S.Name, Errors);
		if (!M)
		{
			return false;
		}
		const bool bDecal = S.Mode == EMode::Decal;
		M->MaterialDomain = bDecal ? MD_DeferredDecal : MD_Surface;
		M->BlendMode = S.Mode == EMode::Additive ? BLEND_Additive : BLEND_Translucent;
		M->SetShadingModel(S.Mode == EMode::Additive || S.Mode == EMode::Translucent ? MSM_Unlit : MSM_DefaultLit);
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
		}

		UMaterialEditorOnlyData* Data = M->GetEditorOnlyData();
		UMaterialExpressionComponentMask* Rgb = Mask(M, C, true, true, true, false, -100);
		UMaterialExpressionComponentMask* A = Mask(M, C, false, false, false, true, 100);
		switch (S.Mode)
		{
		case EMode::Additive:
			Data->EmissiveColor.Connect(0, Rgb);
			break;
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
