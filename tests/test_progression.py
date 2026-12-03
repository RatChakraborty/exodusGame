import math
from game import Game
from constants import (
    DT,
    MAX_LEVEL,
    MAX_HEALTH,
    PLAYER_START_X,
    ENEMY_START_X,
    ROUND_DURATION,
    PLAYING,
    VICTORY,
    DEFEAT,
    DRAW,
    CAMPAIGN_COMPLETE
)
from enemies.deterministic import DeterministicEnemy
from enemies.markov import MarkovEnemy
from enemies.adaptive_markov import AdaptiveMarkovEnemy


def defeatEnemy(game):
    for enemy in game.enemies:
        enemy.health = 0

    game.checkGameOver()


def defeatPlayer(game):
    game.player.health = 0
    game.checkGameOver()


def testInitialLevel():
    game = Game()

    assert game.level == 1
    assert len(game.enemies) == 1
    assert game.enemies[0].name == "Scout"
    assert isinstance(game.enemyPolicy, DeterministicEnemy)
    assert game.state == PLAYING


def testLoadLevelTwo():
    game = Game()
    game.loadLevel(2)

    assert game.level == 2
    assert len(game.enemies) == 1

    assert game.enemies[0].name == "Sentinel"
    assert type(game.enemyPolicy) is MarkovEnemy
    assert game.state == PLAYING
    assert game.isFinalLevel() is False


def testLoadLevelThree():
    game = Game()
    game.loadLevel(3)

    assert game.level == 3
    assert len(game.enemies) == 1
    assert game.enemies[0].name == "Overseer"
    assert isinstance(game.enemyPolicy, AdaptiveMarkovEnemy)
    assert game.state == PLAYING
    assert game.isFinalLevel() is True


def testLevelInitializationState():
    game = Game()

    for level in range(1, MAX_LEVEL + 1):
        game.loadLevel(level)
        enemy = game.enemies[0]

        assert game.player.health == MAX_HEALTH
        assert enemy.health == MAX_HEALTH
        assert game.player.x == PLAYER_START_X
        assert enemy.x == ENEMY_START_X
        assert math.isclose(game.remainingTime, ROUND_DURATION)
        assert math.isclose(game.elapsedTime, 0.0)
        assert game.state == PLAYING

        expectedFacing = 1 if game.player.x > enemy.x else -1
        assert enemy.facing == expectedFacing


def testInvalidLevelRejected():
    game = Game()

    invalidLevels = [-1, 0, MAX_LEVEL + 1, 100]
    for level in invalidLevels:
        try:
            game.loadLevel(level)
        except ValueError:
            pass
        else:
            raise AssertionError(
                f"ValueError not raised for level {level}"
            )


def testInvalidLevelPreservesState():
    game = Game()
    game.loadLevel(2)
    game.player.health = 70

    originalPlayer = game.player
    originalEnemy = game.enemies[0]
    originalPolicy = game.enemyPolicy

    originalState = game.getState()

    try:
        game.loadLevel(99)
    except ValueError:
        pass

    else:
        raise AssertionError("ValueError not raised")
    
    assert game.player is originalPlayer
    assert game.enemies[0] is originalEnemy
    assert game.enemyPolicy is originalPolicy
    assert game.getState() == originalState
    assert game.level == 2


def testAdvanceFromLevelOne():
    game = Game()
    defeatEnemy(game)

    assert game.state == VICTORY
    assert game.advanceLevel() is True
    assert game.level == 2
    assert game.enemies[0].name == "Sentinel"
    assert type(game.enemyPolicy) is MarkovEnemy
    assert game.state == PLAYING


def testAdvanceFromLevelTwo():
    game = Game()
    game.loadLevel(2)
    defeatEnemy(game)

    assert game.state == VICTORY
    assert game.advanceLevel() is True
    assert game.level == 3
    assert game.enemies[0].name == "Overseer"
    assert isinstance(game.enemyPolicy, AdaptiveMarkovEnemy)
    assert game.state == PLAYING


def testCannotAdvanceWhilePlaying():
    game = Game()

    originalPlayer = game.player
    originalEnemy = game.enemies[0]
    originalPolicy = game.enemyPolicy

    assert game.advanceLevel() is False
    assert game.level == 1
    assert game.state == PLAYING
    assert game.player is originalPlayer
    assert game.enemies[0] is originalEnemy
    assert game.enemyPolicy is originalPolicy


def testCannotAdvanceAfterDefeatOrDraw():
    for outcome in (DEFEAT, DRAW):
        game = Game()
        game.loadLevel(2)
        game.state = outcome

        assert game.advanceLevel() is False
        assert game.level == 2
        assert game.state == outcome


def testRestartAfterDefeat():
    game = Game()
    game.loadLevel(2)
    defeatPlayer(game)

    assert game.state == DEFEAT
    game.restartLevel()

    assert game.level == 2
    assert game.state == PLAYING
    assert game.player.health == MAX_HEALTH
    assert game.enemies[0].health == MAX_HEALTH
    assert game.enemies[0].name == "Sentinel"


def testRestartAfterDraw():
    game = Game()
    game.loadLevel(2)
    game.remainingTime = 0
    game.player.health = 50
    game.enemies[0].health = 50
    game.checkGameOver()

    assert game.state == DRAW
    game.restartLevel()

    assert game.level == 2
    assert game.state == PLAYING
    assert game.player.health == MAX_HEALTH
    assert game.enemies[0].health == MAX_HEALTH
    assert math.isclose(game.remainingTime, ROUND_DURATION)


def testRestartCreatesFreshObjects():
    game = Game()
    game.loadLevel(3)

    originalPlayer = game.player
    originalEnemy = game.enemies[0]
    originalPolicy = game.enemyPolicy

    game.update({}, DT)
    game.update({"right": True}, DT)

    assert originalPolicy.totalObservations >= 1
    game.restartLevel()

    assert game.player is not originalPlayer
    assert game.enemies[0] is not originalEnemy
    assert game.enemyPolicy is not originalPolicy

    newPolicy = game.enemyPolicy

    assert isinstance(newPolicy, AdaptiveMarkovEnemy)
    assert newPolicy.totalObservations == 0
    assert newPolicy.previousPlayerAction is None

    for row in newPolicy.transitionCounts:
        for count in row:
            assert count == 0

    assert game.level == 3


def testResetCampaign():
    game = Game()
    game.loadLevel(3)
    game.player.health = 30
    game.remainingTime = 15

    game.reset()

    assert game.level == 1
    assert game.enemies[0].name == "Scout"
    assert isinstance(game.enemyPolicy, DeterministicEnemy)
    assert game.player.health == MAX_HEALTH
    assert math.isclose(game.remainingTime, ROUND_DURATION)
    assert math.isclose(game.elapsedTime, 0.0)
    assert game.state == PLAYING


def testFinalLevelVictory():
    game = Game()
    game.loadLevel(3)
    defeatEnemy(game)

    assert game.state == CAMPAIGN_COMPLETE
    assert game.level == 3
    assert game.isFinalLevel() is True


def testFinalLevelTimeoutVictory():
    game = Game()
    game.loadLevel(3)
    game.player.health = 80
    game.enemies[0].health = 40
    game.remainingTime = 0

    game.checkGameOver()

    assert game.state == CAMPAIGN_COMPLETE
    assert game.level == 3


def testCannotAdvancePastFinalLevel():
    game = Game()
    game.loadLevel(3)
    defeatEnemy(game)
    originalState = game.getState()

    assert game.state == CAMPAIGN_COMPLETE
    assert game.advanceLevel() is False
    assert game.level == MAX_LEVEL
    assert game.getState() == originalState
    game.state = VICTORY

    assert game.advanceLevel() is False
    assert game.level == MAX_LEVEL


def testFullCampaignLifecycle():
    game = Game()

    assert game.level == 1
    assert game.state == PLAYING

    defeatEnemy(game)
    assert game.state == VICTORY
    assert game.advanceLevel() is True
    assert game.level == 2
    assert type(game.enemyPolicy) is MarkovEnemy
    defeatPlayer(game)

    assert game.state == DEFEAT
    game.restartLevel()

    assert game.level == 2
    assert game.state == PLAYING

    defeatEnemy(game)
    assert game.state == VICTORY
    assert game.advanceLevel() is True
    assert game.level == 3
    assert isinstance(game.enemyPolicy, AdaptiveMarkovEnemy)

    defeatEnemy(game)
    assert game.state == CAMPAIGN_COMPLETE
    assert game.advanceLevel() is False

    game.reset()
    assert game.level == 1
    assert game.state == PLAYING


def testAdaptiveLearningAtLevelThree():
    game = Game()
    game.loadLevel(3)
    policy = game.enemyPolicy

    assert isinstance(policy, AdaptiveMarkovEnemy)
    assert policy.totalObservations == 0

    game.update({}, DT)
    game.update({"right": True}, DT)

    assert policy.totalObservations == 1
    idleIndex = policy.PLAYER_ACTIONS.index("idle")
    movingIndex = policy.PLAYER_ACTIONS.index("moving")

    assert policy.transitionCounts[idleIndex][movingIndex] == 1


def testLevelStateSerialization():
    game = Game()
    cases = [
        (1, "Scout", "DeterministicEnemy"),
        (2, "Sentinel", "MarkovEnemy"),
        (3, "Overseer", "AdaptiveMarkovEnemy")
    ]

    for level, enemyName, policyName in cases:
        game.loadLevel(level)
        serialized = game.getState()
        assert serialized["level"] == level
        assert serialized["enemies"][0]["name"] == enemyName
        assert serialized["enemyPolicy"] == policyName
        assert serialized["state"] == PLAYING

    defeatEnemy(game)
    assert game.getState()["state"] == CAMPAIGN_COMPLETE


def runTests():
    tests = [
        testInitialLevel,
        testLoadLevelTwo,
        testLoadLevelThree,
        testLevelInitializationState,
        testInvalidLevelRejected,
        testInvalidLevelPreservesState,
        testAdvanceFromLevelOne,
        testAdvanceFromLevelTwo,
        testCannotAdvanceWhilePlaying,
        testCannotAdvanceAfterDefeatOrDraw,
        testRestartAfterDefeat,
        testRestartAfterDraw,
        testRestartCreatesFreshObjects,
        testResetCampaign,
        testFinalLevelVictory,
        testFinalLevelTimeoutVictory,
        testCannotAdvancePastFinalLevel,
        testFullCampaignLifecycle,
        testAdaptiveLearningAtLevelThree,
        testLevelStateSerialization
    ]

    passed = 0
    failed = 0

    print("=" * 55)
    print("EXODUS - CAMPAIGN PROGRESSION TEST SUITE")

    for test in tests:
        try:
            test()
            print(f"PASS: {test.__name__}")
            passed += 1

        except NotImplementedError:
            print(f"INCOMPLETE: {test.__name__}")
            failed += 1
        except Exception as error:
            print(f"FAIL: {test.__name__}: {error!r}")
            failed += 1

    print("=" * 55)

    print(f"Total tests: {len(tests)}")
    print(f"Passed:      {passed}")
    print(f"Failed:      {failed}")

    if failed == 0:
        print("ALL TESTS PASSED!")
    else:
        print("SOME TESTS FAILED OR INCOMPLETE!")
        raise SystemExit(1)

if __name__ == "__main__":
    runTests()