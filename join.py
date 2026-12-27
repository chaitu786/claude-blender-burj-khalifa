"""Puts both looks together: Blender on top, the finished tower below. Writes tower.mp4 without sound."""
import os
import subprocess
from PIL import Image, ImageDraw

W, H, FPS = 1080, 1920, 24
LINE = (255, 196, 110)
frames = sorted(set(os.listdir('frames/clay')) & set(os.listdir('frames/real')))


def picture(look, name):
    im = Image.open(f'frames/{look}/{name}').convert('RGB')
    return im.resize((W, round(W * im.height / im.width)), Image.LANCZOS)


def fill(im, h):
    """Scales the picture up if needed, then keeps the middle."""
    k = max(1, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - h) // 2
    return im.crop((x, y, x + W, y + h))


def compose(name):
    clay, real = picture('clay', name), picture('real', name)
    if real.height > 1500:  # opening and ending: one tall picture, cut in the middle
        out = real.crop((0, 0, W, H))
        out.paste(clay.crop((0, 0, W, H // 2)), (0, 0))
    else:
        out = Image.new('RGB', (W, H))
        out.paste(fill(clay, H // 2), (0, 0))
        out.paste(fill(real, H // 2), (0, H // 2))
    ImageDraw.Draw(out).rectangle((0, H // 2 - 4, W, H // 2 + 4), fill=LINE)
    return out


ffmpeg = subprocess.Popen(
    ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
     '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', 'tower.mp4'], stdin=subprocess.PIPE)
for name in frames:
    ffmpeg.stdin.write(compose(name).tobytes())
ffmpeg.stdin.close()
assert ffmpeg.wait() == 0
