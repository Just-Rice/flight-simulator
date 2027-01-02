# Expansion roadmap

Status: phases 0, 1 and 2 are live. Phase 3 is built, with the sailing aircraft carrier, and waits to go live. The 3D models for all later planes, cockpits, scenery and plants are made too (see `art/blender/README.md`).

The goal is to grow the game from one plane on one island to a hangar of distinct aircraft over an archipelago 25 times the size, with a flight model that makes each plane feel different, difficulty settings for every skill level, and a combat mode. It should still run in a browser, work offline, and be flyable by a beginner in the first minute.

## The phases at a glance

| Phase | What players get | Size | Needs |
| --- | --- | --- | --- |
| 0. Foundations | Settings and best times are remembered | M | – |
| 0b. Camera switching | Jump to any view with one key or tap, with smooth moves between them | S | – |
| 1. Physics and difficulty | Trim, wind, real stalls and spins, proper landing gear, difficulty settings | L | 0 |
| 2. Hangar, first 3 new planes | Bush plane, aerobatic plane, light twin | L | 1 |
| 3. Combat | Take off from an aircraft carrier for dogfights against six kinds of enemy | XL | 1, 2 |
| 4. The archipelago | 100 × 100 km map, 12 airfields, world map | XL | 0 |
| 5. UI overhaul | New menus, HUD, instruments, controls, flight school | L | 2, 4 |
| 6. Weather and time | Full day and night, clouds, rain, storms, turbulence | L | 1, 4 |
| 7. Fast and unusual planes | Glider, floatplane, turboprop, jet trainer, airliner | XL | 2, 4, 6 |
| 8. Career and challenges | Jobs, races, landing challenges, replays, combat campaign | L | 3, 5, 7 |
| 9. Living world and extras | Air traffic, radio, helicopter, a fleet of real airliners at true size; maybe multiplayer | open | 8 |

Every phase ends with a version worth releasing. Sizes are relative to each other, not time estimates.

**Why this order.** Physics comes before planes because every plane has to be tuned against the flight model, and changing it later would mean tuning them all again. Combat comes before the big map because propeller dogfights fit inside today's island, so it can arrive sooner. The map comes before jets because a jet would cross today's 20 km island in about 80 seconds. Camera switching depends on nothing else, so it can ship first. The full UI redesign waits until there are planes and places to choose from; until then each phase adds only the screens it needs.

## Where the game started

Measured before phase 0:

| Area | Before phase 0 | Why it matters |
| --- | --- | --- |
| Speed | Hands off, the plane settles at 87–88 knots at any power from 0 to 100% | There is no trim, so you can't set a cruise speed |
| Altitude | Full power climbs 1,068 ft/min near 3,000 m and also above 9,000 m | Air never thins, so there is no ceiling |
| Stall | Warns at 48 knots, then sinks nearly wings level even with assist off | No wing drop and no spins |
| Aircraft in flight | The flight model, crash effects and HUD all share one set of plane data, used in about 370 places | Enemies need each plane to have its own |
| Ground | One contact point under the plane, with separate rules on the ground | No separate wheels, tailwheels or floats |
| Planes | One, with its numbers spread through physics, HUD, cockpit, camera, lights and collision | A second plane can't simply be added |
| Model format | Positions stop at 6.55 m from the centre; this plane already reaches 5.55 m | Anything much bigger won't fit |
| Map | 20 × 20 km, 39% land, 2 runways, one height grid, one ground texture | Size is fixed throughout the code and shaders |
| Light | Terrain shadows are baked for two sun positions, day and sunset | A moving sun needs a new method |
| Saving | None | Settings and best times are lost on reload |
| Download | 2.9 MB in one file, about 2.2 MB compressed | World is about 840 KB of it, the plane about 640 KB |

Good news: the flight model already runs on its own outside the browser, so it can be tested automatically. The rendering (terrain detail levels, shadows, HDR, particles) is strong enough to extend rather than replace.

## Phase 0: Foundations

**Status:** live. Frame rate on a real phone and laptop still has to be measured.

**Goal:** make the rest possible without changing how the game plays.

- **Planes as data.** One definition per aircraft: mass, geometry, engine, gear, flaps, speeds for the HUD, cockpit view, lights, collision points, moving and breakable parts. Move today's plane into it first.
- **Many aircraft at once.** Each plane gets its own state, controls and damage, instead of the single shared one. Crash effects must also handle several wrecks. Combat and air traffic both depend on this.
- **World as data.** Airfields, rings, buildings and spawn points move out of code, and nothing assumes "airport 0 is home".
- **Bigger model format** with a scale per plane.
- **Loading on demand.** The first load stays small; other planes and map tiles are fetched when needed and kept for offline use.
- **Two builds from one source.** The website streams its data. A separate single-file download keeps the "open it offline" promise, and will be larger.
- **Saved data:** settings, best times, last plane, with a version number so later updates don't wipe it.
- **Automatic tests** for the flight model, the build, and a start-up check in a real browser.
- **One home for the live game.** Done: the site is now published straight from this repo's `main`, at the same web address.

**Done when** the game looks and flies the same as before, recorded test flights match the old version, and a dummy second plane loads from data alone.

**Risk, now cleared:** the art scripts might not have been able to recreate today's game. Those for the island, its ground paint, the plane, and the explosions and smoke have been re-run and give exactly today's files. The one gap is the trees: the step that packed them was never saved as a script.

## Step 0b: Camera switching

**Goal:** change view at any moment without thinking about it or losing control of the plane.

Today C steps through three views in a fixed order (chase, cockpit, tower), and each change is a hard cut. Going from tower back to cockpit takes two presses.

**The views**

| Key | View | Good for |
| --- | --- | --- |
| 1 | Chase | Everyday flying |
| 2 | Cockpit | Instruments and landing |
| 3 | Wing | Watching flaps, gear and scenery |
| 4 | Tail | Lining up with a runway |
| 5 | Fly-by | The plane passes a camera left ahead of it |
| 6 | Tower | Watching from the nearest airfield |

**Switching**

- **One press:** 1 to 6 goes straight to a view. C still steps to the next one, and Shift+C steps back.
- **Peek:** hold a number key to look through that view, let go to return to where you were.
- **Look around:** drag with the mouse or the right stick in any view, scroll to zoom. It drifts back to centre when you let go.
- **Touch:** tap *View* for the next one, or hold it for a strip of all six. Drag an empty part of the screen to look around and pinch to zoom.
- **Gamepad:** one button for next view, hold it and push the stick to pick one.

**How it should feel**

- The camera glides to its new place in about a third of a second. Fly-by and tower cut straight there, because a glide across the map would be disorienting. Reduced motion always cuts.
- Controls work the same in every view and keep responding during the move.
- The camera never ends up inside a hill, a building or the plane.
- Each plane remembers its last view. Crash and replay cameras hand back to it afterwards.

Every new plane file already lists where its chase, cockpit, wing, tail and belly cameras go, so the same keys work on all of them. The helicopter has no wing view, so its key 3 uses the belly camera.

**Done when** any view is one press or two taps away, switching ten times during a landing doesn't disturb the approach, and it works on keyboard, touch and gamepad.

**Later phases add to this:** a target camera in phase 3, a photo mode and free camera in phase 5, and replay cameras in phase 8.

## Phase 1: Physics engine and difficulty

**Status:** live. Still to do: try it on a real phone.

- Today's plane stalls at 54 knots (target 52), climbs 771 ft/min (730), reaches 123 knots (126) and 15,100 ft (14,000). All are within 10%.
- *Relaxed* and *Normal* keep the old flight model. The 24 recorded flights are identical on *Normal*.
- *Standard* is used on *Hard*: it holds the nose where you leave it, keeps the rudder tidy and won't spin.
- **Moved:** floats come with the floatplane in phase 7. Medals come with the challenges in phase 8; for now each difficulty has its own best ring time and best landing score.

**Goal:** forces come from the shape of the plane, not hand-set totals.

- **Wing in sections.** Lift and drag are worked out for about 20 strips across the wings, tail and body. Wing drop, spins, adverse yaw and ground effect then follow from the shape.
- **Real rotation:** moments of inertia, so a twin rolls slower than an aerobatic plane.
- **Engines and propellers:** power falls with altitude, slipstream over the tail, left-turning tendency, fuel that burns off and changes weight.
- **Atmosphere:** thinner air with height, steady wind, gusts.
- **Landing gear:** each wheel has its own spring, brake and grip. This replaces the separate ground rules and allows bounces, crosswind landings, tailwheels and floats.
- **Trim**, plus elevator, aileron and rudder forces that grow with speed.
- **Damage limits:** overspeed and over-stress, using the existing break-up effects.
- **Three handling levels:** *Easy* (today's feel), *Standard*, *Realistic*.

### Difficulty settings

One choice at the start sets everything, and *Custom* lets players change each line. *Normal* plays like today's game and is the default.

| Setting | Relaxed | Normal | Hard | Expert |
| --- | --- | --- | --- | --- |
| Handling | Easy, levels itself | Easy | Standard | Realistic |
| Hardest landing you survive | 1,400 ft/min | 1,080 ft/min (today) | 800 ft/min | 700 ft/min |
| Hits the plane survives | Nearly all | Most | Some | A few |
| On-screen help | Full, plus extra tips | Full | Warnings only | Only when a wing is about to break |
| Overspeed and over-stress | Off | Warning only | Damage | Damage |
| Fuel | Unlimited | Unlimited | Burns | Burns |
| Wind and gusts | None | None unless you turn it on | Moderate | As the weather sets |
| Engine failures | Never | Never | Rare | Possible |
| Score multiplier | ×0.5 | ×1 | ×1.5 | ×2 |

- Best times and medals are kept separately for each difficulty, so scores compare fairly.
- It can be lowered in the middle of a flight. The run then counts at the lower level.
- After several crashes in a row the game offers an easier setting, once, and never changes it by itself.
- Fuel, wind and damage appear as the physics behind them is finished. Combat adds its own lines in phase 3.

**Done when:**
- Stall speed, climb rate, top speed and ceiling are each within 10% of the targets set for the plane.
- A spin can be entered and recovered with the standard technique in *Realistic*, and can't happen in *Easy*.
- Takeoff, landing and the ring course are no harder in *Easy* than they are now.
- *Normal* difficulty matches today's landing limits (since phase 3 a hit past them is a knock or a crash landing first, and only then a wreck), and switching difficulty never needs a restart.
- The model stays stable at low frame rates and runs comfortably on a phone.

**Risk:** realistic can mean less fun. *Easy* is protected by the recorded flights from phase 0, and the old model stays available behind a switch until the new one is accepted.

## Phase 2: Hangar and first three planes

**Status:** live. Still to do: try it on a real phone.

- All four planes meet their target stall speed, climb, top speed, ceiling, roll rate and takeoff run within 10 to 15%. Each can be flown, and landed by the test pilot, at every difficulty level.
- Every plane spins both ways on *Expert* and recovers, and can't be made to spin on the easier levels.
- **Hangar:** turn a plane around, compare it with yours, choose one of five colours. Looking around doesn't end a paused flight.
- **Bush strip:** a 340 m dirt strip on Pine Island. The shortest stop counts.
- **Aerobatic box:** a roll, a loop, five seconds upside down, a half loop and a pull-through, each worth up to 100 points.
- **Emergency water landings:** added to this phase. Any plane can come down gently on water, skim to a stop and float. It can't take off again; that stays with the floatplane in phase 7.
- **One engine out:** added to this phase, because it is the best reason to fly a twin.
- **Size:** 700 to 900 KB per plane with its cockpit, loaded when it is chosen. That is over the 700 KB aim; the twin's model and paint are the largest part. The offline file grew from 3.0 to 6.2 MB.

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

## Phase 3: Combat

**Goal:** dogfights that are won by flying well, against enemies you can tell apart by how they fly.

Combat is a separate mode. Free flight, the ring course and the other modes stay peaceful.

### The aircraft carrier

Combat flights take off from an aircraft carrier in open sea, off the main islands.

- **It sails:** up to 18 knots into the wind, slower when the wind is strong, for 10 km. Planes standing on the deck move with it, and the speed of the ship and the wind over the deck shorten the takeoff.
- **Takeoff:** a launcher on the deck brings a plane up to speed if the deck is too short for its normal run.
- **Landing:** wires across the deck stop the plane, and a light beside the deck shows if you are too high or too low. If you miss the wires, add power and go around. Landing back on the ship repairs and rearms the plane.
- **Out of reach of the ship:** Home Field works too, and the emergency water landing is the last resort.
- **Help by difficulty:** on *Relaxed* the wires catch more easily and the approach has guide gates.
- **Where:** open sea off the main islands, 256 m long with a flat deck 17 m above the water and ten wires. It has its own two buttons in the menu, *Ship takeoff* and *Ship landing*.
- **Model:** made (`props/carrier`): open hangar, two side lifts, tower and funnel, gun turrets, working radars and approach light. Guide gates lead to the deck where the help on screen is full.

### Enemy aircraft

| Enemy | How it fights | How to beat it | Model |
| --- | --- | --- | --- |
| **Drone** | Flies straight, never shoots | Practice target | Trainer, repainted |
| **Scout** | Small, nimble, weak guns; runs when hurt | Cut off its escape | Aerobatic plane, repainted |
| **Fighter** | Balanced; turns with you | Use height and timing | New |
| **Interceptor** | Dives in fast, shoots, climbs away; turns badly | Dodge the pass, then turn inside it | New |
| **Gunship** | Tough and slow, with a rear gunner | Attack from below or ahead | Light twin, armed |
| **Bomber** | Heads for Home Field with escorts | Stop it before it arrives | New, large |
| **Ace** | A named rival in a fighter who uses every trick | Boss fight | Fighter, unique colours |

The player gets a **prop fighter** sharing the Fighter's model, and can also take the aerobatic plane with light guns. So the whole phase needs three new plane models, which are made already, and the carrier. Jet enemies follow in phase 7, along with the jet trainer.

### How enemies think

- They fly with the same controls and limits as the player: they can stall, overshoot and hit hills.
- Each has a pilot style (cautious, aggressive, team player) on top of its aircraft type.
- They choose between patrol, chase, attack, evade, regroup and retreat, and always avoid the ground and each other.
- They only react to what they could see, so attacking out of the sun or from behind works.
- Distant enemies use a simpler flight model to save processing time.

### Weapons and damage

- **Guns** first, with visible tracers, travel time and bullet drop. A lead marker shows where to aim.
- **Rockets** second, for bombers and ground targets. Guided missiles and flares wait for the jets.
- **Damage by part:** the plane is already split into 19 parts for crashes. Hits to a wing reduce its lift, hits to the engine cut power and trail smoke, and hits to the tail weaken control.
- Defeated pilots bail out by parachute. No blood, no real countries or insignia.

### Modes

1. **Target practice:** drones and balloons, with lessons.
2. **Dogfight:** choose enemy types and numbers, from one-on-one to four-on-four with wingmen.
3. **Waves:** survive growing groups, landing on the carrier or at Home Field to repair and rearm.
4. **Defend the field:** stop the bombers.
5. **Ace ladder:** beat five named rivals in turn.

### Combat difficulty

| Setting | Relaxed | Normal | Hard | Expert |
| --- | --- | --- | --- | --- |
| Enemy skill | Gentle turns, slow to react | Average | Sharp, works in pairs | Uses energy and teamwork well |
| Enemy reaction time | 1.5 s | 0.9 s | 0.5 s | 0.3 s |
| Enemies attacking you at once | 1 | 2 | 3 | No limit |
| Your aiming help | Strong, with lead marker | Light, with lead marker | Lead marker only | Plain gunsight |
| Damage you take | 40% | 70% | 100% | 100% |
| Ammunition | Unlimited | Generous | Realistic | Realistic |
| Enemy markers | Always | Always | Nearby only | None |

Harder enemies fly and aim better. They don't get extra health, faster planes or hidden information. These numbers are starting points to tune by playing.

### Controls and screen

- **Keyboard:** Space fires in the air and stays the brake on the ground. X launches rockets, T changes target, and holding Q keeps the camera on the target.
- **Touch:** a large FIRE button takes the brake's place in the air.
- **Gamepad:** right trigger fires.
- **On screen:** target marker with distance, arrows to enemies out of view, a hit marker, ammunition, and a damage outline of your plane.

### Build order

All seven steps are built.

1. The carrier, standing still: its model, taking off and landing on it.
2. Two aircraft flying at once, then a drone to chase.
3. Guns, hits and damage by part.
4. One enemy, the Fighter, until a one-on-one is fun.
5. Scout, Interceptor and Gunship, mostly from tuning and behaviour.
6. Bomber, Ace, wingmen and the remaining modes.
7. The carrier sails.

**Done when**
- A new player beats a Scout on *Relaxed* within a few tries, and *Expert* still tests a skilled one.
- Players can name the enemy type from how it flies, before reading its label.
- Enemies fly for an hour in automatic tests without hitting the ground on their own.
- Eight aircraft in one fight hold the target frame rate on a mid-range phone, with the carrier in view.
- The automatic test pilot takes off from the carrier and lands on it at every difficulty level, with the ship standing still and sailing.

**Checked by the automatic tests:** a simulated beginner with a keyboard beats the Scout on *Relaxed* in most tries; the enemies fly for more than an hour with both flight models without hitting anything; takeoffs and deck landings at every level, standing still and sailing.

**Still to confirm by playing:** how hard *Expert* feels to a skilled player, whether the enemies can be told apart by how they fly, and the frame rate with eight aircraft on a mid-range phone.

**Risk:** good enemy pilots are harder than good graphics. Step 4 is the checkpoint: if one-on-one isn't fun, fix that before adding anything else.

## Phase 4: The archipelago

**Goal:** a 100 × 100 km map, 25 times today's area. The current island stays in the middle, unchanged.

| Region | Landscape | Flying |
| --- | --- | --- |
| **Home Island** | Today's island | Learning, ring course |
| **Northern Range** | Snowy peaks, glaciers, fjords | Mountain strips, strong winds |
| **Capital** | City, harbour, bridges | International airport, night flying |
| **Volcano** | Crater, black sand, steam | Thermals, sightseeing |
| **Atolls** | Reefs, lagoons, small strips | Floatplanes, island hopping |
| **Dry South** | Canyons, mesas, desert | Canyon runs, low-level races |

- 12 airfields, from a 300 m dirt strip to an international airport. Reserve flat land there for a 3.6 km × 60 m runway, wide taxiways and large stands, because the biggest airliners in phase 9 can't be squeezed in later.
- Map split into tiles that load around the player, with low-detail versions of everything in the distance.
- Positions drawn relative to the camera, so graphics don't shake far from the centre.
- Roads, rivers, towns, harbours and landmarks that help you find your way by eye.
- Full-screen world map: pan, zoom, pick a start point, set a waypoint.

**Size:** at today's detail and mix of land and sea the whole map would be about 20 MB. Empty sea costs almost nothing, so more water brings that down. The website loads only nearby tiles and offers a "save whole map for offline" button.

**Done when** you can fly corner to corner with no loading screens, visible gaps or stutters, memory stays level over a one-hour flight, and every runway can be landed on.

**Risk:** this is the biggest phase. Prove it with one extra region before making the rest. Phones are the limit, so test on a real one from the start.

## Phase 5: UI overhaul

**Goal:** a beginner is flying within a minute, and an enthusiast can find everything.

- **Main menu** built around *Fly*, *Combat*, *Hangar*, *Map*, *Challenges* and *School*, replacing today's fixed list.
- **Flight setup:** plane, place, time, weather and difficulty on one screen, with a quick start.
- **Three HUD levels:** *Simple* (today's big friendly cards), *Pilot* (attitude, speed and altitude tapes, heading, trim), *Off*.
- **Better cockpits:** readable instruments for each plane, free look, working navigation display.
- **Controls:** rebind any key, gamepad and joystick setup, adjustable touch layout, tilt steering, sensitivity.
- **Flight school:** short lessons from first takeoff to crosswind landing and stall recovery.
- **Settings:** graphics quality, units, volume by type.
- **Accessibility:** scalable text, colour-blind-safe warnings, reduced motion, remappable holds.
- **More cameras:** a free camera and a photo mode, added to the views from step 0b.

**Done when** every screen works by touch, keyboard and gamepad on a small phone and a large monitor, and someone new can take off and land from the lessons alone.

**Risk:** clutter. *Simple* stays the default.

## Phase 6: Weather and time of day

- Sun, moon and stars at any hour, with terrain shadows that follow the sun.
- Night: runway and city lights, landing lights, lit cockpits.
- Clouds you can fly through, in layers, with real loss of visibility.
- Rain, snow, fog and storms, with matching wind, turbulence and runway grip.
- Rising air over sunny ground and along ridges, needed by the glider.
- Presets from *Calm morning* to *Storm*, plus sliders.

**Done when** any time and weather can be combined while keeping the target frame rate, and an instrument approach through low cloud can be flown to landing.

**Risk:** clouds are expensive to draw. Each quality level gets its own version, down to today's simple ones.

## Phase 7: Fast and unusual planes

| Plane | Character | New work |
| --- | --- | --- |
| **Glider** | No engine, lives on rising air | Truck launch (below), winch and aerotow, airbrakes |
| **Floatplane** | Lands on water and takes off again | Floats, waves, docks |
| **Turboprop** | Regional hauler, short runways | Turbine engine, reverse thrust, autopilot |
| **Jet trainer** | Fast, agile, high g | Jet engine lag, effects near the speed of sound |
| **Airliner** | Heavy, slow to respond | Large model, spoilers, autobrake, autoland |

**Getting the glider off the ground.** It has no engine, so a tow truck pulls it up to speed:

1. The glider starts on the runway with the truck ahead and the rope already attached. Press W, or tap *Launch*, and the truck takes up the slack and accelerates.
2. The player keeps the wings level with small stick movements. The truck watches the glider's airspeed and eases off by itself, so there is no speed to manage.
3. At about 45 knots the glider lifts off. Pulling back gently turns the truck's pull into height, like a kite.
4. Near the top a *Release* prompt appears. Space (once airborne) or a tap drops the rope. It also lets go by itself if the rope gets too steep, if the pull is too strong, or if the runway is running out.
5. The truck brakes, turns round and drives back for the next launch.

A rough simulation of a 450 kg glider on a 150 m rope gives lift-off after 10 seconds and 120 m, and release at about 140 m high after 26 seconds. The truck uses about 610 m, so it fits both of today's runways (1,400 and 900 m). That height gives nearly four minutes of gliding in still air, enough for a circuit.

For longer flights, two more launches reuse the same rope: a **winch** at the far end of the runway, and an **aerotow** behind the bush plane. On *Relaxed* difficulty the game keeps the wings level during the launch and releases for you. If the rope breaks low down, landing straight ahead has to be possible, which makes a good flight school lesson.

Build the planes in that order, since each step reuses the last. With the prop fighter from phase 3, this brings the hangar to ten.

**Combat additions:** a jet enemy, guided missiles and flares, and ground and sea targets such as patrol boats and anti-aircraft guns.

**Done when** each plane meets its performance targets and has at least one activity that suits it.

**Risk:** fast planes outrun tile loading. The jet trainer at full speed and low level is the test for phase 4's streaming.

## Phase 8: Career and challenges

- **Jobs:** mail, passengers, cargo, medical flights, search and rescue, firefighting.
- **Progress:** earn licences and planes. Everything is also unlocked in free flight, so nobody is locked out.
- **Combat campaign:** linked missions across the islands, including escort, interception and ground attack. Peaceful careers never require combat.
- **Challenges:** landing contest with a score, races, canyon runs, spot landings, engine failures. Bronze to gold medals.
- **Ghosts:** race your own best run.
- **Replays:** rewind the last few minutes from any camera, and share a run as a small file.
- **Logbook:** hours, landings, airfields visited, records.
- **Crash test playground:** choose plane, speed, angle and target.

**Done when** there are at least 20 activities across all regions, and progress survives updates and can be exported.

## Phase 9: Living world and extras

Pick these individually once phase 8 is out:

- Other aircraft in the circuit, boats, cars, birds.
- Simple radio calls and an air traffic control voice.
- Helicopter, which needs its own flight model.
- Custom liveries and a mission editor.
- VR headset support.
- Multiplayer. This is the only item that needs a server, so it brings running costs, moderation and privacy duties.
- The airliner fleet, described below.

### The airliner fleet

Real airliner types, each built at its true size, so they look right next to each other and next to the airport.

| Airliner | Length (m) | Wingspan (m) | Height (m) | Engines |
| --- | --- | --- | --- | --- |
| **Airbus A220-300** * | 38.7 | 35.1 | 11.5 | 2 |
| **Airbus A320neo** | 37.6 | 35.8 | 11.8 | 2 |
| **Boeing 737 MAX 8** | 39.5 | 35.9 | 12.3 | 2 |
| **Boeing 787-9** * | 62.8 | 60.1 | 17.0 | 2 |
| **Airbus A330-900** * | 63.7 | 64.0 | 16.8 | 2 |
| **Airbus A350-900** | 66.8 | 64.8 | 17.1 | 2 |
| **Boeing 777-300ER** | 73.9 | 64.8 | 18.5 | 2 |
| **Boeing 747-8** | 76.3 | 68.4 | 19.4 | 4 |
| **Airbus A380-800** | 72.7 | 79.8 | 24.1 | 4 |

Rows marked * still need checking against the manufacturer's airport planning documents. Use those documents for the outlines of all of them, not just these three numbers.

**Keeping everything in proportion**

- One unit in the game is one metre, for planes, buildings and vehicles alike. No plane is enlarged or shrunk to look better.
- `art/blender/check.py` compares each airliner with this table and fails if any dimension is more than 1% out.
- The airliner already made is 38.7 m long with a 35.2 m span, about the size of an A320 or 737. It becomes the starting point for the small ones.
- **The airport has to grow.** The hangar made so far is 39 m wide and 12.5 m tall, and the whole terminal is 66 m long, so an A380 is wider than the terminal is long. This step adds a long terminal with separate gates, a hangar for large aircraft, taller and double jet bridges, and bigger stairs, tugs and fuel trucks.
- **Runways and taxiways too.** An A380 at full weight needs about 3 km to take off. Plan for a 3.6 km × 60 m runway, 25 m taxiways and stands with at least 7.5 m clear on each side. Smaller airfields turn the big types away, or warn the player first.
- Each plane sets its own camera distance, pilot eye height, wheel positions and turning circle. Taxiing a 747 should feel very different from a 737.
- The hangar screen gets a *Compare sizes* view that lines up any planes side by side with a person and a car.

**Build order:** A320neo and 737 MAX 8 first, since they fit the airport as it is. Then the large airport pieces, the A350 and 777, the four-engined 747 and A380, and finally the rest. Wings, engines, wheels and cockpits are shared between types where the real ones are similar. Each plane is its own download of about 700 KB, fetched only when chosen.

**Done when** all nine pass the size check, park at a gate without touching anything, and can take off, land and taxi at the international airport.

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
| Real places or invented ones | Invented archipelago | Phase 4 |
| Default difficulty | *Normal*, which plays like today | Phase 1 |
| Combat style | Propeller dogfights first, jets later | Phase 3 |
| Combat tone | Invented sides, no blood, pilots bail out | Phase 3 |
| Main device to design for | Phone and laptop equally | Phase 0 |
| Single-file download | Keep, as a second larger build | Phase 0 |
| Real airliner names | Real type names with invented airlines and no maker's logos; check the makers' trademark rules before release | Phase 9 |

## First steps

1. Re-run the art scripts and confirm they can recreate today's plane and island.
2. Record reference flights from the current version: takeoff, landing, ring course, stall.
3. Set up the tests and run them on every change.
4. Move the current plane into a data file.
5. Measure frame rate on a real phone and laptop.
