"""Square UTF-8 bitmaps with zero padding. Text may not contain NUL."""
from math import ceil, sqrt
from PIL import Image


def text_to_binary(text, lookup=None):
    if "\0" in text:
        raise ValueError("NUL is reserved for padding")
    if lookup is not None:
        return "".join(lookup[b] for b in text.encode("utf-8"))
    return "".join(f"{b:08b}" for b in text.encode("utf-8"))


def binary_to_image(binary_string, bit_size=2, color_1=(255, 165, 0), color_0=(0, 0, 139)):
    side = ceil(sqrt(len(binary_string)))
    if not side or bit_size < 1 or side * bit_size > 4096 or color_1 == color_0:
        raise ValueError("Invalid dimensions or palette")
    image = Image.new("RGB", (side, side))
    image.putdata([color_1 if b == "1" else color_0 for b in binary_string.ljust(side**2, "0")])
    return image.resize((side * bit_size,) * 2, Image.Resampling.NEAREST)


def decode_image(image, size, one, zero, lookup=None):
    width, height = image.size
    if size < 1 or width != height or width > 4096 or width % size or one == zero:
        raise ValueError("Invalid dimensions or palette")
    side = width // size
    if side > 1024:
        raise ValueError("Image too large")
    pixels = image.convert("RGB").resize((side, side), Image.Resampling.NEAREST)
    palette = {one: "1", zero: "0"}
    try:
        bits = "".join(palette[c] for c in pixels.getdata())
    except KeyError as exc:
        raise ValueError("Unexpected color") from exc
    decode = {word: value for value, word in lookup.items()} if lookup else None
    data = bytes(decode[bits[i:i+8]] if decode else int(bits[i:i+8], 2)
                 for i in range(0, len(bits)-7, 8))
    text = data.rstrip(b"\0").decode("utf-8")
    if not text or text_to_binary(text, lookup).ljust(side**2, "0") != bits:
        raise ValueError("Invalid padding")
    return text
