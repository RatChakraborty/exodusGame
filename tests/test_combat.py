
import math

from constants import *
from fighter import Fighter
from combat import *


# ==================================================
# SECTION 1: FIGHTER FUNDAMENTALS
# ==================================================

def testInitialization():
    player = Fighter("Player", -3.0)

    assert player.name == "Player"
    assert player.x == -3.0
    assert player.y == 0.0
    assert player.z == 0.0
    assert player.health == MAX_HEALTH
    assert player.speed == FIGHTER_SPEED
    assert player.facing == 1
    assert player.action == "idle"
    assert player.actionTime == 0.0
    assert not player.isBlocking
    assert not player.hasHit


def testRepresentation():
    player = Fighter("Player", -3.0)

    expected = f"Fighter(Player, health={MAX_HEALTH}, x=-3.0)"

    assert repr(player) == expected


def testIsAlive():
    player = Fighter("Player", 0)

    assert player.isAlive() is True

    player.health = 1
    assert player.isAlive() is True

    player.health = 0
    assert player.isAlive() is False


def testNormalDamage():
    player = Fighter("Player", 0)

    player.takeDamage(20)
    assert player.health == MAX_HEALTH - 20

    player.takeDamage(10)
    assert player.health == MAX_HEALTH - 30


def testBlockingDamage():
    player = Fighter("Player", 0)

    player.startBlock()
    player.takeDamage(20)

    expected = MAX_HEALTH - 20 * BLOCK_DAMAGE_MULTIPLIER

    assert math.isclose(player.health, expected)


def testHealthClamping():
    player = Fighter("Player", 0)

    player.takeDamage(MAX_HEALTH + 100)

    assert player.health == 0
    assert not player.isAlive()

    player.takeDamage(20)
    assert player.health == 0


# ==================================================
# SECTION 2: MOVEMENT AND FACING
# ==================================================

def testMovementRight():
    player = Fighter("Player", 0)

    player.move(1, 1)

    assert math.isclose(player.x, FIGHTER_SPEED)


def testMovementLeft():
    player = Fighter("Player", 0)

    player.move(-1, 1)

    assert math.isclose(player.x, -FIGHTER_SPEED)


def testStationaryMovement():
    player = Fighter("Player", 2.0)

    player.move(0, 1)

    assert player.x == 2.0


def testMovementTime():
    player = Fighter("Player", 0)

    player.move(1, 0.5)

    assert math.isclose(player.x, FIGHTER_SPEED * 0.5)


def testLeftBoundary():
    player = Fighter("Player", 0)

    player.move(-1, 100)

    expected = ARENA_MIN_X + FIGHTER_WIDTH / 2

    assert math.isclose(player.x, expected)


def testRightBoundary():
    player = Fighter("Player", 0)

    player.move(1, 100)

    expected = ARENA_MAX_X - FIGHTER_WIDTH / 2

    assert math.isclose(player.x, expected)


def testFaceOpponent():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 3)

    player.faceOpponent(enemy)
    assert player.facing == 1

    enemy.faceOpponent(player)
    assert enemy.facing == -1

    enemy.x = -3

    player.faceOpponent(enemy)
    assert player.facing == -1

    enemy.faceOpponent(player)
    assert enemy.facing == 1


def testFaceOpponentSamePosition():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 0)

    player.facing = -1
    player.faceOpponent(enemy)

    assert player.facing == -1


# ==================================================
# SECTION 3: ATTACK STATE MACHINE
# ==================================================

def testInitialAttackState():
    player = Fighter("Player", 0)

    assert not player.isAttacking()
    assert player.canAttack()
    assert not player.isBusy()
    assert not player.canHit()
    assert player.getAttackPhase() == "idle"


def testInvalidAttack():
    player = Fighter("Player", 0)

    assert player.startAttack("invalid") is False
    assert player.action == "idle"
    assert player.actionTime == 0.0


def testStartLightAttack():
    player = Fighter("Player", 0)

    assert player.startAttack("light") is True

    assert player.action == "light"
    assert player.isAttacking()
    assert player.isBusy()
    assert not player.canAttack()
    assert not player.hasHit
    assert player.actionTime == 0.0
    assert player.getAttackPhase() == "windup"


def testStartHeavyAttack():
    player = Fighter("Player", 0)

    assert player.startAttack("heavy") is True

    assert player.action == "heavy"
    assert player.isAttacking()
    assert player.getAttackPhase() == "windup"


def testOverlappingAttacks():
    player = Fighter("Player", 0)

    player.startAttack("light")

    assert player.startAttack("heavy") is False
    assert player.action == "light"


def testLightAttackPhases():
    player = Fighter("Player", 0)

    player.startAttack("light")

    # Windup
    player.update(LIGHT_WINDUP / 2)

    assert player.getAttackPhase() == "windup"
    assert not player.canHit()

    # Active
    player.update(LIGHT_WINDUP / 2 + LIGHT_ACTIVE / 2)

    assert player.getAttackPhase() == "active"
    assert player.canHit()

    # Recovery
    player.update(LIGHT_ACTIVE / 2 + LIGHT_RECOVERY / 2)

    assert player.getAttackPhase() == "recovery"
    assert not player.canHit()
    assert player.isBusy()

    # Completion
    player.update(LIGHT_RECOVERY)

    assert player.action == "idle"
    assert player.actionTime == 0.0
    assert not player.isAttacking()
    assert not player.isBusy()
    assert player.canAttack()


def testHeavyAttackPhases():
    player = Fighter("Player", 0)

    player.startAttack("heavy")

    # Windup
    player.update(HEAVY_WINDUP / 2)

    assert player.getAttackPhase() == "windup"
    assert not player.canHit()

    # Active
    player.update(HEAVY_WINDUP / 2 + HEAVY_ACTIVE / 2)

    assert player.getAttackPhase() == "active"
    assert player.canHit()

    # Recovery
    player.update(HEAVY_ACTIVE / 2 + HEAVY_RECOVERY / 2)

    assert player.getAttackPhase() == "recovery"
    assert not player.canHit()

    # Completion
    player.update(HEAVY_RECOVERY)

    assert player.action == "idle"
    assert player.actionTime == 0.0
    assert player.canAttack()


def testExactAttackCompletion():
    player = Fighter("Player", 0)

    player.startAttack("light")

    duration = LIGHT_WINDUP + LIGHT_ACTIVE + LIGHT_RECOVERY

    player.update(duration)

    assert player.action == "idle"
    assert player.actionTime == 0.0


def testHitTracking():
    player = Fighter("Player", 0)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert player.canHit()

    player.hasHit = True

    assert not player.canHit()


def testHitTrackingReset():
    player = Fighter("Player", 0)

    player.startAttack("light")
    player.hasHit = True

    player.update(2.0)

    assert player.startAttack("heavy")
    assert not player.hasHit


def testStartBlock():
    player = Fighter("Player", 0)

    assert player.startBlock() is True

    assert player.isBlocking
    assert player.action == "blocking"
    assert player.isBusy()
    assert not player.canAttack()


def testStopBlock():
    player = Fighter("Player", 0)

    player.startBlock()
    player.stopBlock()

    assert not player.isBlocking
    assert player.action == "idle"
    assert player.canAttack()


def testAttackWhileBlocking():
    player = Fighter("Player", 0)

    player.startBlock()

    assert player.startAttack("light") is False
    assert player.isBlocking
    assert player.action == "blocking"


def testBlockWhileAttacking():
    player = Fighter("Player", 0)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert player.startBlock() is False
    assert not player.isBlocking
    assert player.isAttacking()


def testStopBlockWhileAttacking():
    player = Fighter("Player", 0)

    player.startAttack("light")
    player.stopBlock()

    assert player.action == "light"
    assert player.isAttacking()


def testDefeatedFighter():
    player = Fighter("Player", 0)

    player.takeDamage(MAX_HEALTH)

    assert not player.isAlive()
    assert not player.canAttack()
    assert player.isBusy()
    assert player.startAttack("light") is False
    assert player.startBlock() is False
    assert player.canHit() is False


def testDefeatedDuringAttack():
    player = Fighter("Player", 0)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert player.canHit()

    player.takeDamage(MAX_HEALTH)

    assert not player.canHit()


def testIdleUpdate():
    player = Fighter("Player", 0)

    player.update(1.0)

    assert player.action == "idle"
    assert player.actionTime == 0.0


# ==================================================
# SECTION 4: COMBAT RESOLUTION
# ==================================================

def testDistance():
    player = Fighter("Player", -3)
    enemy = Fighter("Enemy", 3)

    assert getDistance(player, enemy) == 6
    assert getDistance(enemy, player) == 6

    enemy.x = -3

    assert getDistance(player, enemy) == 0


def testInFront():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    player.facing = 1
    assert isInFront(player, enemy)

    player.facing = -1
    assert not isInFront(player, enemy)

    enemy.x = -1
    assert isInFront(player, enemy)

    player.facing = 1
    assert not isInFront(player, enemy)


def testInFrontSamePosition():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 0)

    player.facing = 1
    assert not isInFront(player, enemy)

    player.facing = -1
    assert not isInFront(player, enemy)


def testAttackRange():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    assert not isInAttackRange(player, enemy)

    player.startAttack("light")

    enemy.x = LIGHT_RANGE / 2
    assert isInAttackRange(player, enemy)

    enemy.x = LIGHT_RANGE + 0.1
    assert not isInAttackRange(player, enemy)


def testExactAttackRange():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", LIGHT_RANGE)

    player.startAttack("light")

    assert isInAttackRange(player, enemy)


def testHeavyAttackRange():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", HEAVY_RANGE)

    player.startAttack("heavy")

    assert isInAttackRange(player, enemy)

    enemy.x = HEAVY_RANGE + 0.1

    assert not isInAttackRange(player, enemy)


def testAttackDuringWindup():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    player.startAttack("light")

    assert resolveAttack(player, enemy) is False
    assert enemy.health == MAX_HEALTH
    assert not player.hasHit


def testLightAttackDamage():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert resolveAttack(player, enemy) is True
    assert enemy.health == MAX_HEALTH - LIGHT_DAMAGE
    assert player.hasHit


def testHeavyAttackDamage():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    player.startAttack("heavy")
    player.update(HEAVY_WINDUP + HEAVY_ACTIVE / 2)

    assert resolveAttack(player, enemy) is True
    assert enemy.health == MAX_HEALTH - HEAVY_DAMAGE
    assert player.hasHit


def testRepeatedAttackDamage():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert resolveAttack(player, enemy)

    healthAfterHit = enemy.health

    for _ in range(10):
        assert not resolveAttack(player, enemy)

    assert enemy.health == healthAfterHit


def testBlockedAttack():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    enemy.startBlock()

    player.startAttack("heavy")
    player.update(HEAVY_WINDUP + HEAVY_ACTIVE / 2)

    assert resolveAttack(player, enemy)

    expected = (
        MAX_HEALTH -
        HEAVY_DAMAGE * BLOCK_DAMAGE_MULTIPLIER
    )

    assert math.isclose(enemy.health, expected)
    assert player.hasHit


def testAttackOutOfRange():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", LIGHT_RANGE + 1)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert not resolveAttack(player, enemy)
    assert enemy.health == MAX_HEALTH
    assert not player.hasHit


def testAttackFacingAway():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    player.facing = -1

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert not resolveAttack(player, enemy)
    assert enemy.health == MAX_HEALTH
    assert not player.hasHit


def testLeftwardAttack():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", -1)

    player.facing = -1

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert resolveAttack(player, enemy)
    assert enemy.health == MAX_HEALTH - LIGHT_DAMAGE


def testAttackDuringRecovery():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    player.startAttack("light")
    player.update(
        LIGHT_WINDUP + LIGHT_ACTIVE + LIGHT_RECOVERY / 2
    )

    assert not resolveAttack(player, enemy)
    assert enemy.health == MAX_HEALTH


def testAttackDefeatedEnemy():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    enemy.takeDamage(MAX_HEALTH)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert not resolveAttack(player, enemy)
    assert not player.hasHit


def testAttackByDefeatedFighter():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    player.takeDamage(MAX_HEALTH)

    assert not resolveAttack(player, enemy)
    assert enemy.health == MAX_HEALTH


def testEnemyEntersAttackRange():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", LIGHT_RANGE + 1)

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert not resolveAttack(player, enemy)
    assert not player.hasHit

    enemy.x = LIGHT_RANGE / 2

    assert resolveAttack(player, enemy)
    assert player.hasHit


def testLethalAttack():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 1)

    enemy.health = 1

    player.startAttack("light")
    player.update(LIGHT_WINDUP + LIGHT_ACTIVE / 2)

    assert resolveAttack(player, enemy)
    assert enemy.health == 0
    assert not enemy.isAlive()


# ==================================================
# SECTION 5: COLLISION DETECTION
# ==================================================

def testCollision():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 0.4)

    resolveCollision(player, enemy)

    assert math.isclose(
        getDistance(player, enemy), FIGHTER_WIDTH
    )

    assert math.isclose(player.x, -0.1)
    assert math.isclose(enemy.x, 0.5)


def testCollisionNoOverlap():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 2)

    resolveCollision(player, enemy)

    assert player.x == 0
    assert enemy.x == 2


def testCollisionExactlyTouching():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", FIGHTER_WIDTH)

    resolveCollision(player, enemy)

    assert player.x == 0
    assert enemy.x == FIGHTER_WIDTH


def testCollisionReversedOrder():
    player = Fighter("Player", 0.4)
    enemy = Fighter("Enemy", 0)

    resolveCollision(player, enemy)

    assert math.isclose(player.x, 0.5)
    assert math.isclose(enemy.x, -0.1)


def testCollisionSamePosition():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 0)

    resolveCollision(player, enemy)

    assert math.isclose(
        getDistance(player, enemy), FIGHTER_WIDTH
    )

    assert math.isclose(player.x, -FIGHTER_WIDTH / 2)
    assert math.isclose(enemy.x, FIGHTER_WIDTH / 2)


def testCollisionPreservesMidpoint():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 0.4)

    oldMidpoint = (player.x + enemy.x) / 2

    resolveCollision(player, enemy)

    newMidpoint = (player.x + enemy.x) / 2

    assert math.isclose(oldMidpoint, newMidpoint)


def testCollisionPreservesOtherAxes():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 0.4)

    resolveCollision(player, enemy)

    assert player.y == 0
    assert enemy.y == 0
    assert player.z == 0
    assert enemy.z == 0


def testRepeatedCollision():
    player = Fighter("Player", 0)
    enemy = Fighter("Enemy", 0.4)

    resolveCollision(player, enemy)

    oldPlayerX = player.x
    oldEnemyX = enemy.x

    for _ in range(10):
        resolveCollision(player, enemy)

    assert math.isclose(player.x, oldPlayerX)
    assert math.isclose(enemy.x, oldEnemyX)


# ==================================================
# TEST RUNNER
# ==================================================

def runAllTests():
    testGroups = {
        "Fighter fundamentals": [
            testInitialization,
            testRepresentation,
            testIsAlive,
            testNormalDamage,
            testBlockingDamage,
            testHealthClamping
        ],

        "Movement and facing": [
            testMovementRight,
            testMovementLeft,
            testStationaryMovement,
            testMovementTime,
            testLeftBoundary,
            testRightBoundary,
            testFaceOpponent,
            testFaceOpponentSamePosition
        ],

        "Attack state machine": [
            testInitialAttackState,
            testInvalidAttack,
            testStartLightAttack,
            testStartHeavyAttack,
            testOverlappingAttacks,
            testLightAttackPhases,
            testHeavyAttackPhases,
            testExactAttackCompletion,
            testHitTracking,
            testHitTrackingReset,
            testStartBlock,
            testStopBlock,
            testAttackWhileBlocking,
            testBlockWhileAttacking,
            testStopBlockWhileAttacking,
            testDefeatedFighter,
            testDefeatedDuringAttack,
            testIdleUpdate
        ],

        "Combat resolution": [
            testDistance,
            testInFront,
            testInFrontSamePosition,
            testAttackRange,
            testExactAttackRange,
            testHeavyAttackRange,
            testAttackDuringWindup,
            testLightAttackDamage,
            testHeavyAttackDamage,
            testRepeatedAttackDamage,
            testBlockedAttack,
            testAttackOutOfRange,
            testAttackFacingAway,
            testLeftwardAttack,
            testAttackDuringRecovery,
            testAttackDefeatedEnemy,
            testAttackByDefeatedFighter,
            testEnemyEntersAttackRange,
            testLethalAttack
        ],

        "Collision detection": [
            testCollision,
            testCollisionNoOverlap,
            testCollisionExactlyTouching,
            testCollisionReversedOrder,
            testCollisionSamePosition,
            testCollisionPreservesMidpoint,
            testCollisionPreservesOtherAxes,
            testRepeatedCollision
        ]
    }

    passed = 0
    failed = 0

    print("=" * 55)
    print("EXODUS - COMBAT ENGINE TEST SUITE")
    print("=" * 55)

    for group in testGroups:
        print(f"\n{group}")
        print("-" * 45)

        for test in testGroups[group]:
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

    print("\n" + "=" * 55)
    print(f"Total tests: {passed + failed}")
    print(f"Passed:      {passed}")
    print(f"Failed:      {failed}")
    print("=" * 55)

    if failed == 0:
        print("ALL TESTS PASSED!")
    else:
        print("SOME TESTS FAILED.")

    return failed == 0


if __name__ == "__main__":
    if not runAllTests():
        raise SystemExit(1)
