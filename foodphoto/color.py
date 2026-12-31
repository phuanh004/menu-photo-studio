"""Food and background color as 3D LUTs. Masks, light and sharpening stay outside the LUT."""
import cv2, numpy as np
from PIL import Image, ImageFilter

SIZE = 33

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def _split(rgb):
    lab = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2LAB)
    return lab[..., 0], lab[..., 1], lab[..., 2]

def _join(L, a, b):
    lab = np.stack([L, a, b], -1).astype(np.float32)
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB), 0, 1)

def food_tone(rgb, p):
    L, a, b = _split(rgb)
    x = np.clip((L + p["exposure"] - p["black"] * (1 - smooth(L, 0, 45))) / 100, 0, 1)
    return _join(100 * (x + (x * x * (3 - 2 * x) - x) * p["contrast"] * 2), a, b)

def food_color(rgb, p):
    L, a, b = _split(rgb)
    C, h = np.hypot(a, b), np.degrees(np.arctan2(b, a)) % 360
    green = smooth(h, 98, 112) * (1 - smooth(h, 150, 172)) * smooth(C, 8, 20)
    white = (1 - smooth(C, 10, 28)) * smooth(L, 45, 85)
    cool = smooth(-b, 0, 8) * smooth(L, 50, 80) * (1 - smooth(C, 20, 34))
    h2 = np.radians(h + p["green_hue"] * green)
    C2 = C * (1 + (p["chroma"] - 1) * smooth(C, 5, 20))
    return _join(L, C2 * np.cos(h2) + p["white_a"] * white,
                 C2 * np.sin(h2) + p["white_b"] * white + cool * np.minimum(-b, 14) * p["cool_fix"])

def background(rgb, p):
    L, a, b = _split(rgb)
    t, (A, B) = p["tint"], p["ab"]
    L2 = p["lightness"] * L * (.35 + .65 * smooth(L, 15, 60))
    w = smooth(L2, 0, 14)
    return _join(L2, (1 - t) * a * .6 + t * A * w, (1 - t) * b * .6 + t * B * w)

def cubes(look, stages):
    v = np.linspace(0, 1, SIZE, dtype=np.float32)
    grid = np.stack(np.meshgrid(v, v, v, indexing="ij"), -1).reshape(SIZE, SIZE * SIZE, 3)
    food = grid
    if "tone" in stages: food = food_tone(food, look["tone"])
    if "color" in stages: food = food_color(food, look["color"])
    back = background(grid, look["background"]) if "background" in stages else grid
    return food.reshape(SIZE, SIZE, SIZE, 3), back.reshape(SIZE, SIZE, SIZE, 3)

def apply(cube, rgb):
    """8-bit photo in, 0-1 floats out. Pillow does the lookup in C."""
    lut = ImageFilter.Color3DLUT(cube.shape[0], cube.transpose(2, 1, 0, 3).reshape(-1).tolist())
    return np.asarray(Image.fromarray(rgb).filter(lut), np.float32) / 255

def write_cube(path, cube, title):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        f.write(f'TITLE "{title}"\nLUT_3D_SIZE {SIZE}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        np.savetxt(f, cube.transpose(2, 1, 0, 3).reshape(-1, 3), fmt="%.6f")

def read_cube(path):
    rows = [l.split() for l in path.read_text().splitlines() if l[:1].isdigit()]
    n = round(len(rows) ** (1 / 3))
    return np.array(rows, np.float32).reshape(n, n, n, 3).transpose(2, 1, 0, 3)
