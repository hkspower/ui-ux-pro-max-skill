#include "Game/SaudHUD.h"
#include "Combat/EnemyFighter.h"
#include "Combat/SaudCharacter.h"
#include "Combat/SaudControls.h"
#include "Combat/SaudFire.h"
#include "Combat/SaudMotionAnimInstance.h"
#include "Game/SaudGameInstance.h"
#include "Game/SaudMenuSubsystem.h"
#include "Game/SaudSystemSubsystem.h"

#include "CanvasItem.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "EngineFontServices.h"
#include "EngineUtils.h"
#include "Fonts/FontMeasure.h"
#include "Fonts/SlateFontInfo.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "RenderUtils.h"

using namespace SaudHud;

// 2026-09-28, "make all game like dark anime adult style": every colour the
// HUD draws is SaudHud::Colour (Combat/SaudAnime.h), the look's own ink,
// bone, blood and ember among them -- Tools/look/anime_look.py holds those
// four to its LOOK -- and every shape is SaudHud::Build's. Until that day
// this file held the palette itself (InkC, BoneC, a bronze keyline, a moss
// stamina, an oxblood enemy red) and drew each plate and bar on its own.

void ASaudHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}
	// A menu, if one is open: over the fight on a pause (and anything
	// opened from it), instead of the fight under the title (and anything
	// opened from that). ReturnTo is the screen a menu was opened from --
	// the Title or the Pause itself when on one of those.
	const USaudMenuSubsystem* Menu = USaudMenuSubsystem::Get(this);
	const bool bMenu = Menu && Menu->IsOpen();
	const bool bUnderTitle = bMenu && Menu->Model().ReturnTo == SaudMenu::EScreen::Title;

	// Real time: the freeze stops the fight, not the page. A pause stops
	// both: the trails and the boss's wipe hold under the menu (whose own
	// clock the menu subsystem runs, in real time).
	const float Dt = bMenu ? 0.f : FMath::Clamp(static_cast<float>(FApp::GetDeltaTime()), 0.f, 0.1f);
	Clock += Dt;

	FHudState State;
	State.Clock = Clock;
	GatherStreet(State, Dt);
	GatherPlayer(State, Dt);
	GatherBoss(State, Dt);

	const FPage Page = FPage::For(Canvas->ClipX, Canvas->ClipY);
	if (!bUnderTitle)
	{
		Build(Page, State, List);
		Emit();
		// The System, over the fight and under a menu: its clock is real
		// time, held under a menu as the rest is; the world's beside it.
		if (USaudSystemSubsystem* Sys = USaudSystemSubsystem::Get(this))
		{
			Sys->Advance(Dt, bMenu ? 0.f : GetWorld()->GetDeltaSeconds(), GetWorld());
			SaudSystem::Build(Page, Sys->Model(), SysList);
			EmitSystem();
		}
	}
	if (bMenu)
	{
		SaudMenu::Build(Page, Menu->Model(), MenuList);
		EmitMenu();
	}
}

/* ------------------------------------------------------ the game's state */

void ASaudHUD::GatherPlayer(FHudState& State, float Dt)
{
	const ASaudCharacter* Saud = Cast<ASaudCharacter>(GetOwningPawn());
	const int32 Combo = Saud ? Saud->ComboCount : 0;
	SinceComboHit = Combo > LastCombo ? 0.f : SinceComboHit + Dt;
	LastCombo = Combo;
	State.Combo = Combo;
	State.SinceCombo = SinceComboHit;
	if (!Saud)
	{
		State.bPlayer = false;
		return;
	}
	const float HealthF = Saud->GetHealthFraction();
	PlayerGhost.Tick(HealthF, Dt);
	State.Health = HealthF;
	State.Ghost = PlayerGhost.Value;
	State.Stamina = Saud->MaxStamina > 0.f ? Saud->GetStamina() / Saud->MaxStamina : 0.f;
	State.Rage = Saud->GetRageFraction();
	State.bRageReady = Saud->IsRageReady();
	State.Kits = Saud->RepairKits;
	const int32 Denials = Saud->GetStaminaDenials();
	SinceDenied = Denials > LastDenials ? 0.f : SinceDenied + Dt;
	LastDenials = Denials;
	State.SinceDenied = SinceDenied;
	const USaudGameInstance* GI = GetGameInstance<USaudGameInstance>();
	State.bHawk = GI && GI->HasAbility(EAbility::HawkFist);
	State.Mana = Saud->GetManaFraction();
	State.ManaPunch = Saud->GetMaxMana() > 0.f ? SaudFire::ManaCost / Saud->GetMaxMana() : 0.f;
}

void ASaudHUD::GatherBoss(FHudState& State, float Dt)
{
	// The nearest living boss, kept while he lives.
	AEnemyFighter* B = Boss.Get();
	if (!B || !B->IsAlive())
	{
		B = nullptr;
		const APawn* P = GetOwningPawn();
		float Best = TNumericLimits<float>::Max();
		for (TActorIterator<AEnemyFighter> It(GetWorld()); It; ++It)
		{
			if (!It->bIsBoss || !It->IsAlive())
			{
				continue;
			}
			const float D = P ? FVector::DistSquared(P->GetActorLocation(), It->GetActorLocation()) : 0.f;
			if (D < Best)
			{
				Best = D;
				B = *It;
			}
		}
		Boss = B;
		// Start the trail where he is, not at full: a boss met already hurt
		// has no cut to show. And his banner wipes open from now.
		BossGhost = FGhost();
		if (B)
		{
			BossGhost.Value = BossGhost.Last = B->GetHealthFraction();
			BossFoundAt = Clock;
		}
	}
	if (!B)
	{
		return;
	}
	const float F = B->GetHealthFraction();
	BossGhost.Tick(F, Dt);
	State.bBoss = true;
	State.BossHealth = F;
	State.BossGhost = BossGhost.Value;
	State.bBossEnraged = B->bEnraged;
	State.BossSince = Clock - BossFoundAt;
}

void ASaudHUD::GatherStreet(FHudState& State, float Dt)
{
	APlayerController* PC = GetOwningPlayerController();
	if (!PC)
	{
		return;
	}
	for (TActorIterator<AEnemyFighter> It(GetWorld()); It; ++It)
	{
		AEnemyFighter* E = *It;
		if (E->IsWindingUpHeavy() && State.NumWarn < MaxWarnRings)   // bosses too
		{
			AddWarnRing(State, PC, E);
		}
		if (E->bIsBoss)
		{
			continue;
		}
		FEnemyMark& M = Marks.FindOrAdd(E);
		const float H = E->GetHealth();
		M.Since = (M.LastHealth >= 0.f && H < M.LastHealth) ? 0.f : M.Since + Dt;
		M.LastHealth = H;
		M.Ghost.Tick(E->GetHealthFraction(), Dt);
		if (!E->IsAlive() || M.Since > EnemyBarSeconds || State.NumStreet >= MaxStreetBars)
		{
			continue;
		}
		FVector2D S;
		const FVector Over = E->GetActorLocation() + FVector(0.f, 0.f, 115.f);
		if (!PC->ProjectWorldLocationToScreen(Over, S, true))
		{
			continue;
		}
		State.Street[State.NumStreet++] = {static_cast<float>(S.X), static_cast<float>(S.Y),
		                                   E->GetHealthFraction(), M.Ghost.Value};
	}
	// Forget the ones that have gone.
	for (auto It = Marks.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
}

void ASaudHUD::AddWarnRing(FHudState& State, APlayerController* PC, const AEnemyFighter* E) const
{
	// The browser's circle (SaudHud::WarnRadiusCm), grown with the man.
	const float Size = SaudMark::ScaleOf(E->GetMesh());
	const UCapsuleComponent* Capsule = E->GetCapsuleComponent();
	const float Half = Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 88.f;
	const FVector Centre = E->GetActorLocation() + FVector(0.f, 0.f, WarnCentreCm * Size - Half);
	FVector2D Mid, Top;
	if (PC->ProjectWorldLocationToScreen(Centre, Mid, true)
		&& PC->ProjectWorldLocationToScreen(Centre + FVector(0.f, 0.f, WarnRadiusCm * Size), Top, true))
	{
		State.Warn[State.NumWarn++] = {static_cast<float>(Mid.X), static_cast<float>(Mid.Y),
		                               static_cast<float>(FVector2D::Distance(Mid, Top))};
	}
}

/* -------------------------------------------------------------- drawing */

void ASaudHUD::Emit()
{
	int32 Done = 0;
	for (int32 i = 0; i < List.NumTexts; ++i)
	{
		const FHudText& T = List.Texts[i];
		Flush(Done, T.TrisBefore);
		Done = T.TrisBefore;
		switch (T.Slot)
		{
		case EHudText::Name:
			Text(T, TEXT("SAUD"));
			break;
		case EHudText::Ready:
			Text(T, TEXT("READY"));
			break;
		case EHudText::Mana:
			Text(T, TEXT("MP"));
			break;
		case EHudText::Count:
			// rastered at its rest size; only the punch scales it, or every
			// frame of the punch would be a new size in the font's cache
			DrawText(T.At, T.Height, T.Colour, T.Stroke, T.bCentre, FString::FromInt(T.Value),
			         FPage::For(Canvas->ClipX, Canvas->ClipY).Px(ComboText) * ComboRest * (T.Value > 99 ? ComboThree : 1.f));
			break;
		case EHudText::Kits:
			Text(T, FString::FromInt(T.Value));
			break;
		case EHudText::BossName:
			if (const AEnemyFighter* B = Boss.Get())
			{
				Text(T, B->DisplayName.ToString().ToUpper());
			}
			break;
		case EHudText::Title:
			// a System window's heading (SaudHud::ETitle)
			Text(T, T.Value == static_cast<int>(SaudHud::ETitle::Status) ? TEXT("STATUS")
			      : T.Value == static_cast<int>(SaudHud::ETitle::Combo) ? TEXT("COMBO") : TEXT("WARNING"));
			break;
		}
	}
	Flush(Done, List.NumTris);
}

namespace
{
	/** One triangle item for a run of either list's triangles (the HUD's
	    FHudTri and the menu's FMenuTri both carry V[3] of a point and a
	    colour), each vertex its own colour and alpha. */
	template <typename TTri>
	void DrawTris(UCanvas* Canvas, const TTri* Tris, int32 From, int32 To)
	{
		if (!Canvas || To <= From)
		{
			return;
		}
		TArray<FCanvasUVTri> Batch;
		Batch.Reserve(To - From);
		for (int32 i = From; i < To; ++i)
		{
			const TTri& T = Tris[i];
			FCanvasUVTri U;
			U.V0_Pos = FVector2D(T.V[0].P.X, T.V[0].P.Y);
			U.V1_Pos = FVector2D(T.V[1].P.X, T.V[1].P.Y);
			U.V2_Pos = FVector2D(T.V[2].P.X, T.V[2].P.Y);
			U.V0_Color = FLinearColor(T.V[0].C.R, T.V[0].C.G, T.V[0].C.B, T.V[0].C.A);
			U.V1_Color = FLinearColor(T.V[1].C.R, T.V[1].C.G, T.V[1].C.B, T.V[1].C.A);
			U.V2_Color = FLinearColor(T.V[2].C.R, T.V[2].C.G, T.V[2].C.B, T.V[2].C.A);
			Batch.Add(U);
		}
		FCanvasTriangleItem Item(Batch, GWhiteTexture);
		Item.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Item);
	}
}

void ASaudHUD::Flush(int32 From, int32 To)
{
	DrawTris(Canvas, List.Tris, From, To);
}

void ASaudHUD::Text(const FHudText& T, const FString& S)
{
	DrawText(T.At, T.Height, T.Colour, T.Stroke, T.bCentre, S);
}

void ASaudHUD::EmitSystem()
{
	int32 Done = 0;
	for (int32 i = 0; i < SysList.NumTexts; ++i)
	{
		const SaudSystem::FSysText& T = SysList.Texts[i];
		DrawTris(Canvas, SysList.Shapes.Tris, Done, T.TrisBefore);
		Done = T.TrisBefore;
		DrawTextAligned(T.At, T.Height, T.Colour, T.Stroke, T.Align, FString(UTF8_TO_TCHAR(T.S)));
	}
	DrawTris(Canvas, SysList.Shapes.Tris, Done, SysList.Shapes.NumTris);
}

void ASaudHUD::DrawText(const FPoint& At, float Height, const FRgba& TextColour, float Stroke, bool bCentre,
                        const FString& S, float RasterHeight)
{
	DrawTextAligned(At, Height, TextColour, Stroke, bCentre ? SaudSystem::EAlign::Centre : SaudSystem::EAlign::Left, S, RasterHeight);
}

void ASaudHUD::DrawTextAligned(const FPoint& At, float Height, const FRgba& TextColour, float Stroke,
                               SaudSystem::EAlign Align, const FString& S, float RasterHeight)
{
	UFont* Font = GEngine ? GEngine->GetLargeFont() : nullptr;
	if (!Font || S.IsEmpty() || Height <= 0.f)
	{
		return;
	}
	// The letters are made at the size they are drawn (2026-12-22). The large
	// font is a small one -- 10 points unless a project names another -- and
	// every text was that raster stretched up, soft at any resolution.
	const TSharedPtr<FSlateFontMeasure> Measure = FEngineFontServices::Get().GetFontMeasure();
	if (!Measure.IsValid())
	{
		return;
	}
	FSlateFontInfo Info = Font->GetLegacySlateFontInfo();   // the same face
	Info.Size = 75.f;                                       // a 100 px em
	const float LinePer100 = static_cast<float>(Measure->GetMaxCharacterHeight(Info, 1.f));
	const float Raster = RasterHeight > 0.f ? RasterHeight : Height;
	Info.Size = SaudHud::FontPoints(Raster, LinePer100);
	const float Scale = FMath::Abs(Height / Raster - 1.f) < 0.01f ? 1.f : Height / Raster;
	float X = At.X;
	if (Align != SaudSystem::EAlign::Left)
	{
		const float W = static_cast<float>(Measure->Measure(S, Info, 1.f).X);
		X -= (Align == SaudSystem::EAlign::Centre ? 0.5f : 1.f) * W * Scale;
	}
	// The edge: the text eight times in the windows' deep plum (ink until
	// 2026-12-22), Stroke away round it,
	// then the fill over them -- heavy lettering that reads over the world,
	// a blood splat or an impact frame alike.
	static const FVector2D Round[8] = {{1.f, 0.f}, {-1.f, 0.f}, {0.f, 1.f}, {0.f, -1.f},
	                                   {0.7071f, 0.7071f}, {-0.7071f, 0.7071f}, {0.7071f, -0.7071f},
	                                   {-0.7071f, -0.7071f}};
	// Full edge under any text at half its opacity or more -- every text at
	// rest (the dim ones are 0.55); under a text fading in (the menu's
	// entrance, SaudMenu, 2026-10-02) the edge fades with it from there, so
	// no outline stands alone before its letters.
	const FLinearColor EdgeC(Colour::Panel.R, Colour::Panel.G, Colour::Panel.B, FMath::Min(1.f, 2.f * TextColour.A));
	const FText Line = FText::FromString(S);
	// On whole pixels: a letter drawn 1:1 half a pixel off is blurred again.
	const FVector2D Pos(FMath::RoundToFloat(X), FMath::RoundToFloat(At.Y));
	// (none under a word with no stroke: a dark word on its own solid block)
	for (int32 i = 0; Stroke > 0.f && i < 8; ++i)
	{
		const FVector2D& D = Round[i];
		const FVector2D Off(FMath::RoundToFloat(static_cast<float>(D.X) * Stroke),
		                    FMath::RoundToFloat(static_cast<float>(D.Y) * Stroke));
		FCanvasTextItem StrokeItem(Pos + Off, Line, Info, EdgeC);
		StrokeItem.Scale = FVector2D(Scale, Scale);
		Canvas->DrawItem(StrokeItem);
	}
	FCanvasTextItem Fill(Pos, Line, Info,
	                     FLinearColor(TextColour.R, TextColour.G, TextColour.B, TextColour.A));
	Fill.Scale = FVector2D(Scale, Scale);
	Canvas->DrawItem(Fill);
}

/* ------------------------------------------------------------- the menu */

void ASaudHUD::EmitMenu()
{
	int32 Done = 0;
	for (int32 i = 0; i < MenuList.NumTexts; ++i)
	{
		const SaudMenu::FMenuText& T = MenuList.Texts[i];
		FlushMenu(Done, T.TrisBefore);
		Done = T.TrisBefore;
		DrawText(T.At, T.Height, T.Colour, T.Stroke, T.bCentre, MenuString(T));
	}
	FlushMenu(Done, MenuList.NumTris);
}

void ASaudHUD::FlushMenu(int32 From, int32 To)
{
	DrawTris(Canvas, MenuList.Tris, From, To);
}

FString ASaudHUD::MenuString(const SaudMenu::FMenuText& T)
{
	using SaudMenu::EMenuText;
	// The slots the menu spells itself (the STATUS and TRAINING screens,
	// the confirm's words; SaudMenu::Spell, held by the harness).
	if (SaudMenu::SpellsItself(T.Slot, T.Value))
	{
		return FString(UTF8_TO_TCHAR(SaudMenu::Spell(T.Slot, T.Value, T.Aux).S));
	}
	const bool bOn = T.Value != 0;
	switch (T.Slot)
	{
	case EMenuText::Saud: return TEXT("SAUD");
	case EMenuText::Subtitle: return TEXT("KUWAIT FIGHTER");
	case EMenuText::Paused: return TEXT("PAUSED");
	case EMenuText::SettingsHead: return TEXT("SETTINGS");
	case EMenuText::Continue: return TEXT("CONTINUE");
	case EMenuText::Fight: return TEXT("FIGHT");
	case EMenuText::Controls: return TEXT("CONTROLS");
	case EMenuText::Settings: return TEXT("SETTINGS");
	case EMenuText::Quit: return TEXT("QUIT");
	case EMenuText::Resume: return TEXT("RESUME");
	case EMenuText::QuitToTitle: return TEXT("QUIT TO TITLE");
	case EMenuText::Difficulty:
		return T.Value == 0 ? TEXT("DIFFICULTY  ROOKIE")
		     : (T.Value == 1 ? TEXT("DIFFICULTY  PRO") : TEXT("DIFFICULTY  CHAMPION"));
	// a level: OFF at 0, else its number (the meter beside it shows it too)
	case EMenuText::Sound: return bOn ? FString::Printf(TEXT("SOUND  %d"), T.Value) : FString(TEXT("SOUND  OFF"));
	case EMenuText::Music: return bOn ? FString::Printf(TEXT("MUSIC  %d"), T.Value) : FString(TEXT("MUSIC  OFF"));
	case EMenuText::Vibration: return bOn ? TEXT("VIBRATION  ON") : TEXT("VIBRATION  OFF");
	case EMenuText::Back: return TEXT("BACK");
	case EMenuText::PromptSelect: return TEXT("SELECT");
	case EMenuText::PromptBack: return TEXT("BACK");
	case EMenuText::PromptAdjust: return TEXT("ADJUST");
	case EMenuText::PromptFlip: return bOn ? TEXT("SHOW PS5") : TEXT("SHOW XBOX");
	case EMenuText::KeySelect: return TEXT("ENTER  SELECT");
	case EMenuText::KeyBack: return TEXT("ESC  BACK");
	case EMenuText::KeyAdjust: return TEXT("ARROWS  ADJUST");
	case EMenuText::KeyFlip: return bOn ? TEXT("TAB  SHOW PS5") : TEXT("TAB  SHOW XBOX");
	case EMenuText::NewGame: return TEXT("NEW GAME");
	case EMenuText::AskHead: return bOn ? TEXT("NEW GAME?") : TEXT("QUIT?");
	case EMenuText::ConfirmNo: return bOn ? TEXT("NO, KEEP MY SAVE") : TEXT("NO, STAY");
	case EMenuText::ConfirmYes: return bOn ? TEXT("YES, START OVER") : TEXT("YES, QUIT");
	case EMenuText::StageTag: return FString::Printf(TEXT("STAGE %d/%d"), T.Value, T.Aux);
	case EMenuText::PromptQuit: return TEXT("QUIT");
	case EMenuText::KeyQuit: return TEXT("ESC  QUIT");
	case EMenuText::Hint:
		return FString(UTF8_TO_TCHAR(SaudMenu::HintString(static_cast<SaudMenu::EHint>(T.Value))));
	case EMenuText::ControlsText:
		// SaudControls' own table: Value is its slot, Aux its value.
		return FString(SaudControls::ControlsText(static_cast<SaudControls::EControlsText>(T.Value), T.Aux));
	default:
		return FString();
	}
}
