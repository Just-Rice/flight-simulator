# Flight Simulator

A small flight simulator that runs in the browser: four planes, takeoff, landing, a ring course, free flight, a crash test, an aircraft carrier, and a challenge for each of the new planes.

**Play:** https://just-rice.github.io/flight-simulator/

Needs a browser with WebGL2.

## Playing offline

**iPhone or iPad:** open the link in Safari, tap Share, then Add to Home Screen. Open it from the new icon while you still have internet and wait for "Saved for offline play" in the menu. After that it works in Airplane Mode.

**Computer:** download [`flight-simulator-offline.html`](flight-simulator-offline.html) and open it in your browser. It is the whole game in one file.

## Keys

| Key | Action |
| --- | --- |
| ↓ / ↑ | Nose up / down |
| ← / → | Turn |
| W / S | Power |
| A / D | Rudder, steering |
| F / V | Flaps |
| L | Wheels up / down (light twin) |
| T / G | Trim nose up / down (*Realistic* handling only) |
| Space | Brake |
| C | View |
| R | Restart |
| Esc | Pause |

Phones and tablets get on-screen controls.

## Planes

Choose one in the **hangar**, from the button next to the title. Each can be turned around, compared with the one you fly, and painted in five colours. Your choice is remembered.

| Plane | What it is like | Its own challenge |
| --- | --- | --- |
| Trainer | Easy and forgiving | – |
| Bush plane | Big tyres and a tailwheel. Flies slowly and needs very little runway | Stop as short as you can on a dirt strip |
| Aerobatic | Loops, rolls and flies upside down | Five judged figures inside a box of air |
| Light twin | Fast, with two engines and wheels that fold away | Bring it home after one engine stops |

On *Relaxed* the twin's wheels look after themselves.

## Landing on water

In an emergency any plane can come down on water. Keep the wings level and the nose a little up, slow down, and touch down gently. The plane skims to a stop and floats, or slides up a gentle beach. Too fast, too hard, banked or nose first, and it breaks up. In the twin, keep the wheels up: on *Hard* and *Expert* they dig in.

## The aircraft carrier

Any plane can fly from the ship in the open sea off the islands. Choose **Ship takeoff** or **Ship landing** in the menu.

- **Takeoff:** give full power. The launcher takes hold after a moment and throws the plane off the bow.
- **Landing:** come in with full flaps at a steady slope and don't level off. One of ten wires stops the plane; the middle ones score best.
- **The light on the left:** a yellow lamp above the green row means too high, a flashing red one below it means too low.
- **Missed the wires?** Full power, climb away and come round again.

After a landing, **Take off again** puts you back on the launcher, mended and refuelled.

## Difficulty

Pick one in the menu, before or during a flight. Best times and landing scores are kept separately for each.

| Level | Handling | What else changes | Score |
| --- | --- | --- | --- |
| Relaxed | Levels itself when you let go | Bounces off treetops, forgives hard landings, extra tips | ×0.5 |
| Normal | Easy | Calm air, unlimited fuel, full help on screen | ×1 |
| Hard | Standard: stalls, but won't spin | Wind, fuel burns, diving too fast breaks the wings, warnings only, a rare engine failure | ×1.5 |
| Expert | Realistic: trim, spins, the propeller's pull to the left | Any wind, softer landings needed, no help on screen except a warning before a wing breaks | ×2 |

**Custom** sets each line by itself. It counts as the level of its easiest line.

## Editing

| Folder | What is in it |
| --- | --- |
| `src/` | The code |
| `planes/` | One file per plane: weight, engine, flaps, speeds, handling |
| `world/` | The island's airfields, buildings, parked planes, rings and starting points |
| `assets/` | Models, paint and terrain |
| `tests/` | Automatic tests |

After a change, rebuild with:

    pip install numpy
    python3 build.py

This writes the website (`index.html`, `sw.js`, `data/`) and the single-file download (`flight-simulator-offline.html`). The website page loads its files as it needs them, so open it through a web server, for example `python3 -m http.server`.

**Adding a plane:** put its model in `assets/aircraft/` and a file in `planes/`. `"like": "classic"` copies another plane, so you only list what differs. While it says `"draft": true` players never see it, but you can fly it by adding `?plane=` and its file name to the address. `planes/bush.json` is an example. `paints` lists its colours, `special` its challenge, `sound` its engine note, and `checklist` and `tips` what the game tells the player.

Each plane file has two sets of flight numbers. `lift`, `drag` and `handling` are used on *Relaxed* and *Normal*. `shape` (wings, tail, propellers, wheels, weights, limits) is used on *Hard* and *Expert*, where the forces are worked out from it. `targets` lists the speeds the plane should reach, and the tests check that it does.

## Tests

    npm install --no-save playwright && npx playwright install chromium

| Command | What it checks |
| --- | --- |
| `node tests/run.js` | The game starts, the keys work, and 24 recorded flights still end the same way |
| `node tests/physics.js` | Every plane meets its target speeds and can be flown and landed at every difficulty level; spins, wind, fuel, damage, the aerobatic box, folding wheels, flying on one engine, landing on water and landing with a keyboard in strong wind |
| `node tests/more.js` | The hangar, several planes and crashes at once, saved settings, playing offline |
| `node tests/pictures.js old.html new.html` | Two versions draw the same 28 scenes, pixel for pixel |
| `python3 build.py --check` | The built files match the source |

All but the picture comparison run on GitHub after every push. If you change how a plane flies on purpose, record the flights again with `node tests/run.js --record`.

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

Models for the planned expansion (more planes, cockpits, scenery and plants) have their own scripts and guide in [`art/blender`](art/blender/README.md), with editable files in `art/blend/`. The game uses the bush plane, the aerobatic plane and the light twin with their cockpits; the rest wait for later phases.

To run the plane scripts, from the repo root with Python 3.13:

    pip install bpy==5.3.1 numpy scipy pillow
    python3 art/plane.py
    python3 art/paint_plane.py
    python3 art/shot_plane.py

`plane.py` also writes `assets/plane_bake.npz` (151 MB), which `paint_plane.py` reads. It is too big to store here. `paint_plane.py` expects the DejaVu Sans font at its Linux location; set `FONT` to use another file. The step that packs the tree renders into the game's `trees.webp` was not saved as a script.

## License

Not open source. All rights reserved. You can play the game and read the code, but not reuse, modify or redistribute it without permission. See [LICENSE](LICENSE).

Built with Claude.
