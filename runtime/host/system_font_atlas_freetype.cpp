// FreeType/fontconfig implementation of the system font atlas (non-Windows).
// Like the GDI version, it rasterizes an installed system UI font; no font file
// is copied or distributed with MojoRecomp.
#include "system_font_atlas.h"

#include <fontconfig/fontconfig.h>
#include <ft2build.h>
#include FT_FREETYPE_H

#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <string>

namespace mojorecomp::host {
namespace {

std::string FindSystemUiFont()
{
    if (const char* overridePath = std::getenv("MOJORECOMP_OVERLAY_FONT"))
        if (*overridePath)
            return overridePath;

    std::string path;
    if (!FcInit())
        return path;
    FcPattern* pattern = FcNameParse(reinterpret_cast<const FcChar8*>("sans-serif:weight=semibold"));
    if (!pattern)
        return path;
    FcConfigSubstitute(nullptr, pattern, FcMatchPattern);
    FcDefaultSubstitute(pattern);
    FcResult result = FcResultNoMatch;
    FcPattern* match = FcFontMatch(nullptr, pattern, &result);
    if (match)
    {
        FcChar8* file = nullptr;
        if (FcPatternGetString(match, FC_FILE, 0, &file) == FcResultMatch && file)
            path = reinterpret_cast<const char*>(file);
        FcPatternDestroy(match);
    }
    FcPatternDestroy(pattern);
    return path;
}

} // namespace

bool BuildSystemFontAtlas(uint32_t atlasWidth, uint32_t atlasHeight,
                          uint32_t firstGlyph, uint32_t glyphCount,
                          uint32_t columns, uint32_t cellSize,
                          int fontHeight, SystemFontAtlas& atlas) noexcept
{
    atlas = {};
    if (!atlasWidth || !atlasHeight || !glyphCount || !columns || cellSize < 8u)
        return false;

    const std::string fontPath = FindSystemUiFont();
    if (fontPath.empty())
        return false;

    FT_Library library = nullptr;
    if (FT_Init_FreeType(&library) != 0)
        return false;
    FT_Face face = nullptr;
    if (FT_New_Face(library, fontPath.c_str(), 0, &face) != 0)
    {
        FT_Done_FreeType(library);
        return false;
    }

    // GDI's negative height selects the character (em) height in pixels.
    const unsigned pixelHeight = static_cast<unsigned>(std::abs(fontHeight));
    FT_Set_Pixel_Sizes(face, 0, pixelHeight ? pixelHeight : 16u);

    atlas.alpha.assign(size_t(atlasWidth) * atlasHeight, 0);
    atlas.advances.resize(glyphCount);

    const int ascender = static_cast<int>(face->size->metrics.ascender >> 6);
    const int lineHeight = static_cast<int>(face->size->metrics.height >> 6);
    const int textY = std::max(0, (int(cellSize) - lineHeight) / 2);

    for (uint32_t i = 0; i < glyphCount; ++i)
    {
        const uint32_t ch = firstGlyph + i;
        const uint32_t cellX = (i % columns) * cellSize;
        const uint32_t cellY = (i / columns) * cellSize;

        if (FT_Load_Char(face, ch, FT_LOAD_RENDER) != 0)
        {
            atlas.advances[i] = 10.0f;
            continue;
        }
        const FT_GlyphSlot glyph = face->glyph;
        const int advance = static_cast<int>(glyph->advance.x >> 6);
        atlas.advances[i] = float(std::clamp(advance, 4, int(cellSize) - 4));
        if (ch == ' ')
            continue;

        const FT_Bitmap& bitmap = glyph->bitmap;
        const int originX = int(cellX) + 2 + glyph->bitmap_left;
        const int originY = int(cellY) + textY + ascender - glyph->bitmap_top;
        for (unsigned row = 0; row < bitmap.rows; ++row)
        {
            const int y = originY + int(row);
            if (y < int(cellY) || y >= int(cellY + cellSize) || y >= int(atlasHeight))
                continue;
            for (unsigned col = 0; col < bitmap.width; ++col)
            {
                const int x = originX + int(col);
                if (x < int(cellX) || x >= int(cellX + cellSize) || x >= int(atlasWidth))
                    continue;
                const uint8_t value = bitmap.buffer[row * bitmap.pitch + col];
                uint8_t& dst = atlas.alpha[size_t(y) * atlasWidth + size_t(x)];
                dst = std::max(dst, value);
            }
        }
    }

    FT_Done_Face(face);
    FT_Done_FreeType(library);
    return true;
}

} // namespace mojorecomp::host
