# A record-breaking tower, built in 3D

The Burj Khalifa's construction story in nine steps, from the piles to the steel spire. Every shot exists twice: the grey Blender look on top, the finished look below.

![The tower at dusk, grey Blender look above, finished look below](docs/preview.jpg)

Made by [ARQIVANTA](https://www.instagram.com/arqivanta/) with Claude and Blender. No downloaded models.

## Run it

You need Python 3.13 and FFmpeg. A graphics card is not required, but the full render takes hours without one.

```bash
pip install bpy==5.3.1 numpy scipy scikit-image pillow

# small test pictures first
LOOK=real python tower.py still 30 290 680

# every frame of both looks; stop any time and run it again
LOOK=clay python render.py
LOOK=real python render.py

# both looks together, without sound
python join.py
```

On Windows PowerShell, set the look first: `$env:LOOK="real"; python render.py`.

## What's inside

| File | What it does |
|---|---|
| `tower.py` | The whole scene: tower, desert, sky, cranes, ice mixer and camera |
| `kit.py` | Small Blender helpers |
| `render.py` | Renders all frames and continues after a stop |
| `join.py` | Puts both looks into one vertical video |
| [burj-khalifa-guide.pdf](burj-khalifa-guide.pdf) | Steps and prompts as a PDF |

## Make it yours

1. **Timing.** `DUR` holds the seconds of each shot.
2. **Tower shape.** `WL` holds the wing lengths and `hk` the height of each step.
3. **Light.** `SK` holds the sky and sun for day, gold, dusk and night.
4. **Shots.** `frame(f)` has one block for each shot. The nine build steps use eleven shots, plus the opening and the ending.

## Please read

This is a simplified animation. The shapes and order are made for a short video, and it is not an engineering guide. Do not build from it. A qualified engineer must design real buildings. ARQIVANTA is not affiliated with Burj Khalifa.

Code is under the [MIT licence](LICENSE). The ARQIVANTA name and logo are not included. The reel's voice, titles and sound are not in this repo. Its music is "Expressive Courage" by Diego Nava, from [Mixkit](https://mixkit.co/free-stock-music/).
