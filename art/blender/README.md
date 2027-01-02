# Models for the expansion

These scripts build the 3D models that [ROADMAP.md](../../ROADMAP.md) needs. Each one writes two things:

- **Game files** in `assets/aircraft`, `assets/cockpits` and `assets/props`: a mesh (`.bin.gz`), its data (`.json`) and its paint (`.webp`).
- **Blender files** in `art/blend`, for looking at or editing by hand. Each moving part is its own object, with its origin on the hinge.

The game uses the bush, aero, twin and fighter planes with their cockpits, the enemies (all but the jet), the carrier, the balloon, the parachute, the patrol boat and the rockets. The rest wait for later phases. Changes made by hand in a `.blend` file don't reach the game files; change the script instead.

## What's here

| Kind | Models |
| --- | --- |
| Planes you fly | trainer (today's plane, converted), bush, aero, twin, fighter, glider, floatplane, turboprop, jettrainer, airliner, helicopter |
| Enemies | `trainer_drone`, `aero_scout`, `twin_gunship`, `fighter_enemy`, `fighter_ace`, `jettrainer_enemy` (repaints), interceptor, bomber |
| Cockpits | light, bush, twin, sport, heli, glider, fighter, jet, regional, heavy, bomber. Each plane's file names the one it uses |
| `props/ordnance` | Rocket, missile, bomb, flare, drop tank, crate, mailbag, firefighting bucket |
| `props/combat` | Balloon, parachute and pilot, anti-aircraft gun, patrol boat, radar truck, target board, bunker |
| `props/airfield` | Tower, hangar, terminal, jet bridge, fuel tanks, floodlight |
| `props/vehicles` | Glider tow truck and rope, glider winch, boarding stairs, tug |
| `props/harbour` | Pier, seaplane dock, crane, cargo ship, ferry, fishing boat, sailboat, lighthouse, buoy |
| `props/carrier` | The aircraft carrier: hull, flight deck, hangar, lifts, tower, guns, wires, launcher, radars. Made by `ships.py`; its deck and solid parts are in its `.json` |
| `props/city` | Four towers, office |
| `props/town` | Flats, town hall, stadium, warehouse |
| `props/landmarks` | Wind turbine, radio mast, pylon, observatory, water tower, temple, race pylon and gate, bridge, hut |
| Plants | Palm, acacia, cactus, shrub, packed in `assets/trees2.webp` in the same layout as `trees.webp` |

The markings, airlines and registrations are invented.

## Building

From the repo root, with Python 3.13:

    pip install bpy==5.3.1 numpy scipy pillow meshoptimizer==0.2.30a0
    python3 art/blender/make.py                       # everything except the plants
    python3 art/blender/make.py bush cockpit/jet props/city
    python3 art/blender/vegetation.py                 # the plants
    python3 art/blender/fit.py twin bomber            # check the shape: wheels that don't fit, parts that touch nothing
    python3 art/blender/check.py                      # check the game files
    python3 art/blender/preview.py out.png bush fighter:ace cockpit/jet props/city/stadium

`--fast` on `make.py` gives rough textures quickly. The DejaVu Sans Bold font is expected at its Linux location.

| File | What it does |
| --- | --- |
| `kit.py` | Building blocks (fuselage, wings, propellers, gear), shadow baking and export |
| `paint.py` | Paint, windows, panel lines and markings |
| `pack.py` | Makes the mesh files compress better |
| `fit.py` | Finds wheels that stick out when folded, and parts or struts that end in the air |
| `trainer.py`, `planes_light.py`, `planes_combat.py`, `planes_large.py` | The aircraft |
| `cockpits.py`, `scenery.py`, `ships.py`, `vegetation.py` | Everything else |

## File format

Metres, x right, y up, z back, origin near the centre of gravity. Scenery stands on y = 0.

**Mesh:** three detail levels one after another (one for cockpits, which are only seen from close by), each with vertices, then triangles. A vertex is 16 bytes: position as 3 × int16 (multiply by `scale`), part number as int16, normal as 4 × int8, texture position as 2 × uint16. This is today's plane format with a scale added.

**Paint:** colour, with the material in the alpha channel: 255 paint, 215 rubber or matte, 190 metal, 130 glass.

**Data:**

| Field | Meaning |
| --- | --- |
| `lods` | Where each detail level starts, and the triangles of each part |
| `parts` | How each part moves: a `hinge` line, `slide` or `turret`, the `control` that drives it and the `gain` in radians (gear: 0 is down, 1 is up). `gearbay` doors are open only while the wheels are moving, and `collective` is the helicopter's lift lever. `with` names the part this one stays joined to in a crash |
| `props`, `rotors`, `wheels`, `floats`, `lights`, `guns`, `hardpoints`, `exhaust` | Positions |
| `points` | Collision points |
| `views` | Where the chase, cockpit, wing, tail and belly cameras go |
| `hide` | Parts to leave out when looking from the cockpit. The skin round the cockpit is split off for this as `noseC`, `cabinC` and `wingC`, and `nose_in` is the wall that closes the nose behind it (open cockpits have none) |
| `optional` | Parts only the armed version shows |
| `hooks` | Glider tow points: `belly` for the truck and winch, `nose` for an aerotow |
| `specs` | Target weights, speeds and power for tuning the flight model. Not tested in flight |
| `panel`, `clear` | Cockpits: corners of the live instrument screen, and parts to draw see-through |
| `items` | Scenery sets: the parts and size of each item |
