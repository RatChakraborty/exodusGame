import math
from constants import *
from fighter import Fighter
from game import Game
from enemies.deterministic import DeterministicEnemy


# ==================================================
# DETERMINISTIC POLICY TESTS
# ==================================================

def testApproach():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 3)
    player = Fighter("Player", -3)

    assert policy.decide(enemy, player) == "approach"


def testLightAttack():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 0)
    player = Fighter("Player", LIGHT_RANGE / 2)

    assert policy.decide(enemy, player) == "light"


def testHeavyAttack():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 0)

    distance = (LIGHT_RANGE + HEAVY_RANGE) / 2
    player = Fighter("Player", distance)

    assert policy.decide(enemy, player) == "heavy"


def testExactLightRange():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 0)
    player = Fighter("Player", LIGHT_RANGE)

    assert policy.decide(enemy, player) == "light"


def testExactHeavyRange():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 0)
    player = Fighter("Player", HEAVY_RANGE)

    assert policy.decide(enemy, player) == "heavy"


def testBlockIncomingAttack():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 1)
    player = Fighter("Player", 0)

    player.startAttack("light")

    assert policy.decide(enemy, player) == "block"


def testDoNotBlockDistantAttack():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 3)
    player = Fighter("Player", 0)

    player.startAttack("light")

    assert policy.decide(enemy, player) == "approach"


def testAlreadyAttacking():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 1)
    player = Fighter("Player", 0)

    enemy.startAttack("heavy")

    assert policy.decide(enemy, player) == "idle"


def testDefeatedEnemy():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 1)
    player = Fighter("Player", 0)

    enemy.takeDamage(MAX_HEALTH)

    assert policy.decide(enemy, player) == "idle"


def testDefeatedPlayer():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 1)
    player = Fighter("Player", 0)

    player.takeDamage(MAX_HEALTH)

    assert policy.decide(enemy, player) == "idle"


def testDeterminism():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 1)
    player = Fighter("Player", 0)

    firstAction = policy.decide(enemy, player)

    for _ in range(100):
        assert policy.decide(enemy, player) == firstAction


# ==================================================
# GAME INTEGRATION TESTS
# ==================================================

def testEnemyApproachesPlayer():
    game = Game()

    enemy = game.enemies[0]
    oldDistance = abs(enemy.x - game.player.x)

    game.handleEnemyActions(DT)

    newDistance = abs(enemy.x - game.player.x)

    assert newDistance < oldDistance
    assert enemy.action == "moving"


def testEnemyApproachesFromLeft():
    game = Game()

    game.player.x = 3
    enemy = game.enemies[0]
    enemy.x = -3

    oldX = enemy.x

    game.handleEnemyActions(DT)

    assert enemy.x > oldX
    assert enemy.facing == 1


def testEnemyReleasesBlock():
    game = Game()

    game.player.x = 0
    enemy = game.enemies[0]
    enemy.x = 1

    game.player.startAttack("light")

    game.handleEnemyActions(DT)

    assert enemy.isBlocking

    game.player.update(2.0)

    game.handleEnemyActions(DT)

    assert not enemy.isBlocking
    assert enemy.isAttacking()


def testEnemyDamagesInactivePlayer():
    game = Game()

    # Simulate up to 15 seconds.
    for _ in range(TICK_RATE * 15):
        game.update({}, DT)

        if game.state != PLAYING:
            break

    assert game.player.health < MAX_HEALTH
    assert game.player.health >= 0


# ==================================================
# TEST RUNNER
# ==================================================

def runAllTests():
    tests = [
        testApproach,
        testLightAttack,
        testHeavyAttack,
        testExactLightRange,
        testExactHeavyRange,
        testBlockIncomingAttack,
        testDoNotBlockDistantAttack,
        testAlreadyAttacking,
        testDefeatedEnemy,
        testDefeatedPlayer,
        testDeterminism,
        testEnemyApproachesPlayer,
        testEnemyApproachesFromLeft,
        testEnemyReleasesBlock,
        testEnemyDamagesInactivePlayer
    ]

    passed = 0
    failed = 0

    print("=" * 50)
    print("EXODUS - ENEMY TEST SUITE")
    print("=" * 50)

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

    print("=" * 50)
    print(f"Total tests: {len(tests)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print("=" * 50)

    return failed == 0


if __name__ == "__main__":
    if not runAllTests():
        raise SystemExit(1)
