from game import Game
from constants import DT, PLAYING, VICTORY
from enemies.deterministic import DeterministicEnemy
from enemies.markov import MarkovEnemy
from enemies.adaptive_markov import AdaptiveMarkovEnemy


def createAdaptiveGame():
    game = Game()
    game.enemyPolicy = AdaptiveMarkovEnemy(seed=42)
    return game


def testInitialObservation():
    game = createAdaptiveGame()
    policy = game.enemyPolicy

    assert policy.previousPlayerAction is None
    game.update({}, DT)

    assert policy.previousPlayerAction == "idle"
    assert policy.totalObservations == 0

    for row in policy.transitionCounts:
        for count in row:
            assert count == 0


def testMovementObservation():
    game = createAdaptiveGame()
    policy = game.enemyPolicy

    game.update({}, DT)
    game.update({"right": True}, DT)

    assert policy.previousPlayerAction == "moving"
    assert policy.totalObservations == 1

    idleIndex = policy.PLAYER_ACTIONS.index("idle")
    movingIndex = policy.PLAYER_ACTIONS.index("moving")
    assert policy.transitionCounts[idleIndex][movingIndex] == 1


def testRepeatedMovementObservation():
    game = createAdaptiveGame()
    policy = game.enemyPolicy
    game.update({}, DT)

    for _ in range(30):
        game.update({"right": True}, DT)

    assert policy.previousPlayerAction == "moving"
    assert policy.totalObservations == 1

    idleIndex = policy.PLAYER_ACTIONS.index("idle")
    movingIndex = policy.PLAYER_ACTIONS.index("moving")

    assert policy.transitionCounts[idleIndex][movingIndex] == 1
    assert policy.transitionCounts[movingIndex][movingIndex] == 0

    total = sum(sum(row) for row in policy.transitionCounts)
    assert total == 1


def testLearningWhileEnemyAttacks():
    game = createAdaptiveGame()

    policy = game.enemyPolicy
    enemy = game.enemies[0]

    policy.TRANSITION_MATRIX = (
        (1, 0, 0, 0, 0),
    ) * 5

    game.update({}, DT)
    enemy.startAttack("heavy")

    assert enemy.isAttacking()
    game.update({"right": True}, DT)

    assert enemy.isAttacking()
    assert policy.previousPlayerAction == "moving"
    assert policy.totalObservations == 1

    idleIndex = policy.PLAYER_ACTIONS.index("idle")
    movingIndex = policy.PLAYER_ACTIONS.index("moving")

    assert policy.transitionCounts[idleIndex][movingIndex] == 1


def testNonAdaptivePolicyCompatibility():
    policies = [
        DeterministicEnemy(),
        MarkovEnemy(seed=42)
    ]

    for policy in policies:
        game = Game()

        game.enemyPolicy = policy
        initialX = game.player.x

        for _ in range(10):
            game.update({"right": True}, DT)

        assert game.player.x > initialX
        assert game.state == PLAYING
        assert game.enemyPolicy is policy


def testFinishedGameDoesNotLearn():
    game = createAdaptiveGame()
    policy = game.enemyPolicy
    game.update({}, DT)

    previousAction = policy.previousPlayerAction
    previousObservations = policy.totalObservations

    previousCounts = [
        row[:] for row in policy.transitionCounts
    ]

    game.state = VICTORY
    game.update({"right": True}, DT)

    assert policy.previousPlayerAction == previousAction
    assert policy.totalObservations == previousObservations
    assert policy.transitionCounts == previousCounts
    assert game.state == VICTORY


def runTests():
    tests = [
        testInitialObservation,
        testMovementObservation,
        testRepeatedMovementObservation,
        testLearningWhileEnemyAttacks,
        testNonAdaptivePolicyCompatibility,
        testFinishedGameDoesNotLearn
    ]

    passed = 0
    failed = 0

    print("=" * 55)
    print("EXODUS - LEARNING INTEGRATION TEST SUITE")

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
