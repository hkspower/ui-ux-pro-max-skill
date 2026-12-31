#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "Combat/SaudAnime.h"
#include "Combat/SaudMenu.h"
#include "Combat/SaudSystem.h"
#include "SaudHUD.generated.h"

class AEnemyFighter;

/**
 * The fight HUD -- since 2026-09-24, with the anime look; until then this
 * build had no HUD at all: no class, no widget, no Blueprint; the
 * fighters' health existed only as numbers. Drawn as a manga page until
 * 2026-09-26, as a dark fantasy's until 2026-09-28 ("use darker theme style
 * like Demon's Souls": dark plates, bronze keylines, thin flat bars), and
 * since then as a dark seinen's ("make all game like dark anime adult
 * style").
 *
 * Every part is a window of the System since 2026-10-03, and since
 * 2026-12-23 they are a frame round the fight. Top left, STATUS: its own
 * cell, his name and the repair kits he carries; his health with a cream
 * trail that holds for a beat and then drains; his stamina a thin line; his
 * rage as five cells, which a full rage turns into one solid block saying
 * READY in dark letters; and, once he carries HAWK FIST, "MP" and one pip a
 * burning punch. At low health its edge pulses in danger's colour, the
 * STATUS cell turns solid danger and what is gone of the bar a dark red.
 * Right, COMBO: the count alone, from two, punching as it goes up, never
 * over 999. Along the bottom, under the men's feet, a boss's WARNING: his
 * name and his health on one line, wiping open when he is first seen. Over
 * a street man's head, a short bar for a while after he is hit.
 *
 * Every shape, colour and number is SaudHud::Build's (Combat/SaudAnime.h),
 * a pure function the harness checks -- title-safe, apart, out of the
 * fight, legible, 3:1 bars -- on what it draws, and Tools/look/
 * hud_preview.py draws without an engine. This gathers the game's state
 * into an FHudState and rasterises Build's list: its triangles batched
 * into one Canvas triangle item between texts, so the order is kept, and
 * each text stroked in ink (a dark word on its own solid block has none).
 * Canvas, not UMG: it needs no asset, so it works the first time the project
 * opens.
 *
 * Since 2026-09-30 the menus too: while USaudMenuSubsystem has one open,
 * SaudMenu::Build's list (Combat/SaudMenu.h) is drawn the same way, over
 * the fight HUD on a pause and instead of it under the title. The menu's
 * strings live here (MenuString), as the HUD's do: a text item is a slot
 * and a value, never a string. English only -- FCanvasTextItem does no
 * Arabic shaping, so the browser's Arabic sub-lines are not drawn.
 *
 * Since 2026-10-07 the System's windows too (Combat/SaudSystem.h): the
 * Halqa talking to Saud -- QUEST, LEVEL UP, RANK, SKILL ACQUIRED, GATE
 * CLEARED, YOU WENT DOWN -- and the open quest, FIND THE WAY UP, under
 * STATUS. USaudSystemSubsystem holds the model; this advances it each
 * frame in real time (not under a menu) and draws SaudSystem::Build's list
 * over the fight HUD and under a menu, the same way. Its texts carry their
 * words (the lines are data, DT_SystemLines.json), and a reward or a
 * status is set flush right. A boss's WARNING is still this HUD's own.
 */
UCLASS()
class SAUDFIGHTER_API ASaudHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	struct FEnemyMark
	{
		float LastHealth = -1.f;
		float Since = 1000.f;           // seconds since he was last hit
		SaudHud::FGhost Ghost;
	};

	SaudHud::FGhost PlayerGhost;
	SaudHud::FGhost BossGhost;
	TWeakObjectPtr<AEnemyFighter> Boss;
	/** Clock when the boss was first seen: his banner's reveal. */
	float BossFoundAt = 0.f;
	TMap<TWeakObjectPtr<AEnemyFighter>, FEnemyMark> Marks;

	int32 LastCombo = 0;
	float SinceComboHit = 1000.f;
	int32 LastDenials = 0;
	float SinceDenied = 1000.f;
	float Clock = 0.f;

	/** Build's output: about 80 KB, so a member, not on the stack. */
	SaudHud::FDrawList List;
	/** SaudMenu::Build's: larger still (the controls diagram). */
	SaudMenu::FMenuList MenuList;
	/** SaudSystem::Build's: the System's windows. */
	SaudSystem::FSysList SysList;

	void GatherPlayer(SaudHud::FHudState& State, float Dt);
	void GatherBoss(SaudHud::FHudState& State, float Dt);
	void GatherStreet(SaudHud::FHudState& State, float Dt);
	/** The ring round a man winding up a heavy strike, if he is on screen. */
	void AddWarnRing(SaudHud::FHudState& State, APlayerController* PC, const AEnemyFighter* E) const;

	/** Draws the list in its order: triangles, flushed before each text. */
	void Emit();
	void Flush(int32 From, int32 To);
	void Text(const SaudHud::FHudText& Item, const FString& S);

	/** The menu's list, the same way. */
	void EmitMenu();
	void FlushMenu(int32 From, int32 To);
	/** The System's list, the same way. */
	void EmitSystem();
	/** The eight-offset plum edge and the fill, for either list's text. */
	void DrawText(const SaudHud::FPoint& At, float Height, const SaudHud::FRgba& Colour, float Stroke, bool bCentre,
	              const FString& S, float RasterHeight = 0.f);
	/** ...and set left, centred on At, or flush right to it (the System's
	    rewards). Letters are rastered at RasterHeight (0: at Height, which is
	    every text but the punching combo count) and scaled from there. */
	void DrawTextAligned(const SaudHud::FPoint& At, float Height, const SaudHud::FRgba& Colour, float Stroke,
	                     SaudSystem::EAlign Align, const FString& S, float RasterHeight = 0.f);
	/** The string a menu text slot and value stand for (the table in
	    Combat/SaudMenu.h); a ControlsText slot through SaudControls'. */
	static FString MenuString(const SaudMenu::FMenuText& Item);
};
