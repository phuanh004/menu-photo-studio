"""Load and save images as upright sRGB."""
import hashlib, io
import cv2, numpy as np
from PIL import Image, ImageCms, ImageOps

SRGB = ImageCms.createProfile("sRGB")
SRGB_BYTES = ImageCms.ImageCmsProfile(SRGB).tobytes()

def load(path, long_edge=None):
    im = Image.open(path)
    profile = im.info.get("icc_profile")
    if long_edge and im.format == "JPEG":
        im.draft("RGB", (long_edge, long_edge))
    im = ImageOps.exif_transpose(im).convert("RGB")
    if long_edge and max(im.size) > long_edge:
        im.thumbnail((long_edge, long_edge), Image.LANCZOS)
    if profile:
        im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(profile)), SRGB,
                                       renderingIntent=1, flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
    return np.asarray(im)

def load_mask(path, shape):
    m = np.asarray(Image.open(path).convert("L"))
    if m.shape != tuple(shape[:2]):
        m = cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_AREA if m.shape[0] > shape[0] else cv2.INTER_LINEAR)
    return m

def save(path, rgb):
    path.parent.mkdir(parents=True, exist_ok=True)
    opts = dict(quality=95, subsampling=0) if path.suffix == ".jpg" else {}
    Image.fromarray(rgb).save(path, icc_profile=SRGB_BYTES, **opts)

def lab(rgb):
    x = rgb.astype(np.float32) / 255 if rgb.dtype == np.uint8 else rgb.astype(np.float32)
    return cv2.cvtColor(x, cv2.COLOR_RGB2LAB) if x.ndim == 3 else cv2.cvtColor(x[None], cv2.COLOR_RGB2LAB)[0]

def frame(w, h):
    """Photo shape in words for a prompt, e.g. portrait 3:4."""
    a, b = min(((a, b) for a in range(1, 17) for b in range(1, 17)), key=lambda r: (round(abs(r[0] / r[1] - w / h) / (w / h), 2), r[0] + r[1]))
    return "square 1:1" if a == b else f"{'portrait' if a < b else 'landscape'} {a}:{b}"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
