/**
 * The final mix, executed: a big hit has the music down by its own MusicDip
 * by its loudest moment (or as soon as 40 ms allows), holds it past that and
 * gives it back within a second; two together are the deeper of the two and
 * never the sum; the music is in the same place at any frame rate; only the
 * six big hits have a dip, and the bigger the hit the deeper; the limiter's
 * numbers are a limiter's; and the table, the row's struct and the subsystem
 * agree about the names.
 */
#include "../HarnessTypes.h"
#include "../../../Source/SaudFighter/Combat/SaudMix.h"

#include <cstdio>
#include <cmath>
#include <map>
#include <string>
#include <vector>

static int Fails = 0;
static void Check(bool Ok, const char* What)
{
    if (!Ok) { ++Fails; std::printf("  FAIL  %s\n", What); }
}
static bool Near(float A, float B, float Eps) { return std::fabs(A - B) <= Eps; }

static std::string Slurp(const char* Path)
{
    std::string S;
    if (FILE* F = std::fopen(Path, "rb"))
    {
        char Buf[4096]; size_t N;
        while ((N = std::fread(Buf, 1, sizeof Buf, F)) > 0) S.append(Buf, N);
        std::fclose(F);
    }
    return S;
}

static std::vector<std::string> Cells(const std::string& Line)
{
    std::vector<std::string> C; std::string Cur; bool Q = false;
    for (char Ch : Line)
    {
        if (Ch == '"') Q = !Q;
        else if (Ch == ',' && !Q) { C.push_back(Cur); Cur.clear(); }
        else Cur += Ch;
    }
    C.push_back(Cur);
    return C;
}

using Row = std::map<std::string, std::string>;
static std::vector<std::string> Columns;
static std::map<std::string, Row> Sounds()
{
    std::map<std::string, Row> Out;
    const std::string S = Slurp("Content/Data/DT_Sounds.csv");
    size_t At = 0; bool First = true;
    while (At < S.size())
    {
        size_t End = S.find('\n', At);
        if (End == std::string::npos) End = S.size();
        const std::vector<std::string> C = Cells(S.substr(At, End - At));
        At = End + 1;
        if (First) { Columns = C; First = false; continue; }
        Row R;
        for (size_t i = 0; i < C.size() && i < Columns.size(); ++i) R[Columns[i]] = C[i];
        Out[C[0]] = R;
    }
    return Out;
}
static float Number(const Row& R, const char* Key)
{
    const auto It = R.find(Key);
    return It == R.end() ? -1.f : std::strtof(It->second.c_str(), nullptr);
}

using namespace SaudMix;

static const char* BigHits[] = { "Hit_Heavy", "Weapon_Hit", "Hawk_Hit", "Hit_Knockdown", "KO", "Rage" };

static void Table()
{
    std::printf("TABLE  (DT_Sounds.csv)\n");
    const auto S = Sounds();
    Check(S.size() == 44, "44 rows read");
    // The engine fills a row by column name: one it does not know is dropped
    // with a warning, and the field keeps its default.
    const std::string H = Slurp("Source/SaudFighter/Game/SaudAudioSubsystem.h");
    const size_t From = H.find("struct FSoundCueDef"), To = H.find("\n};", From);
    Check(From != std::string::npos && To != std::string::npos, "FSoundCueDef found");
    const std::string Struct = From == std::string::npos ? "" : H.substr(From, To - From);
    bool Known = !Columns.empty() && Columns[0] == "Name";
    for (size_t i = 1; i < Columns.size(); ++i)
        Known = Known && (Struct.find(" " + Columns[i] + ";") != std::string::npos
                       || Struct.find(" " + Columns[i] + " =") != std::string::npos);
    Check(Known, "every column of the table is a field of FSoundCueDef");

    bool Only = true, Sane = true;
    for (const auto& It : S)
    {
        bool Big = false;
        for (const char* B : BigHits) Big = Big || It.first == B;
        const float D = Number(It.second, "MusicDip");
        Only = Only && (Big ? D > 0.f : D == 0.f);
        Sane = Sane && D <= DipMaxDb;
    }
    Check(Only, "the six big hits move the music and nothing else does");
    Check(Sane, "no dip is deeper than the most the game allows");
    auto Dip = [&S](const char* N) { const auto It = S.find(N); return It == S.end() ? -1.f : Number(It->second, "MusicDip"); };
    Check(Dip("Rage") > Dip("KO") && Dip("KO") > Dip("Hit_Knockdown") && Dip("Hit_Knockdown") > Dip("Hit_Heavy")
          && Dip("Hawk_Hit") > Dip("Hit_Heavy"),
          "the bigger the hit, the further the music steps back");
}

static void TheDip()
{
    std::printf("THE DIP\n");
    Check(Gain(0.f) == 1.f && Near(Gain(6.0206f), 0.5f, 1e-4f) && Near(Gain(20.f), 0.1f, 1e-4f),
          "6 dB down is half, 20 a tenth");

    const auto S = Sounds();
    bool Down = true, Held = true, Back = true;
    for (const char* B : BigHits)
    {
        const auto It = S.find(B);
        if (It == S.end()) { Check(false, "a big hit has a row"); continue; }
        const float Dip = Number(It->second, "MusicDip"), Lead = Number(It->second, "Lead");
        const float By = FMath::Max(Lead, 0.040f);
        FDip D;
        D.Hit(Dip, Lead);
        for (int i = 1; i <= 1000; ++i)
        {
            D.Tick(0.001f);
            const float T = 0.001f * static_cast<float>(i);
            if (T >= By + 0.001f && T <= Lead + 0.099f) { Held = Held && Near(D.Db, Dip, 0.01f); }
            if (Near(T, By + 0.001f, 1e-4f)) { Down = Down && Near(D.Db, Dip, 0.01f); }
        }
        Back = Back && D.Db == 0.f;
    }
    Check(Down, "the music is down by a hit's loudest moment, or in 40 ms");
    Check(Held, "and stays down a tenth of a second past it");
    Check(Back, "and is back within a second of every big hit");

    // A flurry: ten heavy hits, 120 ms apart.
    FDip F; float Deepest = 0.f;
    for (int i = 0; i < 600; ++i)
    {
        if (i % 12 == 0 && i < 120) F.Hit(3.f, 0.052f);
        F.Tick(0.01f);
        Deepest = FMath::Max(Deepest, F.Db);
    }
    Check(Near(Deepest, 3.f, 0.001f) && F.Db == 0.f, "ten heavy hits in a row hold the music 3 dB down, not thirty");
    // The finisher's knockout lands inside the finisher.
    FDip K; Deepest = 0.f;
    K.Hit(8.f, 0.150f); K.Tick(0.1f); K.Hit(6.f, 0.081f);
    for (int i = 0; i < 20; ++i) { K.Tick(0.01f); Deepest = FMath::Max(Deepest, K.Db); }
    Check(Near(Deepest, 8.f, 0.001f), "two hits at once are the deeper of the two");
    // A lighter one while the music is on its way back from a deep one.
    FDip L;
    L.Hit(8.f, 0.f); L.Tick(0.2f);
    const float Before = L.Db;
    L.Hit(3.f, 0.05f); L.Tick(0.01f);
    Check(L.Db < Before && Before - L.Db < 0.2f, "a lighter hit after a deep one does not make the music jump");

    // Frame rates: the same three hits, looked at every sixth of a second.
    std::vector<float> Seen[4]; const int Rates[4] = { 30, 60, 120, 144 };
    for (int r = 0; r < 4; ++r)
    {
        FDip D; const int Sixth = Rates[r] / 6;
        for (int i = 0; i < Sixth * 9; ++i)
        {
            if (i == 0) D.Hit(8.f, 0.150f);
            if (i == Sixth * 2) D.Hit(3.f, 0.052f);
            if (i == Sixth * 5) D.Hit(6.f, 0.081f);
            D.Tick(1.f / static_cast<float>(Rates[r]));
            if ((i + 1) % Sixth == 0) Seen[r].push_back(D.Db);
        }
    }
    bool Same = true;
    for (int r = 1; r < 4; ++r) for (size_t i = 0; i < Seen[0].size(); ++i) Same = Same && Near(Seen[r][i], Seen[0][i], 0.01f);
    Check(Same, "the music is in the same place at 30, 60, 120 and 144 frames a second");

    FDip N;
    N.Hit(0.f, 0.1f); N.Hit(-5.f, 0.1f); N.Tick(0.05f);
    Check(N.Db == 0.f && N.Hold == 0.f, "a cue with no dip leaves the music alone");
    N.Hit(80.f, 0.1f); N.Tick(0.1f);
    Check(N.Db <= 12.f, "a slip in the table cannot switch the music off");
    const float Was = N.Db; N.Tick(-1.f);
    Check(N.Db == Was, "time does not run backwards");
}

static void Limiter()
{
    std::printf("THE LIMITER\n");
    Check(LimitThresholdDb <= -1.f && LimitThresholdDb >= -3.f && LimitKneeDb == 0.f,
          "it holds the peaks just under full scale and does nothing below that");
    Check(LimitAttackMs <= 0.2f && LimitLookAheadMs >= 5.f * LimitAttackMs,
          "it has closed before the crack it is closing on arrives");
    Check(LimitReleaseMs >= 50.f && LimitReleaseMs <= 500.f, "it lets go within half a second and does not flutter");

    // The engine half, which nothing here can compile: it is at least given
    // these numbers and no others.
    const std::string C = Slurp("Source/SaudFighter/Game/SaudAudioSubsystem.cpp");
    bool Given = true;
    for (const char* Line : { "S.DynamicsProcessorType = ESubmixEffectDynamicsProcessorType::Limiter;",
                              "S.PeakMode        = ESubmixEffectDynamicsPeakMode::Peak;",
                              "S.LinkMode        = ESubmixEffectDynamicsChannelLinkMode::Peak;",
                              "S.ThresholdDb     = SaudMix::LimitThresholdDb;",
                              "S.KneeBandwidthDb = SaudMix::LimitKneeDb;",
                              "S.LookAheadMsec   = SaudMix::LimitLookAheadMs;",
                              "S.AttackTimeMsec  = SaudMix::LimitAttackMs;",
                              "S.ReleaseTimeMsec = SaudMix::LimitReleaseMs;",
                              "S.bAnalogMode     = false;" })
        Given = Given && C.find(Line) != std::string::npos;
    Check(Given, "the subsystem fits a peak limiter with these numbers");
    Check(C.find("Dip.Hit(Row.MusicDip * ProfileLevel(Row.Bus), Row.Lead);") != std::string::npos
          && C.find("* SaudMix::Gain(Dip.Db)") != std::string::npos,
          "and moves the music by the row's own dip");
    Check(Slurp("Source/SaudFighter/SaudFighter.Build.cs").find("\"AudioMixer\"") != std::string::npos,
          "the module that owns the limiter is linked");
    Check(Slurp("Config/DefaultEngine.ini").find("\nMonoChannelUpmixMethod=EqualPower\n") != std::string::npos,
          "a mono sound reaches the speakers at the level the volumes were set by");
}

int main()
{
    Table(); TheDip(); Limiter();
    std::printf(Fails ? "\n%d FAILED\n" : "\nall mix checks passed\n", Fails);
    return Fails ? 1 : 0;
}
