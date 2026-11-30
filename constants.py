# EXODUS game configuration

# Arena dimensions
ARENA_MIN_X = -8.0
ARENA_MAX_X = 8.0

# Fighter attributes
MAX_HEALTH = 100
FIGHTER_SPEED = 3.0
FIGHTER_WIDTH = 0.6
FIGHTER_HEIGHT = 1.8

# Simulation
TICK_RATE = 60
DT = 1 / TICK_RATE

# Light attack
LIGHT_DAMAGE = 8
LIGHT_RANGE = 1.2
LIGHT_WINDUP = 0.12
LIGHT_ACTIVE = 0.10
LIGHT_RECOVERY = 0.22

# Heavy attack
HEAVY_DAMAGE = 20
HEAVY_RANGE = 1.5
HEAVY_WINDUP = 0.40
HEAVY_ACTIVE = 0.15
HEAVY_RECOVERY = 0.65

#Defense
BLOCK_DAMAGE_MULTIPLIER = 0.2

#Attack Meanings
ATTACKS = {
    "light": {
        "damage": LIGHT_DAMAGE,
        "range": LIGHT_RANGE,
        "windup": LIGHT_WINDUP,
        "active": LIGHT_ACTIVE,
        "recovery": LIGHT_RECOVERY
    },
    "heavy": {
        "damage": HEAVY_DAMAGE,
        "range": HEAVY_RANGE,
        "windup": HEAVY_WINDUP,
        "active": HEAVY_ACTIVE,
        "recovery": HEAVY_RECOVERY
    }
}

# Round configuration
ROUND_DURATION = 99.0
PLAYER_START_X = -3.0
ENEMY_START_X = 3.0

# Game states
PLAYING = "playing"
VICTORY = "victory"
DEFEAT = "defeat"
DRAW = "draw"