"""从原始 PNG 生成 Windows 图标（ico）与托盘图标（png）。"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "icon_src.png")
ASSETS = os.path.join(os.path.dirname(HERE), "src", "assets")


def rounded_mask(size: int, radius_ratio: float = 0.22) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    radius = int(size * radius_ratio)
    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return mask


def main() -> None:
    os.makedirs(ASSETS, exist_ok=True)
    img = Image.open(SRC).convert("RGB")

    # 去掉四周留白：取非白像素包围盒
    gray = img.convert("L").point(lambda v: 255 if v < 245 else 0)
    bbox = gray.getbbox()
    if bbox:
        pad = 6
        img = img.crop((max(bbox[0] - pad, 0), max(bbox[1] - pad, 0),
                        min(bbox[2] + pad, img.width), min(bbox[3] + pad, img.height)))

    side = min(img.size)
    img = img.crop(((img.width - side) // 2, (img.height - side) // 2,
                    (img.width + side) // 2, (img.height + side) // 2))

    base = img.resize((1024, 1024), Image.LANCZOS)
    base.putalpha(rounded_mask(1024))

    ico_path = os.path.join(ASSETS, "icon.ico")
    base.save(ico_path, format="ICO",
              sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])

    tray = base.resize((64, 64), Image.LANCZOS)
    tray.save(os.path.join(ASSETS, "tray.png"), format="PNG")

    app_icon = base.resize((256, 256), Image.LANCZOS)
    app_icon.save(os.path.join(ASSETS, "app.png"), format="PNG")

    print("icon.ico / tray.png / app.png 已生成")


if __name__ == "__main__":
    main()
