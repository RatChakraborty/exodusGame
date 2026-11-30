
import json
import math

from game import Game
from fighter import Fighter
from constants import *


def testFighterState():
    fighter = Fighter("Player", -3.0)
    state = fighter.getState()

    assert state["name"] == "Player"
    assert state["x"] == -3.0
    assert state["y"] == 0.0
    assert state["z"] == 0.0
    assert state["health"] == MAX_HEALTH
    assert state["maxHealth"] == MAX_HEALTH
    assert state["facing"] == 1
    assert state["action"] == "idle"
    assert state["attackPhase"] == "idle"
    assert state["actionTime"] == 0.0
    assert state["isBlocking"] is False
    assert state["isAlive"] is True


def testFighterAttackState():
    fighter = Fighter("Player", 0)
    fighter.startAttack("light")

    fighter.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    state = fighter.getState()

    assert state["action"] == "light"
    assert state["attackPhase"] == "active"


def testFighterDefeatedState():
    fighter = Fighter("Player", 0)
    fighter.takeDamage(MAX_HEALTH)

    state = fighter.getState()

    assert state["health"] == 0
    assert state["isAlive"] is False


def testGameState():
    game = Game()
    state = game.getState()

    assert state["level"] == 1
    assert state["state"] == PLAYING
    assert state["remainingTime"] == ROUND_DURATION
    assert state["elapsedTime"] == 0.0

    assert isinstance(state["player"], dict)
    assert isinstance(state["enemies"], list)

    assert len(state["enemies"]) == 1

    assert state["enemyPolicy"] == "DeterministicEnemy"


def testJSONSerialization():
    game = Game()

    state = game.getState()

    encoded = json.dumps(state)
    decoded = json.loads(encoded)

    assert decoded == state


def testUpdatedGameState():
    game = Game()

    game.update({"right": True}, DT)

    state = game.getState()

    assert math.isclose(state["elapsedTime"], DT)

    assert math.isclose(
        state["player"]["x"],
        PLAYER_START_X + FIGHTER_SPEED * DT
    )


def testDefeatedEnemiesIncluded():
    game = Game()

    game.enemies[0].takeDamage(MAX_HEALTH)

    state = game.getState()

    assert len(state["enemies"]) == 1
    assert state["enemies"][0]["isAlive"] is False


def testReset():
    game = Game()

    game.player.takeDamage(50)
    game.remainingTime = 20
    game.elapsedTime = 79
    game.state = DEFEAT

    game.reset()

    assert game.player.health == MAX_HEALTH
    assert game.player.x == PLAYER_START_X
    assert game.remainingTime == ROUND_DURATION
    assert game.elapsedTime == 0.0
    assert game.state == PLAYING


def runAllTests():
    tests = [
        testFighterState,
        testFighterAttackState,
        testFighterDefeatedState,
        testGameState,
        testJSONSerialization,
        testUpdatedGameState,
        testDefeatedEnemiesIncluded,
        testReset
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
            print(f"PASS: {test.__name__}")

        except AssertionError:
            failed += 1
            print(f"FAIL: {test.__name__}")

        except Exception as error:
            failed += 1
            print(f"ERROR: {test.__name__}: {error}")

    print("-" * 50)
    print(f"Total tests: {len(tests)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    return failed == 0


if __name__ == "__main__":
    if not runAllTests():
        raise SystemExit(1)
