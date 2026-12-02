import math
from fighter import Fighter
from enemies.markov import MarkovEnemy
from enemies.adaptive_markov import AdaptiveMarkovEnemy


def createFighters(distance):
    enemy = Fighter("Overseer", 0)
    player = Fighter("Player", distance)

    enemy.faceOpponent(player)
    player.faceOpponent(enemy)

    return enemy, player


def observeSequence(policy, player, actions):
    for action in actions:

        player.action = action

        policy.observePlayer(player)


def testInitialization():
    policy = AdaptiveMarkovEnemy(seed=42)

    assert policy.previousPlayerAction is None
    assert policy.totalObservations == 0

    assert len(policy.transitionCounts) == 5

    for row in policy.transitionCounts:
        assert len(row) == 5

        for count in row:
            assert count == 0


def testInheritance():
    policy = AdaptiveMarkovEnemy(seed=42)

    assert isinstance(policy, MarkovEnemy)
    assert policy.previousAction == "approach"
    assert policy.currentAction == "idle"
    assert policy.remainingTicks == 0
    assert policy.ACTIONS == MarkovEnemy.ACTIONS


def testIndependentCountRows():
    policy1 = AdaptiveMarkovEnemy()
    policy2 = AdaptiveMarkovEnemy()

    policy1.transitionCounts[0][1] = 5

    assert policy1.transitionCounts[0][1] == 5

    for i, row in enumerate(policy1.transitionCounts):
        for j, count in enumerate(row):
            if (i, j) != (0, 1):
                assert count == 0

    for row in policy2.transitionCounts:
        for count in row:
            assert count == 0


def testFirstObservation():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    player.action = "moving"

    policy.observePlayer(player)

    assert policy.previousPlayerAction == "moving"
    assert policy.totalObservations == 0

    for row in policy.transitionCounts:
        for count in row:
            assert count == 0


def testRepeatedActionIgnored():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    observeSequence(policy, player, ["light"] * 60)

    assert policy.previousPlayerAction == "light"
    assert policy.totalObservations == 0

    for row in policy.transitionCounts:
        for count in row:
            assert count == 0


def testSingleTransition():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    observeSequence(policy, player, ["moving", "light"])

    moving = policy.PLAYER_ACTIONS.index("moving")
    light = policy.PLAYER_ACTIONS.index("light")

    assert policy.transitionCounts[moving][light] == 1
    assert policy.transitionCounts[light][moving] == 0
    assert policy.totalObservations == 1
    assert policy.previousPlayerAction == "light"


def testMultipleTransitions():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    actions = ["idle", "moving", "light", "heavy", "blocking"]

    observeSequence(policy, player, actions)

    index = policy.PLAYER_ACTIONS.index

    assert policy.transitionCounts[index("idle")][index("moving")] == 1
    assert policy.transitionCounts[index("moving")][index("light")] == 1
    assert policy.transitionCounts[index("light")][index("heavy")] == 1
    assert policy.transitionCounts[index("heavy")][index("blocking")] == 1

    assert policy.totalObservations == 4
    assert sum(sum(row) for row in policy.transitionCounts) == 4
    assert policy.previousPlayerAction == "blocking"


def testRepeatedTransitionsAccumulate():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    actions = ["moving", "light", "moving", "light", "moving", "light"]

    observeSequence(policy, player, actions)

    moving = policy.PLAYER_ACTIONS.index("moving")
    light = policy.PLAYER_ACTIONS.index("light")

    assert policy.transitionCounts[moving][light] == 3
    assert policy.transitionCounts[light][moving] == 2
    assert policy.totalObservations == 5
    assert sum(sum(row) for row in policy.transitionCounts) == 5


def testInvalidActionIgnored():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    player.action = "invalid"

    policy.observePlayer(player)

    assert policy.previousPlayerAction is None
    assert policy.totalObservations == 0

    observeSequence(policy, player, ["moving", "invalid", "heavy"])

    moving = policy.PLAYER_ACTIONS.index("moving")
    heavy = policy.PLAYER_ACTIONS.index("heavy")

    assert policy.transitionCounts[moving][heavy] == 1
    assert policy.totalObservations == 1
    assert policy.previousPlayerAction == "heavy"


def testInitialUniformDistribution():
    policy = AdaptiveMarkovEnemy()

    expected = [0.2, 0.2, 0.2, 0.2, 0.2]

    actual = policy.getPlayerProbabilities()

    assert len(actual) == len(expected)

    for a, e in zip(actual, expected):
        assert math.isclose(a, e, abs_tol=1e-9)


def testUnobservedRowUniform():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    observeSequence(policy, player, ["moving", "light"])

    assert policy.previousPlayerAction == "light"
    assert policy.totalObservations == 1

    actual = policy.getPlayerProbabilities()

    assert len(actual) == 5

    for probability in actual:
        assert math.isclose(probability, 0.2, abs_tol=1e-9)


def testLaplaceSmoothing():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    actions = [
        "moving",
        "heavy",
        "moving",
        "heavy",
        "moving",
        "heavy",
        "moving"
    ]

    observeSequence(policy, player, actions)

    expected = [0.125, 0.125, 0.125, 0.5, 0.125]
    assert policy.previousPlayerAction == "moving"

    actual = policy.getPlayerProbabilities()
    assert len(actual) == len(expected)

    for a, e in zip(actual, expected):
        assert math.isclose(a, e, abs_tol=1e-9)


def testLearnedProbabilityNormalization():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    actions = [
        "idle",
        "moving",
        "light",
        "heavy",
        "blocking",
        "moving",
        "heavy",
        "moving",
        "light",
        "blocking",
        "idle"
    ]

    for action in actions:
        observeSequence(policy, player, [action])

        probabilities = policy.getPlayerProbabilities()

        assert len(probabilities) == 5

        for probability in probabilities:
            assert probability > 0
            assert probability <= 1

        assert math.isclose(sum(probabilities), 1.0, abs_tol=1e-9)


def testCounterMatrixDimensions():
    policy = AdaptiveMarkovEnemy()

    assert len(policy.COUNTER_MATRIX) == len(policy.PLAYER_ACTIONS)

    for row in policy.COUNTER_MATRIX:
        assert len(row) == len(policy.ACTIONS)


def testCounterMatrixValidity():
    policy = AdaptiveMarkovEnemy()

    for row in policy.COUNTER_MATRIX:

        for weight in row:
            assert weight >= 0

        assert math.isclose(sum(row), 1.0, abs_tol=1e-9)


def testUniformCounterDistribution():
    policy = AdaptiveMarkovEnemy()

    expected = [0.22, 0.15, 0.21, 0.23, 0.19]

    actual = policy.getCounterProbabilities()

    assert len(actual) == len(expected)

    for a, e in zip(actual, expected):
        assert math.isclose(a, e, abs_tol=1e-9)

    assert math.isclose(sum(actual), 1.0, abs_tol=1e-9)


def testCounterMatrixMultiplication():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    observeSequence(
        policy,
        player,
        [
            "moving",
            "heavy",
            "moving",
            "heavy",
            "moving",
            "heavy",
            "moving"
        ]
    )

    expected = [0.15625, 0.15, 0.15, 0.29375, 0.25]

    actual = policy.getCounterProbabilities()

    assert len(actual) == len(expected)

    for a, e in zip(actual, expected):
        assert math.isclose(a, e, abs_tol=1e-9)

    assert math.isclose(sum(actual), 1.0, abs_tol=1e-9)


def testInitialAdaptationStrength():
    policy = AdaptiveMarkovEnemy()

    assert policy.getAdaptationStrength() == 0.0


def testAdaptationStrengthGrowth():
    policy = AdaptiveMarkovEnemy()

    cases = [
        (0, 0.0),
        (5, 0.1625),
        (10, 0.325),
        (15, 0.4875),
        (20, 0.65)
    ]

    for count, expected in cases:
        policy.totalObservations = count

        assert math.isclose(
            policy.getAdaptationStrength(),
            expected,
            abs_tol=1e-9
        )


def testAdaptationStrengthCap():
    policy = AdaptiveMarkovEnemy()

    observationCounts = [20, 21, 50, 100, 1000]

    for count in observationCounts:

        policy.totalObservations = count

        strength = policy.getAdaptationStrength()

        assert math.isclose(strength, policy.MAX_ADAPTATION, abs_tol=1e-9)
        assert strength <= policy.MAX_ADAPTATION + 1e-12


def testNoAdaptationMatchesFixedPolicy():
    fixed = MarkovEnemy(seed=42)
    adaptive = AdaptiveMarkovEnemy(seed=42)

    for action in fixed.ACTIONS:

        fixed.previousAction = action
        adaptive.previousAction = action

        fixedWeights = fixed.getTransitionWeights()
        adaptiveWeights = adaptive.getTransitionWeights()

        assert len(fixedWeights) == len(adaptiveWeights)

        for f, a in zip(fixedWeights, adaptiveWeights):
            assert math.isclose(f, a, abs_tol=1e-9)


def testBlendedTransitionWeights():
    policy = AdaptiveMarkovEnemy()

    enemy, player = createFighters(1.0)

    actions = ["moving", "heavy"] * 10
    actions.append("moving")

    observeSequence(policy, player, actions)

    policy.previousAction = "approach"

    expected = [
        0.10433333333333333,
        0.2375,
        0.15466666666666667,
        0.27566666666666667,
        0.22783333333333333
    ]

    assert policy.totalObservations == 20
    assert math.isclose(policy.getAdaptationStrength(), 0.65, abs_tol=1e-9)

    actual = policy.getTransitionWeights()
    assert len(actual) == len(expected)

    for a, e in zip(actual, expected):
        assert math.isclose(a, e, abs_tol=1e-9)

    assert math.isclose(sum(actual), 1.0, abs_tol=1e-9)


def testAdaptiveFeasibilityMasking():
    policy = AdaptiveMarkovEnemy(seed=42)

    enemy, player = createFighters(3.0)

    actions = ["moving", "heavy"] * 10
    actions.append("moving")

    observeSequence(policy, player, actions)

    probabilities = policy.getProbabilities(enemy, player)

    light = policy.ACTIONS.index("light")
    heavy = policy.ACTIONS.index("heavy")

    assert len(probabilities) == 5
    assert probabilities[light] == 0
    assert probabilities[heavy] == 0

    for probability in probabilities:
        assert probability >= 0

    assert math.isclose(sum(probabilities), 1.0, abs_tol=1e-9)

    for _ in range(100):
        assert policy.sampleAction(probabilities) not in ("light", "heavy")


def testLearnedHeavyAttackResponse():
    fixed = MarkovEnemy(seed=42)
    adaptive = AdaptiveMarkovEnemy(seed=42)

    enemy, player = createFighters(1.0)

    fixed.previousAction = "approach"
    adaptive.previousAction = "approach"

    actions = ["moving", "heavy"] * 30
    actions.append("moving")

    observeSequence(adaptive, player, actions)

    playerProbabilities = adaptive.getPlayerProbabilities()

    heavyIndex = adaptive.PLAYER_ACTIONS.index("heavy")

    assert playerProbabilities[heavyIndex] == max(playerProbabilities)

    fixedProbabilities = fixed.getProbabilities(enemy, player)
    adaptiveProbabilities = adaptive.getProbabilities(enemy, player)

    block = adaptive.ACTIONS.index("block")
    retreat = adaptive.ACTIONS.index("retreat")
    heavy = adaptive.ACTIONS.index("heavy")

    assert adaptiveProbabilities[block] > fixedProbabilities[block]
    assert adaptiveProbabilities[retreat] > fixedProbabilities[retreat]
    assert adaptiveProbabilities[heavy] < fixedProbabilities[heavy]


def testDifferentPatternsProduceDifferentPolicies():
    aggressive = AdaptiveMarkovEnemy(seed=42)
    defensive = AdaptiveMarkovEnemy(seed=42)

    enemy, player = createFighters(1.0)

    aggressiveActions = ["moving", "heavy"] * 30
    aggressiveActions.append("moving")

    observeSequence(aggressive, player, aggressiveActions)

    defensiveActions = ["moving", "blocking"] * 30
    defensiveActions.append("moving")

    observeSequence(defensive, player, defensiveActions)

    aggressive.previousAction = "approach"
    defensive.previousAction = "approach"

    assert aggressive.totalObservations == defensive.totalObservations
    assert math.isclose(
        aggressive.getAdaptationStrength(),
        defensive.getAdaptationStrength(),
        abs_tol=1e-9
    )

    aggressivePlayer = aggressive.getPlayerProbabilities()
    defensivePlayer = defensive.getPlayerProbabilities()

    assert aggressivePlayer != defensivePlayer
    aggressiveProbabilities = aggressive.getProbabilities(enemy, player)
    defensiveProbabilities = defensive.getProbabilities(enemy, player)

    block = aggressive.ACTIONS.index("block")
    heavy = aggressive.ACTIONS.index("heavy")

    assert aggressiveProbabilities[block] > defensiveProbabilities[block]
    assert defensiveProbabilities[heavy] > aggressiveProbabilities[heavy]
    assert aggressiveProbabilities != defensiveProbabilities


def runTests():
    tests = [
        testInitialization,
        testInheritance,
        testIndependentCountRows,
        testFirstObservation,
        testRepeatedActionIgnored,
        testSingleTransition,
        testMultipleTransitions,
        testRepeatedTransitionsAccumulate,
        testInvalidActionIgnored,
        testInitialUniformDistribution,
        testUnobservedRowUniform,
        testLaplaceSmoothing,
        testLearnedProbabilityNormalization,
        testCounterMatrixDimensions,
        testCounterMatrixValidity,
        testUniformCounterDistribution,
        testCounterMatrixMultiplication,
        testInitialAdaptationStrength,
        testAdaptationStrengthGrowth,
        testAdaptationStrengthCap,
        testNoAdaptationMatchesFixedPolicy,
        testBlendedTransitionWeights,
        testAdaptiveFeasibilityMasking,
        testLearnedHeavyAttackResponse,
        testDifferentPatternsProduceDifferentPolicies
    ]

    passed = 0
    failed = 0

    print("=" * 55)
    print("EXODUS - ADAPTIVE MARKOV ENEMY TEST SUITE")
    print("=" * 55)

    for test in tests:
        try:
            test()
            print(f"PASS: {test.__name__}")
            passed += 1

        except NotImplementedError:
            print(f"INCOMPLETE: {test.__name__}")
            failed += 1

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
        print("SOME TESTS FAILED OR INCOMPLETE!")
        raise SystemExit(1)


if __name__ == "__main__":
    runTests()