# Flight Simulator

A small flight simulator that runs in the browser: takeoff, landing, a ring course, free flight and a crash test.

**Play:** https://just-rice.github.io/flight-simulator/

Needs a browser with WebGL2. The whole game is one file (`index.html`), so you can also download it and open it offline.

## Playing offline

**iPhone or iPad:** open the link in Safari, tap Share, then Add to Home Screen. Open it from the new icon while you still have internet and wait for "Saved for offline play" in the menu. After that it works in Airplane Mode.

**Computer:** download `index.html` and open it in your browser.

## Keys

| Key | Action |
| --- | --- |
| ↓ / ↑ | Nose up / down |
| ← / → | Turn |
| W / S | Power |
| A / D | Rudder, steering |
| F / V | Flaps |
| Space | Brake |
| C | View |
| R | Restart |
| Esc | Pause |

Phones and tablets get on-screen controls.

## Editing

The code is in `src/`, packed art and terrain are in `assets/`. Rebuild `index.html` with:

    pip install numpy pillow
    python3 build.py

## Blender files

The plane and the trees were made in Blender, run from Python scripts through the `bpy` package. Terrain, ground textures, explosions and smoke are plain Python.

| File | What it is |
| --- | --- |
| `art/plane.blend` | The aircraft model, saved with Blender 5.3. No paint is applied to it; the paint is `art/plane_paint.png`. |
| `art/plane.py` | Builds the model and writes the game's mesh files |
| `art/paint_plane.py`, `art/windows.py` | Paint the plane |
| `art/shot_plane.py` | Renders the preview pictures |
| `art/trees.py` | Renders the four trees |
| `art/renders/` | The plane previews and tree renders |
| `art/explosion.py` | An early Blender fire simulation that the game does not use |

The other scripts in `art/` (`terrain.py`, `paint.py`, `gas.py`, `atlas.py`) do not use Blender.

Models for the planned expansion (more planes, cockpits, scenery and plants) have their own scripts and guide in [`art/blender`](art/blender/README.md), with editable files in `art/blend/`. The game does not use them yet.

To run the plane scripts, from the repo root with Python 3.13:

    pip install bpy==5.3.1 numpy scipy pillow
    python3 art/plane.py
    python3 art/paint_plane.py
    python3 art/shot_plane.py

`plane.py` also writes `assets/plane_bake.npz` (151 MB), which `paint_plane.py` reads. It is too big to store here. `paint_plane.py` expects the DejaVu Sans font at its Linux location. The step that packs the tree renders into the game's `trees.webp` was not saved as a script.

## License

Not open source. All rights reserved. You can play the game and read the code, but not reuse, modify or redistribute it without permission. See [LICENSE](LICENSE).

Built with Claude.
