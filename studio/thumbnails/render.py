import os
from pathlib import Path

from PIL import ImageDraw, ImageFont
from studio.core import ErrorCode, StudioError
from .layouts import compose


class TextTooLong(StudioError):
    pass


def font_at(size, font_path):
    if font_path:
        fonts = [font_path]
    elif os.name == "nt":
        folder = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        fonts = [folder / name for name in ("arialbd.ttf", "segoeuib.ttf", "calibrib.ttf")]
    else:
        fonts = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/Library/Fonts/Arial Bold.ttf", "DejaVuSans-Bold.ttf"]
    for path in fonts:
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            continue
    raise StudioError(ErrorCode.INVALID_INPUT, "Seleziona un font TrueType leggibile.")


def render(layout, sources, brief, refs, center, *, full=False, font_path=None):
    scale = 4 if full else 1
    image, box, color, warnings = compose(layout, sources, brief, refs, center, scale)
    if not brief.headline.strip():
        return image, warnings
    draw = ImageDraw.Draw(image)
    x, y, width, height = (v*scale for v in box)
    text = " ".join(brief.headline.split())
    if brief.emphasis == "strong":
        text = text.upper()
    # La stessa griglia tipografica è usata per anteprima ed esportazione.
    for size in range(112, 33, -2):
        test = font_at(size*4, font_path)
        lines = []
        for word in text.split():
            if lines and test.getlength(lines[-1]+" "+word) <= (box[2]-5)*4:
                lines[-1] += " "+word
            else:
                lines.append(word)
        label = "\n".join(lines)
        if len(lines) > 4:
            continue
        font = font_at(size*scale, font_path)
        spacing = (size//5)*scale
        l, t, r, b = draw.multiline_textbbox((0, 0), label, font=font, spacing=spacing)
        if r-l > width or b-t > height:
            continue
        top = y+(height-(b-t))//2
        if layout == "A":
            draw.rectangle((x, top-24*scale, x+82*scale, top-16*scale), color)
        fill = "#081120" if layout == "C" else color
        draw.multiline_text((x-l, top-t), label, font=font, spacing=spacing, fill=fill)
        return image, warnings
    raise TextTooLong(ErrorCode.INVALID_INPUT, "Accorcia il testo per una miniatura leggibile.")
