#pragma once

#include "CoreMinimal.h"
#include "Combat/SaudMix.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Engine/DataTable.h"
#include "SaudAudioSubsystem.generated.h"

class UAudioComponent;
class USoundBase;
class USubmixEffectDynamicsProcessorPreset;

/** Which slider a cue answers to. */
UENUM(BlueprintType)
enum class ESoundBus : uint8
{
	Effects,
	Interface,
	Music
};

/**
 * One row of DT_Sounds: a cue the game fires by name, and what plays for it.
 *
 * The game code never names an asset. It says `Audio->Play("Hit_Heavy",
 * this)` and this table decides what that is, at what volume, with how much
 * pitch drift. Recasting a sound is a table edit; the cue names are the
 * contract and they do not change.
 */
USTRUCT(BlueprintType)
struct FSoundCueDef : public FTableRowBase
{
	GENERATED_BODY()

	/** The asset to play. Soft, so a missing file logs once and the game
	    carries on rather than failing to load. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound")
	TSoftObjectPtr<USoundBase> Sound;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound")
	ESoundBus Bus = ESoundBus::Effects;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0", ClampMax = "2"))
	float Volume = 1.f;

	/** Random pitch each play, so ten jabs in a row are not the same jab.
	    1.0 / 1.0 plays it straight. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0.25", ClampMax = "4"))
	float PitchMin = 0.96f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0.25", ClampMax = "4"))
	float PitchMax = 1.04f;

	/** Play in the world at the caller's position (falls off with distance)
	    rather than flat in both ears. Fight sounds yes, UI no. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound")
	bool bSpatial = true;

	/** Seconds before the same cue may fire again. Stops a five-hit combo
	    from stacking five copies of the same crack into one distorted one. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0"))
	float Cooldown = 0.04f;

	/** Seconds from the start of the clip to its transient. A swing is
	    started this much before the blow lands, so the swish peaks on the
	    first active frame rather than on the button press. Measured from the
	    file, not guessed; re-measure it when a clip is recast. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0"))
	float Lead = 0.f;

	/** How many dB the music steps back when this plays (Combat/SaudMix.h).
	    The big hits have one; everything else is 0. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0", ClampMax = "9"))
	float MusicDip = 0.f;

	/** What the cue is for, and what the file should sound like. Read this
	    before recording or buying a replacement. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (MultiLine = true))
	FString Description;
};

/**
 * Plays the game's sounds by cue name.
 *
 * Everything that makes a noise -- a landed hook, a parry, a gate giving way,
 * a sealed exit refusing you -- asks for a cue by name and nothing else. The
 * table (DT_Sounds) maps names to assets, volumes and pitch drift, so the
 * sound of the game can be recast without a line of C++ changing, and a cue
 * whose asset is not there yet logs once and stays silent instead of failing.
 *
 * Three buses (effects, interface, music) each carry a volume from config;
 * the profile's bSound and bMusic switches gate them, and since 2026-10-02
 * its SoundVolume and MusicVolume levels (the settings screen's meters,
 * 0..10) scale them: effects and the interface by the sound level, the
 * music by the music level.
 *
 * Since 2026-12-22 it also finishes the mix (Combat/SaudMix.h): the music
 * steps back for a moment under a big hit, and one limiter on the master
 * submix keeps the whole of it from going over full scale.
 */
UCLASS(Config = Game)
class SAUDFIGHTER_API USaudAudioSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Anything in the world: hits, footsteps, gates. Positioned at Context. */
	UFUNCTION(BlueprintCallable, Category = "Audio", meta = (DefaultToSelf = "Context"))
	void Play(FName Cue, const AActor* Context);

	UFUNCTION(BlueprintCallable, Category = "Audio")
	void PlayAt(FName Cue, FVector Location);

	/** Flat in both ears, regardless of the row's bSpatial: menus, banners. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void PlayUI(FName Cue);

	/** The music: one Music_* row playing at a time, flat, kept as a
	    component so it can be stopped. The cue is remembered as WANTED, so
	    the profile's bMusic switch going on brings it back (RefreshMusic)
	    and going off stops it. Playing the cue already playing does
	    nothing; another one fades the old out over MusicFadeSeconds. It
	    plays through a pause (a 2D sound is a UI sound). Nothing in the
	    C++ started a Music_* cue until 2026-09-30: the title plays
	    Music_Menu and a fight Music_Stage. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void PlayMusic(FName Cue);

	/** Fades the music out and forgets what was wanted. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void StopMusic(float FadeSeconds = 0.5f);

	/** The wanted music against the bMusic switch now: on -> playing, off
	    -> stopped; and the music playing set to the music level now. The
	    settings screen's MUSIC level. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void RefreshMusic();

	UFUNCTION(BlueprintPure, Category = "Audio")
	FName GetWantedMusic() const { return WantedMusic; }

	/** How far into a cue's clip its transient sits, in seconds. Zero for a
	    cue with no row, so a missing sound never delays a swing. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	float GetLead(FName Cue);

	UFUNCTION(BlueprintCallable, Category = "Audio")
	void SetBusVolume(ESoundBus Bus, float Volume);

	UFUNCTION(BlueprintPure, Category = "Audio")
	float GetBusVolume(ESoundBus Bus) const;

	/** Whether the cue has a row in DT_Sounds that names an asset: a boss
	    theme without one falls back to Music_Boss rather than stopping the
	    music. */
	UFUNCTION(BlueprintPure, Category = "Audio")
	bool HasCue(FName Cue) const;

	/** Convenience for anything holding a world. */
	static USaudAudioSubsystem* Get(const UObject* WorldContext);

protected:
	/** DT_Sounds. Set in DefaultGame.ini; the subsystem is inert without it. */
	UPROPERTY(Config, EditAnywhere, Category = "Audio")
	TSoftObjectPtr<UDataTable> SoundTable;

	UPROPERTY(Config, EditAnywhere, Category = "Audio", meta = (ClampMin = "0", ClampMax = "1"))
	float EffectsVolume = 1.f;

	UPROPERTY(Config, EditAnywhere, Category = "Audio", meta = (ClampMin = "0", ClampMax = "1"))
	float InterfaceVolume = 0.9f;

	UPROPERTY(Config, EditAnywhere, Category = "Audio", meta = (ClampMin = "0", ClampMax = "1"))
	float MusicVolume = 0.8f;

private:
	const FSoundCueDef* Find(FName Cue);
	USoundBase* Resolve(FName Cue, const FSoundCueDef& Row);
	bool BusEnabled(ESoundBus Bus) const;
	/** The profile's level for a bus, 0..1: the music level for music, the
	    sound level for effects and the interface. */
	float ProfileLevel(ESoundBus Bus) const;
	void PlayResolved(FName Cue, const FSoundCueDef& Row, USoundBase* Sound,
		const FVector* Location);
	/** What a music row plays at now: its volume, the bus's, the profile's
	    level and the dip. */
	float MusicGain(const FSoundCueDef& Row) const;
	bool TickDip(float DeltaSeconds);
	/** The limiter on the master submix. Once, from the first sound: before
	    that there may be no world to reach the audio device through. */
	void FitLimiter(UWorld* World);

	UPROPERTY() TObjectPtr<UDataTable> Table;
	/** Resolved assets, so a soft pointer is loaded once per cue, not per hit. */
	UPROPERTY() TMap<FName, TObjectPtr<USoundBase>> Loaded;
	TSet<FName> Missing;			// logged once each
	/** Cooldowns, on FPlatformTime::Seconds -- real time, not the world's,
	    which a pause holds still (see PlayResolved). */
	TMap<FName, double> LastPlayed;

	/** The music playing, its cue, and the cue wanted whether or not the
	    bMusic switch lets it play. The component dies with its world (it
	    does not persist across a level transition), so it is checked with
	    IsValid before use. */
	UPROPERTY() TObjectPtr<UAudioComponent> Music;
	FName PlayingMusic;
	FName WantedMusic;
	static constexpr float MusicFadeSeconds = 0.5f;

	SaudMix::FDip Dip;
	FTSTicker::FDelegateHandle DipTicker;
	UPROPERTY() TObjectPtr<USubmixEffectDynamicsProcessorPreset> Limiter;
};
