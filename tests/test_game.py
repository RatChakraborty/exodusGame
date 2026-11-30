import math

from game import Game
from fighter import Fighter
from constants import *


class PassiveEnemy:
    def decide(self, enemy, player):
        return "idle"


def createTestGame():
    game = Game()
    game.enemyPolicy = PassiveEnemy()
    return game

def testInitialization():
    game = createTestGame()

    assert game.player.health == MAX_HEALTH
    assert len(game.enemies) == 1
    assert game.player.x == PLAYER_START_X
    assert game.enemies[0].x == ENEMY_START_X
    assert game.state == PLAYING
    assert game.remainingTime == ROUND_DURATION
    assert game.level == 1


def testLivingEnemies():
    game = createTestGame()

    game.enemies.append(Fighter("Enemy 2", 5))

    assert len(game.getLivingEnemies()) == 2

    game.enemies[0].takeDamage(MAX_HEALTH)

    assert len(game.getLivingEnemies()) == 1
    assert game.getLivingEnemies()[0] is game.enemies[1]


def testNearestEnemy():
    game = createTestGame()

    enemy2 = Fighter("Enemy 2", -4)
    game.enemies.append(enemy2)

    assert game.getNearestEnemy() is enemy2

    enemy2.takeDamage(MAX_HEALTH)

    assert game.getNearestEnemy() is game.enemies[0]


def testNoLivingEnemies():
    game = createTestGame()

    for enemy in game.enemies:
        enemy.takeDamage(MAX_HEALTH)

    assert game.getNearestEnemy() is None


def testPlayerMovementRight():
    game = createTestGame()

    oldX = game.player.x

    game.handlePlayerInput({"right": True}, DT)

    assert math.isclose(
        game.player.x,
        oldX + FIGHTER_SPEED * DT
    )


def testPlayerMovementLeft():
    game = createTestGame()

    oldX = game.player.x

    game.handlePlayerInput({"left": True}, DT)

    assert math.isclose(
        game.player.x,
        oldX - FIGHTER_SPEED * DT
    )


def testOpposingMovement():
    game = createTestGame()

    oldX = game.player.x

    game.handlePlayerInput({
        "left": True,
        "right": True
    }, DT)

    assert game.player.x == oldX


def testPlayerAttack():
    game = createTestGame()

    game.handlePlayerInput({"light": True}, DT)

    assert game.player.action == "light"
    assert game.player.isAttacking()


def testNoMovementDuringAttack():
    game = createTestGame()

    game.player.startAttack("light")
    oldX = game.player.x

    game.handlePlayerInput({"right": True}, DT)

    assert game.player.x == oldX


def testBlocking():
    game = createTestGame()

    game.handlePlayerInput({"block": True}, DT)

    assert game.player.isBlocking

    game.handlePlayerInput({"block": True}, DT)

    assert game.player.isBlocking

    game.handlePlayerInput({}, DT)

    assert not game.player.isBlocking


def testBlockPriority():
    game = createTestGame()

    game.handlePlayerInput({
        "light": True,
        "heavy": True,
        "block": True
    }, DT)

    assert game.player.isBlocking
    assert not game.player.isAttacking()


def testNoMovementDuringBlock():
    game = createTestGame()

    oldX = game.player.x

    game.handlePlayerInput({
        "right": True,
        "block": True
    }, DT)

    assert game.player.x == oldX


def testHeavyAttackPriority():
    game = createTestGame()

    game.handlePlayerInput({
        "light": True,
        "heavy": True
    }, DT)

    assert game.player.action == "heavy"


def testCombatIntegration():
    game = createTestGame()

    game.player.x = 0
    game.enemies[0].x = 1

    game.player.startAttack("light")
    game.player.update(
        LIGHT_WINDUP + LIGHT_ACTIVE / 2
    )

    game.resolveCombat()

    assert game.enemies[0].health == (
        MAX_HEALTH - LIGHT_DAMAGE
    )


def testEnemyAttack():
    game = createTestGame()

    game.player.x = 0
    enemy = game.enemies[0]

    enemy.x = 1
    enemy.faceOpponent(game.player)

    enemy.startAttack("heavy")
    enemy.update(
        HEAVY_WINDUP + HEAVY_ACTIVE / 2
    )

    game.resolveCombat()

    assert game.player.health == (
        MAX_HEALTH - HEAVY_DAMAGE
    )


def testCollisionIntegration():
    game = createTestGame()

    game.player.x = 0
    game.enemies[0].x = 0.4

    game.resolveCollisions()

    distance = abs(
        game.player.x - game.enemies[0].x
    )

    assert math.isclose(distance, FIGHTER_WIDTH)


def testVictory():
    game = createTestGame()

    for enemy in game.enemies:
        enemy.takeDamage(MAX_HEALTH)

    game.checkGameOver()

    assert game.state == VICTORY


def testDefeat():
    game = createTestGame()

    game.player.takeDamage(MAX_HEALTH)
    game.checkGameOver()

    assert game.state == DEFEAT


def testDraw():
    game = createTestGame()

    game.player.takeDamage(MAX_HEALTH)

    for enemy in game.enemies:
        enemy.takeDamage(MAX_HEALTH)

    game.checkGameOver()

    assert game.state == DRAW


def testTimeUpdate():
    game = createTestGame()

    game.update({}, DT)

    assert math.isclose(game.elapsedTime, DT)
    assert math.isclose(
        game.remainingTime,
        ROUND_DURATION - DT
    )


def testTimeoutVictory():
    game = createTestGame()

    game.remainingTime = 0
    game.enemies[0].takeDamage(20)

    game.checkGameOver()

    assert game.state == VICTORY


def testTimeoutDefeat():
    game = createTestGame()

    game.remainingTime = 0
    game.player.takeDamage(20)

    game.checkGameOver()

    assert game.state == DEFEAT


def testTimeoutDraw():
    game = createTestGame()

    game.remainingTime = 0

    game.checkGameOver()

    assert game.state == DRAW


def testFinishedGameDoesNotUpdate():
    game = createTestGame()

    game.state = VICTORY

    oldTime = game.remainingTime
    oldX = game.player.x

    game.update({"right": True}, DT)

    assert game.remainingTime == oldTime
    assert game.player.x == oldX


def testFullAttackCycle():
    game = createTestGame()

    game.player.x = 0
    game.enemies[0].x = 1

    game.update({"light": True}, DT)

    for _ in range(TICK_RATE):
        game.update({}, DT)

    assert game.enemies[0].health == (
        MAX_HEALTH - LIGHT_DAMAGE
    )

    assert game.player.action == "idle"

def testMovingState():
    game = createTestGame()

    game.handlePlayerInput({"right": True}, DT)
    assert game.player.action == "moving"

    game.handlePlayerInput({}, DT)
    assert game.player.action == "idle"


def testOpposingMovementState():
    game = createTestGame()
    oldX = game.player.x

    game.handlePlayerInput({
        "left": True,
        "right": True
    }, DT)

    assert game.player.x == oldX
    assert game.player.action == "idle"


def runAllTests():
    tests = [
        testInitialization,
        testLivingEnemies,
        testNearestEnemy,
        testNoLivingEnemies,
        testPlayerMovementRight,
        testPlayerMovementLeft,
        testOpposingMovement,
        testPlayerAttack,
        testNoMovementDuringAttack,
        testBlocking,
        testBlockPriority,
        testNoMovementDuringBlock,
        testHeavyAttackPriority,
        testCombatIntegration,
        testEnemyAttack,
        testCollisionIntegration,
        testVictory,
        testDefeat,
        testDraw,
        testTimeUpdate,
        testTimeoutVictory,
        testTimeoutDefeat,
        testTimeoutDraw,
        testFinishedGameDoesNotUpdate,
        testFullAttackCycle,
        testMovingState,
        testOpposingMovementState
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
