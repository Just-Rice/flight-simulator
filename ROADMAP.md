# Expansion roadmap

Status: draft plan, nothing here is built yet.

The goal is to grow the game from one plane on one island to a hangar of distinct aircraft over an archipelago 25 times the size, with a flight model that makes each plane feel different. It should still run in a browser, work offline, and be flyable by a beginner in the first minute.

## The phases at a glance

| Phase | What players get | Size | Needs |
| --- | --- | --- | --- |
| 0. Foundations | Settings and best times are remembered | M | – |
| 1. Physics engine | Trim, wind, real stalls and spins, proper landing gear | L | 0 |
| 2. Hangar, first 3 new planes | Bush plane, aerobatic plane, light twin | L | 1 |
| 3. The archipelago | 100 × 100 km map, 12 airfields, world map | XL | 0 |
| 4. UI overhaul | New menus, HUD, instruments, controls, flight school | L | 2, 3 |
| 5. Weather and time | Full day and night, clouds, rain, storms, turbulence | L | 1, 3 |
| 6. Fast and unusual planes | Glider, floatplane, turboprop, jet trainer, airliner | XL | 2, 3, 5 |
| 7. Career and challenges | Jobs, races, landing challenges, replays | L | 4, 6 |
| 8. Living world and extras | Air traffic, radio, helicopter; maybe multiplayer | open | 7 |

Every phase ends with a version worth releasing. Sizes are relative to each other, not time estimates.

**Why this order.** Physics comes before planes because every plane has to be tuned against the flight model, and changing it later would mean tuning them all again. The map comes before jets because a jet would cross today's 20 km island in about 80 seconds. The full UI redesign waits until there are planes and places to choose from; until then each phase adds only the screens it needs.

## Where the game is today

Measured from the current code and build:

| Area | Today | Why it matters |
| --- | --- | --- |
| Speed | Hands off, the plane settles at 87–88 knots at any power from 0 to 100% | There is no trim, so you can't set a cruise speed |
| Altitude | Full power climbs 1,068 ft/min near 3,000 m and also above 9,000 m | Air never thins, so there is no ceiling |
| Stall | Warns at 48 knots, then sinks nearly wings level even with assist off | No wing drop and no spins |
| Ground | One contact point under the plane, with separate rules on the ground | No separate wheels, tailwheels or floats |
| Planes | One, with its numbers spread through physics, HUD, cockpit, camera, lights and collision | A second plane can't simply be added |
| Model format | Positions stop at 6.55 m from the centre; this plane already reaches 5.55 m | Anything much bigger won't fit |
| Map | 20 × 20 km, 39% land, 2 runways, one height grid, one ground texture | Size is fixed throughout the code and shaders |
| Light | Terrain shadows are baked for two sun positions, day and sunset | A moving sun needs a new method |
| Saving | None | Settings and best times are lost on reload |
| Download | 2.9 MB in one file, about 2.2 MB compressed | World is about 840 KB of it, the plane about 640 KB |

Good news: the flight model already runs on its own outside the browser, so it can be tested automatically. The rendering (terrain detail levels, shadows, HDR, particles) is strong enough to extend rather than replace.

## Phase 0: Foundations

**Goal:** make the rest possible without changing how the game plays.

- **Planes as data.** One definition per aircraft: mass, geometry, engine, gear, flaps, speeds for the HUD, cockpit view, lights, collision points, moving and breakable parts. Move today's plane into it first.
- **World as data.** Airfields, rings, buildings and spawn points move out of code, and nothing assumes "airport 0 is home".
- **Bigger model format** with a scale per plane.
- **Loading on demand.** The first load stays small; other planes and map tiles are fetched when needed and kept for offline use.
- **Two builds from one source.** The website streams its data. A separate single-file download keeps the "open it offline" promise, and will be larger.
- **Saved data:** settings, best times, last plane, with a version number so later updates don't wipe it.
- **Automatic tests** for the flight model, the build, and a start-up check in a real browser.
- **One home for the live game.** It is currently a copy in the portfolio repo, which has to be updated by hand.

**Done when** the game looks and flies the same as before, recorded test flights match the old version, and a dummy second plane loads from data alone.

**Risk:** the art scripts depend on Blender and on intermediate files that aren't in this repo. Re-running them to recreate today's plane and island is the first task, because phases 2, 3 and 6 rely on it.

## Phase 1: Physics engine

**Goal:** forces come from the shape of the plane, not hand-set totals.

- **Wing in sections.** Lift and drag are worked out for about 20 strips across the wings, tail and body. Wing drop, spins, adverse yaw and ground effect then follow from the shape.
- **Real rotation:** moments of inertia, so a twin rolls slower than an aerobatic plane.
- **Engines and propellers:** power falls with altitude, slipstream over the tail, left-turning tendency, fuel that burns off and changes weight.
- **Atmosphere:** thinner air with height, steady wind, gusts.
- **Landing gear:** each wheel has its own spring, brake and grip. This replaces the separate ground rules and allows bounces, crosswind landings, tailwheels and floats.
- **Trim**, plus elevator, aileron and rudder forces that grow with speed.
- **Damage limits:** overspeed and over-stress, using the existing break-up effects.
- **Three assist levels:** *Easy* (today's feel, and the default), *Standard*, *Realistic*.

**Done when:**
- Stall speed, climb rate, top speed and ceiling are each within 10% of the targets set for the plane.
- A spin can be entered and recovered with the standard technique in *Realistic*, and can't happen in *Easy*.
- Takeoff, landing and the ring course are no harder in *Easy* than they are now.
- The model stays stable at low frame rates and runs comfortably on a phone.

**Risk:** realistic can mean less fun. *Easy* is protected by the recorded flights from phase 0, and the old model stays available behind a switch until the new one is accepted.

## Phase 2: Hangar and first three planes

Three planes that each prove a different part of the new physics:

| Plane | Character | Proves |
| --- | --- | --- |
| **Trainer** (today's) | Friendly all-rounder | Baseline |
| **Bush plane** | Tailwheel, big tyres, very short strips | Gear, slow flight, rough ground |
| **Aerobatic plane** | Fast roll, symmetric wing, inverted flight | Spins, high g, damage limits |
| **Light twin** | Faster, retractable gear, engine-out handling | Two engines, uneven thrust |

- Hangar screen: turn the plane around, compare it, choose a colour scheme.
- Each plane gets its own cockpit, sound, speed bands, checklist and crash break-up.
- Aerobatic box challenge near Home Field, and a short dirt strip for the bush plane.

Designs are generic and unbranded, to avoid manufacturers' names and trademarks.

**Done when** a player can tell the planes apart with the HUD hidden, and each one adds no more than about 700 KB, loaded only when chosen.

**Risk:** art is the slow part. Build one plane completely before starting the other two.

## Phase 3: The archipelago

**Goal:** a 100 × 100 km map, 25 times today's area. The current island stays in the middle, unchanged.

| Region | Landscape | Flying |
| --- | --- | --- |
| **Home Island** | Today's island | Learning, ring course |
| **Northern Range** | Snowy peaks, glaciers, fjords | Mountain strips, strong winds |
| **Capital** | City, harbour, bridges | International airport, night flying |
| **Volcano** | Crater, black sand, steam | Thermals, sightseeing |
| **Atolls** | Reefs, lagoons, small strips | Floatplanes, island hopping |
| **Dry South** | Canyons, mesas, desert | Canyon runs, low-level races |

- 12 airfields, from a 300 m dirt strip to a 3 km international runway.
- Map split into tiles that load around the player, with low-detail versions of everything in the distance.
- Positions drawn relative to the camera, so graphics don't shake far from the centre.
- Roads, rivers, towns, harbours and landmarks that help you find your way by eye.
- Full-screen world map: pan, zoom, pick a start point, set a waypoint.

**Size:** at today's detail and mix of land and sea the whole map would be about 20 MB. Empty sea costs almost nothing, so more water brings that down. The website loads only nearby tiles and offers a "save whole map for offline" button.

**Done when** you can fly corner to corner with no loading screens, visible gaps or stutters, memory stays level over a one-hour flight, and every runway can be landed on.

**Risk:** this is the biggest phase. Prove it with one extra region before making the rest. Phones are the limit, so test on a real one from the start.

## Phase 4: UI overhaul

**Goal:** a beginner is flying within a minute, and an enthusiast can find everything.

- **Main menu** built around *Fly*, *Hangar*, *Map*, *Challenges* and *School*, replacing today's fixed list.
- **Flight setup:** plane, place, time, weather and assist level on one screen, with a quick start.
- **Three HUD levels:** *Simple* (today's big friendly cards), *Pilot* (attitude, speed and altitude tapes, heading, trim), *Off*.
- **Better cockpits:** readable instruments for each plane, free look, working navigation display.
- **Controls:** rebind any key, gamepad and joystick setup, adjustable touch layout, tilt steering, sensitivity.
- **Flight school:** short lessons from first takeoff to crosswind landing and stall recovery.
- **Settings:** graphics quality, units, volume by type.
- **Accessibility:** scalable text, colour-blind-safe warnings, reduced motion, remappable holds.
- **More cameras:** free, fly-by, wing, and a photo mode.

**Done when** every screen works by touch, keyboard and gamepad on a small phone and a large monitor, and someone new can take off and land from the lessons alone.

**Risk:** clutter. *Simple* stays the default.

## Phase 5: Weather and time of day

- Sun, moon and stars at any hour, with terrain shadows that follow the sun.
- Night: runway and city lights, landing lights, lit cockpits.
- Clouds you can fly through, in layers, with real loss of visibility.
- Rain, snow, fog and storms, with matching wind, turbulence and runway grip.
- Rising air over sunny ground and along ridges, needed by the glider.
- Presets from *Calm morning* to *Storm*, plus sliders.

**Done when** any time and weather can be combined while keeping the target frame rate, and an instrument approach through low cloud can be flown to landing.

**Risk:** clouds are expensive to draw. Each quality level gets its own version, down to today's simple ones.

## Phase 6: Fast and unusual planes

| Plane | Character | New work |
| --- | --- | --- |
| **Glider** | No engine, lives on rising air | Towing or winch launch, airbrakes |
| **Floatplane** | Lands on water | Floats, waves, docks |
| **Turboprop** | Regional hauler, short runways | Turbine engine, reverse thrust, autopilot |
| **Jet trainer** | Fast, agile, high g | Jet engine lag, effects near the speed of sound |
| **Airliner** | Heavy, slow to respond | Large model, spoilers, autobrake, autoland |

Build in that order, since each step reuses the last. This brings the hangar to nine.

**Done when** each plane meets its performance targets and has at least one activity that suits it.

**Risk:** fast planes outrun tile loading. The jet trainer at full speed and low level is the test for phase 3's streaming.

## Phase 7: Career and challenges

- **Jobs:** mail, passengers, cargo, medical flights, search and rescue, firefighting.
- **Progress:** earn licences and planes. Everything is also unlocked in free flight, so nobody is locked out.
- **Challenges:** landing contest with a score, races, canyon runs, spot landings, engine failures. Bronze to gold medals.
- **Ghosts:** race your own best run.
- **Replays:** rewind the last few minutes from any camera, and share a run as a small file.
- **Logbook:** hours, landings, airfields visited, records.
- **Crash test playground:** choose plane, speed, angle and target.

**Done when** there are at least 20 activities across all regions, and progress survives updates and can be exported.

## Phase 8: Living world and extras

Pick these individually once phase 7 is out:

- Other aircraft in the circuit, boats, cars, birds.
- Simple radio calls and an air traffic control voice.
- Helicopter, which needs its own flight model.
- Custom liveries and a mission editor.
- VR headset support.
- Multiplayer. This is the only item that needs a server, so it brings running costs, moderation and privacy duties.

## Rules for every phase

- **Budgets:** first load stays near today's 3 MB. Target 60 frames a second on a typical laptop and 30 or better on a mid-range phone. Real device measurements are taken in phase 0, since none exist yet.
- **Offline keeps working** for anything already downloaded.
- **Nothing gets worse:** automatic flight tests and screenshots are compared before each release.
- **Saves carry forward** between versions.
- **Original or properly licensed assets only**, because the game is "all rights reserved".

## Decisions to make

Each has a default, so work can start without waiting.

| Decision | Default in this plan | Needed by |
| --- | --- | --- |
| Real places or invented ones | Invented archipelago | Phase 3 |
| How realistic by default | *Easy*, with realism optional | Phase 1 |
| Weapons or combat | None | Phase 6 |
| Main device to design for | Phone and laptop equally | Phase 0 |
| Where the live game is published | From this repo, same web address | Phase 0 |
| Single-file download | Keep, as a second larger build | Phase 0 |

## First steps

1. Re-run the art scripts and confirm they can recreate today's plane and island.
2. Record reference flights from the current version: takeoff, landing, ring course, stall.
3. Set up the tests and run them on every change.
4. Move the current plane into a data file.
5. Measure frame rate on a real phone and laptop.
