#pragma once

/**
 * What a point of the HUD looks like on the screen (2026-12-23): the shapes
 * the draw list put there, the see-through ones over the picture -- so a
 * word is held to what is really behind it, not to the colour its panel is
 * given. Until that day a heading was held to the panel's own plum and
 * passed at 5.3:1, while on a day's sky, through a panel 78 % there and a
 * strip tinted the heading's own cerise, it was 1.1:1.
 *
 * The picture is black and it is white: every level's frame is between the
 * two. It is mixed both ways a canvas may mix it, in linear light and in the
 * display's codes; which of them the game's does has not been measured.
 *
 * For tests/anime.cpp (the HUD) and tests/system.cpp (the System's windows).
 */
#include "../../Source/SaudFighter/Combat/SaudAnime.h"

#include <cmath>

namespace Behind
{
    using namespace SaudHud;

    /** WCAG 2.1's relative luminance of a linear colour. */
    inline float Luminance(const FRgba& C) { return 0.2126f * C.R + 0.7152f * C.G + 0.0722f * C.B; }

    /** The shapes that touch a box of the screen, in the order drawn. */
    struct FLook
    {
        const FHudTri* Tris[MaxTris];
        int Num = 0;

        FLook(const FDrawList& L, const FRect& Box)
        {
            for (int t = 0; t < L.NumTris; ++t)
            {
                float X0 = 1e9f, Y0 = 1e9f, X1 = -1e9f, Y1 = -1e9f;
                for (const FHudVert& V : L.Tris[t].V)
                {
                    X0 = std::fmin(X0, V.P.X); X1 = std::fmax(X1, V.P.X); Y0 = std::fmin(Y0, V.P.Y); Y1 = std::fmax(Y1, V.P.Y);
                }
                if (X0 < Box.X + Box.W && X1 > Box.X && Y0 < Box.Y + Box.H && Y1 > Box.Y) Tris[Num++] = &L.Tris[t];
            }
        }

        /** The linear colour at a point, over a picture of one grey: mixed in
            linear light at Gamma 1, in the display's codes at 2.2. A
            triangle's edge counts as inside it, so a panel's fan has no
            seams. */
        FRgba At(float X, float Y, float Picture, float Gamma) const
        {
            float Out[3] = {Picture, Picture, Picture};   // 0 and 1 are themselves in either
            for (int t = 0; t < Num; ++t)
            {
                const FHudVert& A = Tris[t]->V[0]; const FHudVert& B = Tris[t]->V[1]; const FHudVert& C = Tris[t]->V[2];
                const float D = (B.P.X - A.P.X) * (C.P.Y - A.P.Y) - (B.P.Y - A.P.Y) * (C.P.X - A.P.X);
                const float La = ((B.P.X - X) * (C.P.Y - Y) - (B.P.Y - Y) * (C.P.X - X)) / D;
                const float Lb = ((C.P.X - X) * (A.P.Y - Y) - (C.P.Y - Y) * (A.P.X - X)) / D;
                const float Lc = 1.f - La - Lb;
                if (std::fmin(La, std::fmin(Lb, Lc)) < -1e-4f) continue;
                const float Alpha = La * A.C.A + Lb * B.C.A + Lc * C.C.A;
                const float In[3] = {La * A.C.R + Lb * B.C.R + Lc * C.C.R, La * A.C.G + Lb * B.C.G + Lc * C.C.G, La * A.C.B + Lb * B.C.B + Lc * C.C.B};
                for (int c = 0; c < 3; ++c) Out[c] += (std::pow(In[c], 1.f / Gamma) - Out[c]) * Alpha;
            }
            return {std::pow(Out[0], Gamma), std::pow(Out[1], Gamma), std::pow(Out[2], Gamma), 1.f};
        }
    };

    /** The least contrast (WCAG 2.1) a word in Ink has with anything in its
        line's box, looked at every Step px, over black and over white, mixed
        both ways: a bar or a line crossing the box counts as the panel does. */
    inline float Least(const FDrawList& L, const FRgba& Ink, const FRect& Box, float Step)
    {
        const FLook Look(L, Box);
        const float Word = Luminance(Ink);
        float Worst = 1e9f;
        for (float Y = Box.Y + 0.5f * Step; Y < Box.Y + Box.H; Y += Step)
            for (float X = Box.X + 0.5f * Step; X < Box.X + Box.W; X += Step)
                for (float Picture : {0.f, 1.f})
                    for (float Gamma : {1.f, 2.2f})
                    {
                        const float Back = Luminance(Look.At(X, Y, Picture, Gamma));
                        Worst = std::fmin(Worst, (std::fmax(Word, Back) + 0.05f) / (std::fmin(Word, Back) + 0.05f));
                    }
        return Worst;
    }

    /** A linear colour as an eye has it: L*, a* and b* (CIE 1976, D65). */
    struct FLab
    {
        float L, A, B;

        explicit FLab(const FRgba& C)
        {
            const auto F = [](float V) { return V > 0.008856f ? std::cbrt(V) : 7.787f * V + 16.f / 116.f; };
            const float X = F((0.4124f * C.R + 0.3576f * C.G + 0.1805f * C.B) / 0.9505f), Y = F(Luminance(C));
            const float Z = F((0.0193f * C.R + 0.1192f * C.G + 0.9505f * C.B) / 1.0888f);
            L = 116.f * Y - 16.f; A = 500.f * (X - Y); B = 200.f * (Y - Z);
        }
    };

    /** How hard a box pulls the eye off its panel: how unlike the plum it
        looks, all of it together -- what is found first, near or far. Light
        alone would not do: red has little of it, and is seen first. */
    inline float Pull(const FDrawList& L, const FRect& Box)
    {
        const FLook Look(L, Box);
        const FLab Panel(Colour::Panel);
        float Sum = 0.f;
        for (float Y = Box.Y + 0.5f; Y < Box.Y + Box.H; Y += 1.f)
            for (float X = Box.X + 0.5f; X < Box.X + Box.W; X += 1.f)
            {
                const FLab C(Look.At(X, Y, 0.f, 1.f));
                Sum += std::sqrt((C.L - Panel.L) * (C.L - Panel.L) + (C.A - Panel.A) * (C.A - Panel.A) + (C.B - Panel.B) * (C.B - Panel.B));
            }
        return Sum;
    }
}
