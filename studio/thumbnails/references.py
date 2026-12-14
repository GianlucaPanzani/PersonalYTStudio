"""I riferimenti sono usati come palette salvo inserimento esplicito."""
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps, ImageStat
from studio.core import ErrorCode, StudioError


@dataclass
class Reference:
    image: Image.Image
    accent: tuple[int, int, int]
    contrast: float


def read_reference(data: bytes):
    try:
        if len(data) > 20_000_000:
            raise ValueError
        with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as source:
            if source.width * source.height > 24000000 or source.is_animated:
                raise ValueError
            oriented = ImageOps.exif_transpose(source)
            if oriented.has_transparency_data:
                rgba = oriented.convert("RGBA")
                image = Image.new("RGB", rgba.size, "#101520")
                image.paste(rgba, mask=rgba.getchannel("A"))
            else:
                image = oriented.convert("RGB")
            image.info.clear()
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise StudioError(ErrorCode.INVALID_INPUT, "Usare JPEG o PNG statici entro 20 MB e 24 megapixel.") from exc
    mini = image.resize((96, 54))
    palette = mini.quantize(colors=6).convert("RGB").getcolors()
    _, color = max(palette, key=lambda p: p[0] ** 0.5 * (max(p[1])-min(p[1])+10))
    return Reference(image, color, ImageStat.Stat(mini.convert("L")).stddev[0])


def from_catalog(catalog, asset):
    with catalog.open_file(asset.id, asset.version) as stream:
        return read_reference(stream.read(20_000_001))
