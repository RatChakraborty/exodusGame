# EXODUS

You are a robot fighting your way out of a hostile spacecraft, and three enemies stand between you and the exit.

**[Play it in your browser →](https://nexus-web-delta-wheat.vercel.app/arcade)**

EXODUS is a 2.5D fighting game built to test how far non-ML decision systems can go: two of its enemies choose their moves with Markov chains, one of which adapts to how you fight, and the third follows a fixed, deterministic policy. It was made as a term project for CMU's 15-112.

## The opponents

| Level | Enemy | How it decides |
| --- | --- | --- |
| 1 | Sentinel | Context-sensitive Markov chain |
| 2 | Overseer | Adaptive Markov chain that adjusts to your play |
| 3 | Scout | Deterministic policy: the same situation always gets the same response |

## Combat

You and every enemy share the same moves:

- **Light attack:** fast, low damage, short recovery.
- **Heavy attack:** more damage and reach, with a longer windup and recovery.
- **Block:** reduces incoming damage, but you can't attack while blocking.
- **Move:** close in or back off.

Every attack has windup, active and recovery phases, and fighters can't pass through each other. A round ends when one fighter is defeated or the timer runs out, in which case the one with more health wins.

## Controls

| Key | Action |
| --- | --- |
| A / D | Move |
| J | Light attack |
| K | Heavy attack |
| S | Block |
| P / Esc | Pause or resume |

The game also pauses when you switch to another tab.

## Features

- A three-level campaign, with statistics and a performance ranking at the end
- A 3D spacecraft arena with dynamic lighting, shadows and props
- A camera that zooms and moves to keep both fighters in view
- Animations for movement, attacks, idling and defeat, synced to each fighter's state
- Visual feedback: an energy shield when blocking, amber and red effects for light and heavy attacks, and a red flash with impact particles on a hit
- On-screen buttons for moving, attacking and blocking on touch devices
- A HUD with both fighters' health, the timer, the level and the opponent's name

## Run it locally

Requires Python 3 and Flask.

```bash
pip install -r requirements.txt
python main.py
```

Then open http://127.0.0.1:5000.

### Level select

Start the game with demo mode on, then open http://127.0.0.1:5000/?demo=1:

```bash
EXODUS_DEMO=1 python main.py
```

| Key | Action |
| --- | --- |
| 1 / 2 / 3 | Load the Sentinel, Overseer or Scout |
| N | Advance to the next level |
| R | Restart the current level |

### Tests

```bash
python -m tests.tests
```

## How it's built

- **Game logic (Python):** `game.py`, `fighter.py`, `combat.py` and `constants.py` run the simulation; `enemies/` holds the three decision policies.
- **Server:** `main.py` is a small Flask app that serves the page and exposes the game through a JSON API.
- **Front end (JavaScript):** `static/` uses three.js for the 3D scene, animations, effects, camera and HUD.

The design is described in [DESIGN.md](DESIGN.md).

## Credits

3D models and textures are from Quaternius's Modular Sci-Fi MegaKit, Sci-Fi Essentials Kit and Ultimate Space Kit (CC0). The player character is RobotExpressive by Tomás Laulhé, modified by Don McCurdy, from the three.js examples (CC0). Sources and references are listed in [citations](citations) and [static/assets/exemptions](static/assets/exemptions).
