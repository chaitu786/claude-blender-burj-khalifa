"""Renders every frame of one look. Stop it any time and run it again: it continues where it left off.
LOOK=clay python render.py    the grey Blender look (top half)
LOOK=real python render.py    the finished look (bottom half)
"""
import os
import sys

sys.argv = ['render']
import bpy
import tower as t

cycles = t.s.cycles
cycles.denoising_quality = 'BALANCED'
if not t.CLAY:
    cycles.samples = 7  # raise this for a cleaner, slower picture

out = f'frames/{t.LOOK}'
os.makedirs(out, exist_ok=True)
for step in (48, 8, 1):  # spread out first, so every shot can be checked early
    for f in range(0, t.TOTAL, step):
        path = f'{out}/f{f:04d}.jpg'
        if os.path.exists(path):
            continue
        t.s.render.resolution_percentage = 150 if t.CLAY else 188
        t.frame(f)
        t.s.render.filepath = path + '.tmp.jpg'
        bpy.ops.render.render(write_still=True)
        os.replace(path + '.tmp.jpg', path)
