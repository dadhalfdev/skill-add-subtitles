"""CSS for karaoke-style burned-in captions."""
from __future__ import annotations

import re
from pathlib import Path

FONT_FAMILIES = {
    "montserrat": ("Montserrat", "'Montserrat', 'Liberation Sans', sans-serif"),
    "poppins": ("Poppins", "'Poppins', 'Liberation Sans', sans-serif"),
    "oswald": ("Oswald", "'Oswald', 'Liberation Sans', sans-serif"),
    "inter": ("Inter", "'Inter', 'Liberation Sans', sans-serif"),
    "roboto": ("Roboto", "'Roboto', 'Liberation Sans', sans-serif"),
    "rubik": ("Rubik", "'Rubik', 'Liberation Sans', sans-serif"),
    "nunito": ("Nunito", "'Nunito', 'Liberation Sans', sans-serif"),
    "anton": ("Anton", "'Anton', Impact, 'Liberation Sans', sans-serif"),
    "bebas_neue": ("Bebas Neue", "'Bebas Neue', Impact, 'Liberation Sans', sans-serif"),
    "archivo_black": ("Archivo Black", "'Archivo Black', Impact, 'Liberation Sans', sans-serif"),
    "raleway": ("Raleway", "'Raleway', 'Liberation Sans', sans-serif"),
    "lato": ("Lato", "'Lato', 'Liberation Sans', sans-serif"),
    "work_sans": ("Work Sans", "'Work Sans', 'Liberation Sans', sans-serif"),
    "dm_sans": ("DM Sans", "'DM Sans', 'Liberation Sans', sans-serif"),
    "outfit": ("Outfit", "'Outfit', 'Liberation Sans', sans-serif"),
    "kanit": ("Kanit", "'Kanit', 'Liberation Sans', sans-serif"),
    "teko": ("Teko", "'Teko', Impact, 'Liberation Sans', sans-serif"),
    "russo_one": ("Russo One", "'Russo One', Impact, 'Liberation Sans', sans-serif"),
    "righteous": ("Righteous", "'Righteous', Impact, 'Liberation Sans', sans-serif"),
    "barlow_condensed": ("Barlow Condensed", "'Barlow Condensed', Impact, 'Liberation Sans', sans-serif"),
}

FONT_FILES = {
    "Montserrat": ("Montserrat-Bold.ttf",),
    "Poppins": ("Poppins-Bold.ttf",),
    "Oswald": ("Oswald-Bold.ttf",),
    "Inter": ("Inter-Bold.ttf", "Inter-Bold.otf"),
    "Roboto": ("Roboto-Bold.ttf",),
    "Rubik": ("Rubik-Bold.ttf",),
    "Nunito": ("Nunito-Bold.ttf",),
    "Anton": ("Anton-Regular.ttf",),
    "Bebas Neue": ("BebasNeue-Regular.ttf",),
    "Archivo Black": ("ArchivoBlack-Regular.ttf",),
    "Raleway": ("Raleway-Bold.ttf",),
    "Lato": ("Lato-Bold.ttf",),
    "Work Sans": ("WorkSans-Bold.ttf",),
    "DM Sans": ("DMSans-Bold.ttf",),
    "Outfit": ("Outfit-Bold.ttf",),
    "Kanit": ("Kanit-Bold.ttf",),
    "Teko": ("Teko-Bold.ttf",),
    "Russo One": ("RussoOne-Regular.ttf",),
    "Righteous": ("Righteous-Regular.ttf",),
    "Barlow Condensed": ("BarlowCondensed-Bold.ttf",),
}

# SIL OFL / Apache fonts used by the matching Apify actor.
FONT_DOWNLOAD_URLS = {
    "Montserrat-Bold.ttf": "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Bold.ttf",
    "Poppins-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Bold.ttf",
    "Oswald-Bold.ttf": "https://github.com/googlefonts/OswaldFont/raw/main/fonts/ttf/Oswald-Bold.ttf",
    "Inter-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/inter@latest/latin-700-normal.ttf",
    "Roboto-Bold.ttf": "https://github.com/googlefonts/roboto/raw/main/src/hinted/Roboto-Bold.ttf",
    "Rubik-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/rubik@latest/latin-700-normal.ttf",
    "Nunito-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/nunito@latest/latin-700-normal.ttf",
    "Anton-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf",
    "BebasNeue-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/bebasneue/BebasNeue-Regular.ttf",
    "ArchivoBlack-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/archivoblack/ArchivoBlack-Regular.ttf",
    "Raleway-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/raleway@latest/latin-700-normal.ttf",
    "Lato-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/lato@latest/latin-700-normal.ttf",
    "WorkSans-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/work-sans@latest/latin-700-normal.ttf",
    "DMSans-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/dm-sans@latest/latin-700-normal.ttf",
    "Outfit-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/outfit@latest/latin-700-normal.ttf",
    "Kanit-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/kanit@latest/latin-700-normal.ttf",
    "Teko-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/teko@latest/latin-700-normal.ttf",
    "RussoOne-Regular.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/russo-one@latest/latin-400-normal.ttf",
    "Righteous-Regular.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/righteous@latest/latin-400-normal.ttf",
    "BarlowCondensed-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/barlow-condensed@latest/latin-700-normal.ttf",
}

LOCAL_FONTS_DIR = Path(__file__).resolve().parent / "fonts"

FONT_DIRS = (
    LOCAL_FONTS_DIR,
    Path("/usr/local/share/fonts/caption-fonts"),
)

HEX_COLOR = re.compile(r"^#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})$")

NAMED_COLORS = {
    "black": "#000000",
    "white": "#FFFFFF",
    "red": "#FF0000",
    "orange": "#FFA500",
    "yellow": "#FFFF00",
    "green": "#008000",
    "blue": "#0000FF",
    "purple": "#800080",
    "pink": "#FFC0CB",
    "cyan": "#00FFFF",
    "magenta": "#FF00FF",
    "gray": "#808080",
    "grey": "#808080",
    "navy": "#000080",
    "teal": "#008080",
    "lime": "#00FF00",
    "maroon": "#800000",
    "olive": "#808000",
    "silver": "#C0C0C0",
    "gold": "#FFD700",
    "brown": "#A52A2A",
    "coral": "#FF7F50",
    "crimson": "#DC143C",
    "indigo": "#4B0082",
    "turquoise": "#40E0D0",
    "violet": "#EE82EE",
    "aqua": "#00FFFF",
    "fuchsia": "#FF00FF",
    "darkblue": "#00008B",
    "darkgreen": "#006400",
    "lightblue": "#ADD8E6",
    "hotpink": "#FF69B4",
}


def parse_color(value: str | None, fallback: str) -> str:
    """Accept #RGB, #RRGGBB, or a CSS color name."""
    raw = (value or "").strip()
    if not raw:
        return fallback

    named = NAMED_COLORS.get(raw.lower())
    if named:
        return named

    if HEX_COLOR.match(raw):
        if len(raw) == 4:
            return "#" + "".join(char * 2 for char in raw[1:]).upper()
        return raw.upper()

    return fallback


def _font_face_rules(family_name: str) -> str:
    filenames = FONT_FILES.get(family_name, ())
    for directory in FONT_DIRS:
        for filename in filenames:
            font_path = directory / filename
            if not font_path.exists():
                continue
            format_name = "opentype" if font_path.suffix.lower() == ".otf" else "truetype"
            return f"""
@font-face {{
    font-family: '{family_name}';
    src: url('file://{font_path}') format('{format_name}');
    font-weight: 700;
    font-style: normal;
}}
"""
    return ""


def _text_shadow(outline_color: str, thickness: int = 2) -> str:
    offsets = []
    for x in range(-thickness, thickness + 1):
        for y in range(-thickness, thickness + 1):
            if x == 0 and y == 0:
                continue
            offsets.append(f"{x}px {y}px 0 {outline_color}")
    return ",\n        ".join(offsets)


def build_subtitle_css(
    *,
    font_family: str = "montserrat",
    font_size: int = 40,
    text_color: str = "#FFFFFF",
    highlight_color: str = "#003399",
    outline_color: str = "#000000",
    uppercase: bool = True,
) -> str:
    """Build pycaps CSS from user-facing style options."""
    family_name, family_stack = FONT_FAMILIES.get(
        font_family, FONT_FAMILIES["montserrat"]
    )
    transform = "uppercase" if uppercase else "none"
    shadow = _text_shadow(outline_color)

    return f"""
{_font_face_rules(family_name)}
.word {{
    font-family: {family_stack};
    text-transform: {transform};
    font-weight: 700;
    font-size: {font_size}px;
    color: {text_color};
    padding: 3px 4px;
    text-shadow:
        {shadow};
}}

.word-being-narrated {{
    background-color: {highlight_color};
    border-radius: 6px;
    padding: 3px 6px;
}}
"""
