#!/usr/bin/env python3
"""Compose the shipped system graphics from the supplied Yam archive."""
import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1] / "config"
CHROOT = ROOT / "includes.chroot"
YAM = CHROOT / "usr/share/shmuelos/yam"
PLYMOUTH = CHROOT / "usr/share/plymouth/themes/shmuelos-yam"


def save(image, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, optimize=True)


def read_photo(archive, name):
    with archive.open(name) as file, Image.open(BytesIO(file.read())) as image:
        return ImageOps.exif_transpose(image).convert("RGB")


def backdrop(width, height, evening=False):
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    top = (9, 19, 49)
    bottom = (23, 45, 76) if evening else (15, 109, 123)
    for y in range(height):
        t = y / height
        draw.line((0, y, width, y), fill=tuple(round(a + t * (b - a)) for a, b in zip(top, bottom)))
    gloss = ImageDraw.Draw(image, "RGBA")
    gloss.ellipse((-width * .5, height * .28, width * 1.5, height * 1.25),
                  outline=(151, 234, 247, 45), width=max(1, height // 270))
    gloss.ellipse((-width * .6, height * .32, width * 1.55, height * 1.34),
                  outline=(151, 234, 247, 25), width=max(1, height // 190))
    return image


def portrait(photo, size):
    frame = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(frame)
    inset = max(2, size // 23)
    draw.ellipse((0, 0, size - 1, size - 1), fill="#aeefff")
    draw.ellipse((inset, inset, size - inset - 1, size - inset - 1), fill="#0c3c68")
    edge = 2 * inset
    diameter = size - 2 * edge
    crop = ImageOps.fit(photo, (diameter, diameter), method=Image.Resampling.LANCZOS,
                        centering=(.57, .42))
    mask = Image.new("L", crop.size)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter - 1, diameter - 1), fill=255)
    frame.paste(crop, (edge, edge), mask)
    return frame


def wallpaper(photo, path, font, evening=False, login=False):
    image = backdrop(1920, 1080, evening)
    badge = portrait(photo, 465 if not login else 390)
    image.paste(badge, (1188, 236 if not login else 284), badge)
    draw = ImageDraw.Draw(image)
    draw.text((1030, 778), "ShmuelOS", font=ImageFont.truetype(font, 72), fill="#ffffff")
    draw.text((1034, 871), "0.3 Sound Edition", font=ImageFont.truetype(font, 33), fill="#b4e7fa")
    save(image, path)


def boot_menu(photo, font, width, height, path):
    image = backdrop(width, height, evening=True)
    size = width // 5
    badge = portrait(photo, size)
    image.paste(badge, (width // 12, (height - size) // 7), badge)
    draw = ImageDraw.Draw(image)
    draw.text((width * .32, height * .155), "ShmuelOS", font=ImageFont.truetype(font, width // 15),
              fill="#ffffff")
    draw.text((width * .325, height * .29), "0.3 Sound Edition", font=ImageFont.truetype(font, width // 31),
              fill="#b4e7fa")
    save(image.quantize(colors=224), path)


def animation_frame(index):
    frame = Image.new("RGBA", (104, 22))
    draw = ImageDraw.Draw(frame)
    for i in range(7):
        distance = (index // 3 - i) % 10
        alpha = max(45, 255 - distance * 46)
        x = 4 + i * 14
        draw.ellipse((x, 6, x + 8, 14), fill=(109, 220, 249, alpha))
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("font", type=Path, help="Path to a sans-serif TrueType font")
    args = parser.parse_args()
    with ZipFile(args.archive) as archive:
        happy = read_photo(archive, "yam_happy.png")
        curious = read_photo(archive, "yam_curious.png")
        sleepy = read_photo(archive, "yam_sleepy.png")
    wallpaper(happy, YAM / "wallpapers/yam-aero.jpg", args.font)
    wallpaper(sleepy, YAM / "wallpapers/yam-evening.jpg", args.font, evening=True)
    wallpaper(curious, YAM / "wallpapers/yam-login.jpg", args.font, login=True)
    save(portrait(happy, 128), YAM / "icons/yam.png")
    save(portrait(curious, 128), YAM / "icons/yam-login.png")
    boot_menu(happy, args.font, 640, 480, ROOT / "includes.binary/isolinux/splash.png")
    boot_menu(happy, args.font, 800, 600, ROOT / "includes.binary/boot/grub/splash.png")
    seal = Image.new("RGBA", (330, 290))
    badge = portrait(happy, 182)
    seal.paste(badge, (74, 8), badge)
    draw = ImageDraw.Draw(seal)
    draw.text((165, 223), "ShmuelOS", anchor="mm", font=ImageFont.truetype(args.font, 40), fill="#ffffff")
    draw.text((165, 266), "0.3 Sound Edition", anchor="mm", font=ImageFont.truetype(args.font, 20),
              fill="#b4e7fa")
    save(seal, PLYMOUTH / "watermark.png")
    for index in range(1, 31):
        save(animation_frame(index - 1), PLYMOUTH / f"throbber-{index:04}.png")


if __name__ == "__main__":
    main()
