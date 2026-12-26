// Copyright Ewigfels. Alle Rechte vorbehalten.

using UnrealBuildTool;

/// Primäres Spielmodul. Systeme liegen vorerst als Unterordner hier
/// (WorldState, Quest, Dialogue, Save, Magic, Combat, Character, AI, Camera, World, UI)
/// und werden zu eigenen Modulen, sobald sie groß genug sind.
public class Ewigfels : ModuleRules
{
	public Ewigfels(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"Json",
			"SUDS",              // Dialoge (Plugins/ThirdParty/SUDS, Install-Plugins.ps1)
			"Niagara",           // Weisen-VFX
			"AIModule",          // Gegner-KI
			"GameplayTasks",     // von AIModule gebraucht
			"NavigationSystem",  // Wegfindung der Gegner
			"CinematicCamera",   // Dialog-Kamera
			"AnimGraphRuntime"   // UKismetAnimationLibrary (AnimInstance)
		});

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"NetCore",           // Replikation (FVector_NetQuantize, Push-Model-kompatibel)
			"HairStrandsCore",   // MetaHuman-Haare (Groom) an der Spielfigur
			"RenderCore",        // HUD: runde Formen (GWhiteTexture)
			"Slate",             // Charakter-Editor-Fenster (ohne UMG-Asset)
			"SlateCore",
			"EngineSettings",    // Startkarte (UGameMapsSettings)
			"AudioMixer",        // Hörprobe aufnehmen (Ewigfels.Test.Klang)
			"JsonUtilities",     // Look-Code (FJsonObjectConverter)
			"ApplicationCore"    // Zwischenablage für Ewigfels.Look.Code
		});
	}
}
