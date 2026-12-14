"""Composizioni su griglia logica 960 × 540."""
from PIL import Image, ImageDraw, ImageOps

COLORS = {"yellow": "#ffda37", "green": "#72ef9c", "orange": "#ff9954",
          "cyan": "#5feaff", "red": "#ff6661", "white": "#ffffff"}


def accent(brief, refs):
    if brief.color != "auto":
        return COLORS[brief.color]
    if not refs:
        return "#ffda37"
    r, g, b = max(refs, key=lambda ref: ref.contrast).accent
    return tuple(round(105 + .58 * c) for c in (r, g, b))


def compose(layout, sources, brief, refs, center, scale):
    color = accent(brief, refs)
    left = brief.position == "left"
    canvas = Image.new("RGB", (960*scale, 540*scale), "#0b1322")
    draw = ImageDraw.Draw(canvas)
    warnings = []

    def rect(box, fill):
        draw.rectangle(tuple(v*scale for v in box), fill)

    def paste(image, box):
        x, y, w, h = box
        if w*4 > image.width or h*4 > image.height:
            warnings.append("Ingrandimento in 4K. Controlla i dettagli o scegli una sorgente più grande.")
        part = ImageOps.fit(image, (w*scale, h*scale), Image.Resampling.LANCZOS, centering=center)
        canvas.paste(part, (x*scale, y*scale))

    if layout == "A":
        paste(sources[0], (0, 0, 960, 540))
        if brief.headline:
            mask = Image.new("L", (960, 1))
            mask.putdata([round(242 * min(1, max(0, (780-x)/430))) for x in range(960)])
            mask = mask.resize(canvas.size)
            canvas.paste("#060f20", (0, 0, *canvas.size), mask if left else ImageOps.mirror(mask))
        x = 52 if left else 488
        box = (x, 95, 420, 345)
    elif layout == "B":
        h = 330 if brief.headline else 540
        paste(sources[0], (0, 0, 476, h))
        paste(sources[1], (484, 0, 476, h))
        rect((476, 0, 484, h), color)
        if brief.headline:
            rect((0, h, 960, h+6), color)
        box = (48 if left else 124, 350, 736, 132)
    else:
        rect((0, 0, 960, 540), color)
        x = 404 if left else 36
        if not brief.headline:
            x = 40
        w = 520 if brief.headline else 880
        rect((x+10, 52, x+w+10, 496), "#071425")
        paste(sources[0], (x, 42, w, 444))
        box = (40 if left else 592, 82, 328, 358)
    return canvas, box, color, list(dict.fromkeys(warnings))
