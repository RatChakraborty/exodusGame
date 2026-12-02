import math
from collections import Counter
from fighter import Fighter
from game import Game
from enemies.markov import MarkovEnemy
from constants import LIGHT_RANGE, HEAVY_RANGE, DT


def createFighters(distance):
    enemy = Fighter("Sentinel", 0)
    player = Fighter("Player", distance)

    enemy.faceOpponent(player)
    player.faceOpponent(enemy)

    return enemy, player


def testInitialization():
    policy = MarkovEnemy(seed=42)

    assert policy.previousAction == "approach"
    assert policy.currentAction == "idle"
    assert policy.remainingTicks == 0


def testMatrixDimensions():
    policy = MarkovEnemy()

    assert len(policy.TRANSITION_MATRIX) == len(policy.ACTIONS)

    for row in policy.TRANSITION_MATRIX:
        assert len(row) == len(policy.ACTIONS)


def testMatrixRowSums():
    policy = MarkovEnemy()
    for row in policy.TRANSITION_MATRIX:
        assert math.isclose(sum(row), 1.0, abs_tol=1e-9)


def testNonnegativeWeights():
    policy = MarkovEnemy()
    for row in policy.TRANSITION_MATRIX:
        for weight in row:
            assert weight >= 0


def testTransitionRowSelection():
    policy = MarkovEnemy()
    for index, action in enumerate(policy.ACTIONS):
        policy.previousAction = action
        assert tuple(policy.getTransitionWeights()) == tuple(policy.TRANSITION_MATRIX[index])


def testAllActionsFeasible():
    policy = MarkovEnemy()

    enemy, player = createFighters(1.0)

    feasible = policy.getFeasibleActions(enemy, player)
    assert feasible == set(policy.ACTIONS)


def testLightAttackOutOfRange():
    policy = MarkovEnemy()

    enemy, player = createFighters(1.3)

    feasible = policy.getFeasibleActions(enemy, player)

    assert "light" not in feasible
    assert "heavy" in feasible
    assert "approach" in feasible
    assert "retreat" in feasible
    assert "block" in feasible


def testBothAttacksOutOfRange():
    policy = MarkovEnemy()
    enemy, player = createFighters(3.0)
    feasible = policy.getFeasibleActions(enemy, player)

    assert "light" not in feasible
    assert "heavy" not in feasible
    assert feasible == {"approach", "retreat", "block"}


def testExactRangeBoundaries():
    policy = MarkovEnemy()

    enemy, player = createFighters(LIGHT_RANGE)
    feasible = policy.getFeasibleActions(enemy, player)

    assert "light" in feasible
    assert "heavy" in feasible

    enemy, player = createFighters(HEAVY_RANGE)
    feasible = policy.getFeasibleActions(enemy, player)

    assert "heavy" in feasible
    assert "light" not in feasible


def testProbabilityNormalization():
    policy = MarkovEnemy()

    distances = [0.6, 1.0, 1.3, 1.5, 3.0, 6.0]

    for distance in distances:
        enemy, player = createFighters(distance)

        for previous in policy.ACTIONS:

            policy.previousAction = previous

            probabilities = policy.getProbabilities(enemy, player)

            assert len(probabilities) == 5

            for probability in probabilities:
                assert probability >= 0

            assert math.isclose(sum(probabilities), 1.0, abs_tol=1e-9)


def testMaskedProbabilities():
    policy = MarkovEnemy()

    enemy, player = createFighters(3.0)

    policy.previousAction = "approach"

    expected = [
        2 / 7,
        0,
        0,
        3 / 7,
        2 / 7
    ]

    actual = policy.getProbabilities(enemy, player)

    assert len(actual) == len(expected)

    for a, e in zip(actual, expected):
        assert math.isclose(a, e, abs_tol=1e-9)


def testZeroWeightFallback():
    policy = MarkovEnemy()

    enemy, player = createFighters(3.0)

    policy.TRANSITION_MATRIX = (
        (0, 0.5, 0.5, 0, 0),
    ) * 5

    expected = [
        1 / 3,
        0,
        0,
        1 / 3,
        1 / 3
    ]

    actual = policy.getProbabilities(enemy, player)

    assert len(actual) == len(expected)

    for a, e in zip(actual, expected):
        assert math.isclose(a, e, abs_tol=1e-9)


def testValidSampledAction():
    policy = MarkovEnemy(seed=42)

    probabilities = [
        0.10,
        0.40,
        0.25,
        0.15,
        0.10
    ]

    for _ in range(100):
        assert policy.sampleAction(probabilities) in policy.ACTIONS

    for _ in range(100):
        assert policy.sampleAction([1, 0, 0, 0, 0]) == "approach"


def testSeedReproducibility():
    policy1 = MarkovEnemy(seed=42)
    policy2 = MarkovEnemy(seed=42)

    probabilities = [
        0.10,
        0.40,
        0.25,
        0.15,
        0.10
    ]

    sequence1 = [policy1.sampleAction(probabilities) for _ in range(100)]
    sequence2 = [policy2.sampleAction(probabilities) for _ in range(100)]

    assert sequence1 == sequence2


def testSamplingDistribution():
    policy = MarkovEnemy(seed=42)

    probabilities = [
        0.10,
        0.40,
        0.25,
        0.15,
        0.10
    ]

    sampleCount = 10000
    tolerance = 0.02

    counts = Counter(
        policy.sampleAction(probabilities) for _ in range(sampleCount)
    )

    for action, expected in zip(policy.ACTIONS, probabilities):
        observed = counts[action] / sampleCount
        assert abs(observed - expected) <= tolerance


def testActionPersistence():
    policy = MarkovEnemy(seed=42)

    enemy, player = createFighters(3.0)

    policy.TRANSITION_MATRIX = (
        (1, 0, 0, 0, 0),
    ) * 5

    duration = policy.ACTION_DURATION["approach"]

    assert policy.decide(enemy, player) == "approach"
    assert policy.remainingTicks == duration - 1

    for step in range(1, duration):
        assert policy.decide(enemy, player) == "approach"
        assert policy.remainingTicks == duration - 1 - step

    assert policy.remainingTicks == 0


def testPersistenceExpiration():
    policy = MarkovEnemy(seed=42)

    enemy, player = createFighters(3.0)

    policy.TRANSITION_MATRIX = (
        (1, 0, 0, 0, 0),
    ) * 5

    duration = policy.ACTION_DURATION["approach"]

    assert policy.decide(enemy, player) == "approach"

    policy.TRANSITION_MATRIX = (
        (0, 0, 0, 0, 1),
    ) * 5

    for _ in range(duration - 1):
        assert policy.decide(enemy, player) == "approach"

    assert policy.decide(enemy, player) == "retreat"
    assert policy.previousAction == "retreat"
    assert policy.currentAction == "retreat"
    assert policy.remainingTicks == policy.ACTION_DURATION["retreat"] - 1


def testAttackPersistence():
    policy = MarkovEnemy(seed=42)

    enemy, player = createFighters(1.0)

    policy.TRANSITION_MATRIX = (
        (0, 1, 0, 0, 0),
    ) * 5

    assert policy.decide(enemy, player) == "light"
    assert policy.remainingTicks == 0

    enemy.startAttack("light")

    assert enemy.isAttacking() is True

    assert policy.decide(enemy, player) == "idle"
    assert policy.previousAction == "light"

    for _ in range(1000):
        if not enemy.isAttacking():
            break
        enemy.update(DT)

    assert not enemy.isAttacking()

    assert policy.decide(enemy, player) in policy.ACTIONS


def testDefeatedEnemy():
    policy = MarkovEnemy(seed=42)

    enemy, player = createFighters(1.0)

    enemy.takeDamage(10000)

    policy.currentAction = "approach"
    policy.remainingTicks = 10

    assert enemy.isAlive() is False
    assert policy.decide(enemy, player) == "idle"


def testDefeatedPlayer():
    policy = MarkovEnemy(seed=42)

    enemy, player = createFighters(1.0)

    player.takeDamage(10000)

    policy.currentAction = "approach"
    policy.remainingTicks = 10

    assert player.isAlive() is False
    assert policy.decide(enemy, player) == "idle"


def testAlreadyAttacking():
    policy = MarkovEnemy(seed=42)

    enemy, player = createFighters(1.0)

    enemy.startAttack("heavy")

    policy.currentAction = "retreat"
    policy.remainingTicks = 10

    assert enemy.isAttacking() is True
    assert policy.decide(enemy, player) == "idle"
    assert policy.remainingTicks == 10
    assert enemy.isAttacking() is True


def testMarkovGameIntegration():
    game = Game()

    policy = MarkovEnemy(seed=42)

    game.enemyPolicy = policy

    policy.TRANSITION_MATRIX = (
        (1, 0, 0, 0, 0),
    ) * 5

    enemy = game.enemies[0]

    initialDistance = abs(enemy.x - game.player.x)

    for _ in range(30):
        game.update({}, DT)

    newDistance = abs(enemy.x - game.player.x)

    assert newDistance < initialDistance

    assert enemy.isAlive()
    assert game.player.isAlive()

    assert game.state == "playing"

    state = game.getState()

    assert "MarkovEnemy" in state["enemyPolicy"]


def runTests():
    tests = [
        testInitialization,
        testMatrixDimensions,
        testMatrixRowSums,
        testNonnegativeWeights,
        testTransitionRowSelection,
        testAllActionsFeasible,
        testLightAttackOutOfRange,
        testBothAttacksOutOfRange,
        testExactRangeBoundaries,
        testProbabilityNormalization,
        testMaskedProbabilities,
        testZeroWeightFallback,
        testValidSampledAction,
        testSeedReproducibility,
        testSamplingDistribution,
        testActionPersistence,
        testPersistenceExpiration,
        testAttackPersistence,
        testDefeatedEnemy,
        testDefeatedPlayer,
        testAlreadyAttacking,
        testMarkovGameIntegration
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            print(f"PASS: {test.__name__}")
            passed += 1
        except Exception as error:
            print(f"FAIL: {test.__name__}: {error}")
            failed += 1

    print("=" * 55)
    print(f"Total tests: {len(tests)}")
    print(f"Passed:      {passed}")
    print(f"Failed:      {failed}")

    if failed == 0:
        print("ALL TESTS PASSED!")
    else:
        print("SOME TESTS FAILED!")
        raise SystemExit(1)


if __name__ == "__main__":
    runTests()