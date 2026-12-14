from io import BytesIO
from PIL import Image, ImageCms, ImageStat, ImageFilter
from studio.core import ErrorCode, StudioError


def usable(image):
    small = image.convert("L").resize((320, 180))
    edges = small.filter(ImageFilter.FIND_EDGES).crop((1, 1, 319, 179))
    return (min(image.size) >= 300 and ImageStat.Stat(small).mean[0] >= 14
            and ImageStat.Stat(edges).rms[0] >= 6)


def encode(image):
    if image.size != (3840, 2160) or image.mode != "RGB":
        raise StudioError(ErrorCode.INVALID_INPUT, "Dimensioni o colore della copertina errati.")
    out = BytesIO()
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    image.save(out, format="JPEG", quality=94, subsampling=0, icc_profile=profile)
    data = out.getvalue()
    with Image.open(BytesIO(data), formats=["JPEG"]) as check:
        check.load()
        if check.size != image.size or len(data) >= 50_000_000:
            raise StudioError(ErrorCode.INVALID_INPUT, "JPEG fuori specifica.")
    return data
