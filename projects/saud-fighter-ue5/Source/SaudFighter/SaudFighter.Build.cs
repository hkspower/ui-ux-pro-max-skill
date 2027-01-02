using UnrealBuildTool;

public class SaudFighter : ModuleRules
{
	public SaudFighter(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"UMG",
			// The gameplay layer. GAS is three modules and all three are
			// required together: the system, the tags it dispatches on, and the
			// task framework abilities run their timing on.
			"GameplayAbilities",
			"GameplayTags",
			"GameplayTasks",
			"MotionWarping",
			"Niagara"
		});

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			// IPlatformInputDeviceMapper, which SaudInputBindings asks for the player
			"ApplicationCore",
			"Slate",
			"SlateCore",
			// GWhiteTexture, which the HUD's Canvas triangles are drawn with
			// (Game/SaudHUD.cpp).
			"RenderCore",
			// The limiter on the final mix (Game/SaudAudioSubsystem.cpp).
			"AudioMixer",
			// Remote balance: the config subsystem fetches the tables the
			// browser project exports. The game runs without it -- see
			// Game/SaudConfigSubsystem.h -- but the modules are not optional
			// once the file is in the module.
			"HTTP",
			"Json",
			"JsonUtilities",
			// The live link: one socket to the server's /v1/live, so a
			// retune reaches a running game. Game/SaudLiveLinkSubsystem.h.
			"WebSockets"
		});

		// Lets sources include as "Combat/FighterBase.h" rather than by relative path.
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
