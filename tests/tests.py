import json
import math

from constants import *
from fighter import Fighter
from combat import getDistance, isInFront, isInAttackRange, resolveAttack, resolveCollision
from game import Game
from enemies.deterministic import DeterministicEnemy
from enemies.markov import MarkovEnemy
from enemies.adaptive_markov import AdaptiveMarkovEnemy
from main import app, game as apiGame, games, MAX_GAMES


def close(a, b):
    return math.isclose(a, b, abs_tol=1e-9)


def defeatEnemy(game):
    for enemy in game.enemies:
        enemy.health = 0
    game.checkGameOver()


def defeatPlayer(game):
    game.player.health = 0
    game.checkGameOver()


# Fighter and combat (7 tests)
def testHealth():
    fighter = Fighter("Player", 0)
    assert fighter.health == MAX_HEALTH and fighter.isAlive()
    fighter.takeDamage(20)
    assert fighter.health == MAX_HEALTH - 20
    fighter.takeDamage(MAX_HEALTH)
    assert fighter.health == 0 and not fighter.isAlive()
    assert not fighter.canAttack()


def testAttackPhases():
    for attack, config in ATTACKS.items():
        fighter = Fighter("Player", 0)
        assert fighter.startAttack(attack)
        assert fighter.getAttackPhase() == "windup" and not fighter.canHit()
        assert not fighter.startAttack(attack)
        fighter.update(config["windup"] + config["active"] / 2)
        assert fighter.getAttackPhase() == "active" and fighter.canHit()
        fighter.update(config["active"] / 2 + config["recovery"] / 2)
        assert fighter.getAttackPhase() == "recovery" and not fighter.canHit()
        fighter.update(config["recovery"])
        assert fighter.action == "idle" and fighter.canAttack()


def testBlocking():
    fighter = Fighter("Player", 0)
    fighter.startBlock()
    assert fighter.isBlocking and not fighter.canAttack()
    fighter.takeDamage(20)
    assert close(fighter.health, MAX_HEALTH - 20 * BLOCK_DAMAGE_MULTIPLIER)
    fighter.stopBlock()
    assert not fighter.isBlocking and fighter.canAttack()


def testBlockedDamageDoesNotDrift():
    fighter = Fighter("Player", 0)
    fighter.startBlock()
    for _ in range(5):
        fighter.takeDamage(LIGHT_DAMAGE)
    assert fighter.health == 92


def testAttackRangeAndFacing():
    attacker = Fighter("Player", 0)
    defender = Fighter("Enemy", LIGHT_RANGE)
    attacker.facing = 1
    attacker.startAttack("light")
    assert close(getDistance(attacker, defender), LIGHT_RANGE)
    assert isInFront(attacker, defender) and isInAttackRange(attacker, defender)
    defender.x = LIGHT_RANGE + 0.01
    assert not isInAttackRange(attacker, defender)
    defender.x = -LIGHT_RANGE / 2
    assert not isInFront(attacker, defender)


def testSingleHitPerAttack():
    for attack, config in ATTACKS.items():
        attacker = Fighter("Player", 0)
        defender = Fighter("Enemy", config["range"] / 2)
        attacker.facing = 1
        attacker.startAttack(attack)
        assert not resolveAttack(attacker, defender)
        attacker.update(config["windup"] + config["active"] / 2)
        assert resolveAttack(attacker, defender)
        assert close(defender.health, MAX_HEALTH - config["damage"])
        assert not resolveAttack(attacker, defender)
        assert close(defender.health, MAX_HEALTH - config["damage"])


def testCollision():
    left = Fighter("Left", 0)
    right = Fighter("Right", FIGHTER_WIDTH / 2)
    midpoint = (left.x + right.x) / 2
    resolveCollision(left, right)
    assert close(getDistance(left, right), FIGHTER_WIDTH)
    assert close((left.x + right.x) / 2, midpoint)
    resolveCollision(left, right)
    assert close(getDistance(left, right), FIGHTER_WIDTH)


def testMovementBounds():
    fighter = Fighter("Player", 0)
    fighter.move(1, DT)
    assert close(fighter.x, FIGHTER_SPEED * DT)
    fighter.move(1, 100)
    assert close(fighter.x, ARENA_MAX_X - FIGHTER_WIDTH / 2)
    fighter.move(-1, 100)
    assert close(fighter.x, ARENA_MIN_X + FIGHTER_WIDTH / 2)


# Deterministic enemy (3 tests)
def testDeterministicRanges():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", 0)
    player = Fighter("Player", LIGHT_RANGE)
    for distance, action in [(LIGHT_RANGE, "light"), (HEAVY_RANGE, "heavy"),
                             (HEAVY_RANGE + 1, "approach")]:
        player.x = distance
        for _ in range(5):
            assert policy.decide(enemy, player) == action


def testDeterministicDefense():
    policy = DeterministicEnemy()
    enemy = Fighter("Enemy", LIGHT_RANGE / 2)
    player = Fighter("Player", 0)
    player.startAttack("light")
    assert policy.decide(enemy, player) == "block"
    enemy.x = HEAVY_RANGE + 1
    assert policy.decide(enemy, player) == "approach"
    enemy.startAttack("heavy")
    assert policy.decide(enemy, player) == "idle"
    enemy.health = 0
    assert policy.decide(enemy, player) == "idle"


def testDeterministicIntegration():
    game = Game()
    game.enemyPolicy = DeterministicEnemy()
    game.player.x = 3
    enemy = game.enemies[0]
    enemy.x = -3
    game.handleEnemyActions(DT)
    assert enemy.x > -3 and enemy.facing == 1
    game.player.x = 0
    enemy.x = LIGHT_RANGE / 2
    game.player.startAttack("light")
    game.handleEnemyActions(DT)
    assert enemy.isBlocking
    game.player.update(2.0)
    game.handleEnemyActions(DT)
    assert not enemy.isBlocking and enemy.isAttacking()


# Fixed Markov enemy (4 tests)
def testMarkovMatrix():
    policy = MarkovEnemy()
    assert len(policy.TRANSITION_MATRIX) == len(policy.ACTIONS)
    for row in policy.TRANSITION_MATRIX:
        assert len(row) == len(policy.ACTIONS)
        assert all(weight >= 0 for weight in row) and close(sum(row), 1)
    for i, action in enumerate(policy.ACTIONS):
        policy.previousAction = action
        assert list(policy.getTransitionWeights()) == list(policy.TRANSITION_MATRIX[i])


def testMarkovFeasibility():
    policy = MarkovEnemy()
    enemy = Fighter("Enemy", 0)
    player = Fighter("Player", 0)
    closeRange = {"approach", "retreat", "block", "heavy"}
    for distance, expected in [(LIGHT_RANGE, closeRange | {"light"}),
                               (HEAVY_RANGE, closeRange), (HEAVY_RANGE + 1, {"approach"})]:
        player.x = distance
        feasible = policy.getFeasibleActions(enemy, player)
        assert set(feasible) == expected
        probabilities = policy.getProbabilities(enemy, player)
        assert close(sum(probabilities), 1)
        assert all(p >= 0 for p in probabilities)
        assert all(p == 0 for a, p in zip(policy.ACTIONS, probabilities) if a not in feasible)


def testMarkovSeededSampling():
    first = MarkovEnemy(seed=42)
    second = MarkovEnemy(seed=42)
    weights = [1 / len(first.ACTIONS)] * len(first.ACTIONS)
    samples = [first.sampleAction(weights) for _ in range(100)]
    assert samples == [second.sampleAction(weights) for _ in range(100)]
    assert len(set(samples)) > 1 and set(samples) <= set(first.ACTIONS)


def testMarkovPersistence():
    policy = MarkovEnemy(seed=42)
    enemy = Fighter("Enemy", 0)
    player = Fighter("Player", HEAVY_RANGE + 1)
    action = policy.decide(enemy, player)
    assert action in {"approach", "retreat", "block"}
    assert policy.remainingTicks == policy.ACTION_DURATION[action] - 1
    for _ in range(policy.ACTION_DURATION[action] - 1):
        assert policy.decide(enemy, player) == action
    assert policy.remainingTicks == 0
    player.health = 0
    assert policy.decide(enemy, player) == "idle"


# Adaptive Markov enemy (5 tests)
def observe(policy, actions):
    player = Fighter("Player", 0)
    for action in actions:
        player.action = action
        policy.observePlayer(player)


def testAdaptiveTransitionCounts():
    policy = AdaptiveMarkovEnemy()
    observe(policy, ["idle", "idle", "moving", "idle", "moving"])
    i = policy.PLAYER_ACTIONS.index("idle")
    j = policy.PLAYER_ACTIONS.index("moving")
    assert policy.totalObservations == 3
    assert policy.transitionCounts[i][j] == 2
    assert policy.transitionCounts[j][i] == 1
    assert sum(map(sum, policy.transitionCounts)) == 3
    assert AdaptiveMarkovEnemy().totalObservations == 0


def testAdaptiveSmoothing():
    policy = AdaptiveMarkovEnemy()
    assert all(close(p, 0.2) for p in policy.getPlayerProbabilities())
    observe(policy, ["moving", "heavy", "moving", "heavy", "moving", "heavy", "moving"])
    probabilities = policy.getPlayerProbabilities()
    heavy = policy.PLAYER_ACTIONS.index("heavy")
    assert close(probabilities[heavy], 0.5)
    assert all(close(p, 0.125) for i, p in enumerate(probabilities) if i != heavy)
    assert close(sum(probabilities), 1)


def testAdaptiveCounterDistribution():
    policy = AdaptiveMarkovEnemy()
    expected = [0.22, 0.15, 0.21, 0.23, 0.19]
    actual = policy.getCounterProbabilities()
    assert len(actual) == len(expected)
    assert all(close(a, b) for a, b in zip(actual, expected))
    observe(policy, ["moving", "heavy"] * 3 + ["moving"])
    expected = [0.15625, 0.15, 0.15, 0.29375, 0.25]
    assert all(close(a, b) for a, b in zip(policy.getCounterProbabilities(), expected))


def testAdaptiveStrength():
    policy = AdaptiveMarkovEnemy()
    assert close(policy.getAdaptationStrength(), 0)
    observe(policy, ["idle", "moving"])
    assert close(policy.getAdaptationStrength(), policy.MAX_ADAPTATION / policy.LEARNING_THRESHOLD)
    observe(policy, ["idle", "moving"] * policy.LEARNING_THRESHOLD)
    assert close(policy.getAdaptationStrength(), policy.MAX_ADAPTATION)


def testAdaptiveBlending():
    policy = AdaptiveMarkovEnemy()
    fixed = MarkovEnemy()
    assert all(close(a, b) for a, b in zip(policy.getTransitionWeights(), fixed.getTransitionWeights()))
    observe(policy, ["moving", "heavy"] * 10 + ["moving"])
    strength = policy.getAdaptationStrength()
    counter = policy.getCounterProbabilities()
    baseline = fixed.getTransitionWeights()
    expected = [(1 - strength) * a + strength * b for a, b in zip(baseline, counter)]
    assert all(close(a, b) for a, b in zip(policy.getTransitionWeights(), expected))
    assert any(not close(a, b) for a, b in zip(expected, baseline))
    probabilities = policy.getProbabilities(Fighter("Enemy", 0), Fighter("Player", HEAVY_RANGE + 1))
    assert close(sum(probabilities), 1)
    assert probabilities[policy.ACTIONS.index("light")] == 0
    assert probabilities[policy.ACTIONS.index("heavy")] == 0


# Learning integration (2 tests)
def testLearningDuringGame():
    game = Game()
    game.loadLevel(2)
    policy = game.enemyPolicy
    game.enemies[0].startAttack("heavy")
    game.update({}, DT)
    game.update({"right": True}, DT)
    i = policy.PLAYER_ACTIONS.index("idle")
    j = policy.PLAYER_ACTIONS.index("moving")
    assert policy.totalObservations == 1
    assert policy.transitionCounts[i][j] == 1
    game.update({"right": True}, DT)
    assert policy.totalObservations == 1


def testLearningStopsAndOtherPoliciesWork():
    game = Game()
    game.loadLevel(2)
    policy = game.enemyPolicy
    game.update({}, DT)
    game.state = DEFEAT
    game.update({"right": True}, DT)
    assert policy.totalObservations == 0
    for level in (1, 3):
        game.loadLevel(level)
        game.update({}, DT)
        game.update({"right": True}, DT)
        assert close(game.elapsedTime, 2 * DT)


# Game integration (3 tests)
def testPlayerMovementAndInput():
    game = Game()
    game.update({"right": True}, DT)
    assert close(game.player.x, PLAYER_START_X + FIGHTER_SPEED * DT)
    assert game.player.action == "moving"
    game.update({"right": True, "left": True}, DT)
    assert close(game.player.x, PLAYER_START_X + FIGHTER_SPEED * DT)
    assert game.player.action == "idle"
    game.update({"block": True}, DT)
    assert game.player.isBlocking


def testIntegratedCombat():
    game = Game()
    game.enemyPolicy = DeterministicEnemy()
    for _ in range(TICK_RATE * 15):
        game.update({}, DT)
        if game.state != PLAYING:
            break
    assert 0 <= game.player.health < MAX_HEALTH


def testSimultaneousKnockout():
    for level in (1, 3):
        game = Game()
        game.loadLevel(level)
        enemy = game.enemies[0]
        game.player.x, enemy.x = 0, LIGHT_RANGE - 0.1
        game.player.health = enemy.health = LIGHT_DAMAGE
        game.player.startAttack("light")
        enemy.startAttack("light")
        while game.state == PLAYING:
            game.update({}, DT)
        assert game.player.health == enemy.health == 0
        assert game.state == DRAW


def testRoundTimerAndTerminalState():
    game = Game()
    game.update({}, DT)
    assert close(game.elapsedTime, DT)
    assert close(game.remainingTime, ROUND_DURATION - DT)
    for playerHealth, enemyHealth, result in [(80, 40, VICTORY), (40, 80, DEFEAT), (50, 50, DRAW)]:
        game.loadLevel(1)
        game.player.health = playerHealth
        game.enemies[0].health = enemyHealth
        game.remainingTime = 0
        game.checkGameOver()
        assert game.state == result
        before = game.getState()
        game.update({"right": True}, DT)
        assert game.getState() == before


# Campaign (3 tests)
def testLevelConfiguration():
    game = Game()
    for level, name, policy in [(1, "Sentinel", MarkovEnemy), (2, "Overseer", AdaptiveMarkovEnemy),
                                (3, "Scout", DeterministicEnemy)]:
        game.loadLevel(level)
        assert game.level == level and game.enemies[0].name == name
        assert type(game.enemyPolicy) is policy
        assert game.player.health == game.enemies[0].health == MAX_HEALTH
        assert game.state == PLAYING and close(game.remainingTime, ROUND_DURATION)
        assert game.isFinalLevel() == (level == MAX_LEVEL)
    before = game.getState()
    try:
        game.loadLevel(99)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid level accepted")
    assert game.getState() == before


def testRestartClearsLearning():
    game = Game()
    game.loadLevel(2)
    oldPolicy = game.enemyPolicy
    game.update({}, DT)
    game.update({"right": True}, DT)
    assert oldPolicy.totalObservations == 1
    defeatPlayer(game)
    game.restartLevel()
    assert game.level == 2 and game.state == PLAYING
    assert game.player.health == MAX_HEALTH
    assert game.enemyPolicy is not oldPolicy
    assert game.enemyPolicy.totalObservations == 0
    assert game.enemyPolicy.previousPlayerAction is None
    assert sum(map(sum, game.enemyPolicy.transitionCounts)) == 0


def testCampaignLifecycle():
    game = Game()
    assert not game.advanceLevel()
    defeatPlayer(game)
    assert not game.advanceLevel()
    game.restartLevel()
    for level in (1, 2):
        assert game.level == level
        defeatEnemy(game)
        assert game.state == VICTORY and game.advanceLevel()
    defeatEnemy(game)
    assert game.level == 3 and game.state == CAMPAIGN_COMPLETE
    assert not game.advanceLevel()
    game.reset()
    assert game.level == 1 and game.state == PLAYING
    assert type(game.enemyPolicy) is MarkovEnemy


# API (2 tests)
def testCacheHeaders():
    with app.test_client() as client:
        with client.get("/static/assets/exemptions") as response:
            assert response.headers["Cache-Control"] == "public, max-age=3600"
        for path in ("/", "/static/api.js", "/api/state", "/static/assets/missing.png"):
            with client.get(path) as response:
                assert response.headers["Cache-Control"] == "no-store"


def testAPIStateAndUpdate():
    apiGame.reset()
    with app.test_client() as client:
        response = client.get("/api/state")
        assert response.status_code == 200
        state = response.get_json()
        assert state["level"] == 1 and state["enemyPolicy"] == "MarkovEnemy"
        response = client.post("/api/update", json={"right": True})
        assert response.status_code == 200
        assert close(response.get_json()["player"]["x"], PLAYER_START_X + FIGHTER_SPEED * DT)
        assert client.post("/api/update", json=[1]).status_code == 400
        assert client.post("/api/next-level").status_code == 409
        assert client.post("/api/restart").status_code == 409


def testAPIRejectsInvalidInput():
    apiGame.reset()
    with app.test_client() as client:
        before = apiGame.getState()
        for body in ('{"right": tru', 'null', '{"right": "false"}', '{"block": 1}'):
            response = client.post("/api/update", data=body, content_type="application/json")
            assert response.status_code == 400
            assert apiGame.getState() == before
        assert client.post("/api/update", data='{"right": true}').status_code == 400
        assert apiGame.getState() == before
        assert client.post("/api/update").status_code == 200
        assert close(apiGame.elapsedTime, DT)


def testAPICampaignLifecycle():
    apiGame.reset()
    with app.test_client() as client:
        defeatEnemy(apiGame)
        response = client.post("/api/next-level")
        assert response.status_code == 200
        assert response.get_json()["enemyPolicy"] == "AdaptiveMarkovEnemy"
        defeatPlayer(apiGame)
        assert client.post("/api/next-level").status_code == 409
        response = client.post("/api/restart")
        assert response.status_code == 200 and response.get_json()["level"] == 2
        assert client.post("/api/update", json={}).status_code == 200
        assert client.post("/api/update", json={"right": True}).status_code == 200
        assert apiGame.enemyPolicy.totalObservations == 1
        defeatEnemy(apiGame)
        response = client.post("/api/next-level")
        assert response.status_code == 200
        assert response.get_json()["enemyPolicy"] == "DeterministicEnemy"
        defeatEnemy(apiGame)
        assert client.get("/api/state").get_json()["state"] == CAMPAIGN_COMPLETE
        assert client.post("/api/next-level").status_code == 409
        response = client.post("/api/reset")
        assert response.status_code == 200
        assert response.get_json()["level"] == 1
        assert response.get_json()["state"] == PLAYING


def testAPISeparateGames():
    apiGame.reset()
    first, second = {"X-Game-Id": "first"}, {"X-Game-Id": "second"}
    with app.test_client() as client:
        client.post("/api/update", json={"right": True}, headers=first)
        firstState = client.get("/api/state", headers=first).get_json()
        assert close(firstState["elapsedTime"], DT)
        assert client.get("/api/state", headers=second).get_json()["elapsedTime"] == 0
        assert client.get("/api/state").get_json()["elapsedTime"] == 0
        client.post("/api/reset", headers=second)
        assert client.get("/api/state", headers=first).get_json() == firstState


def testAPIGameLimit():
    with app.test_client() as client:
        client.post("/api/update", json={}, headers={"X-Game-Id": "active"})
        for i in range(MAX_GAMES + 5):
            client.get("/api/state", headers={"X-Game-Id": f"idle-{i}"})
            state = client.get("/api/state", headers={"X-Game-Id": "active"}).get_json()
            assert close(state["elapsedTime"], DT)
        assert len(games) == MAX_GAMES and "idle-0" not in games


# Serialization (1 test)
def testStateSerialization():
    game = Game()
    for level, policy in [(1, "MarkovEnemy"), (2, "AdaptiveMarkovEnemy"), (3, "DeterministicEnemy")]:
        game.loadLevel(level)
        state = game.getState()
        assert json.loads(json.dumps(state)) == state
        assert state["enemyPolicy"] == policy and state["level"] == level
        assert state["player"]["health"] == MAX_HEALTH
        assert state["player"]["maxHealth"] == MAX_HEALTH
        assert state["player"]["isAlive"] is True
        assert state["player"]["isBlocking"] is False
        assert state["player"]["attackPhase"] == "idle"
        game.enemies[0].health = 0
        assert game.getState()["enemies"][0]["isAlive"] is False


def testAPITicks():
    with app.test_client() as client:
        apiGame.reset()
        state = client.post("/api/update", json={"right": True, "ticks": 4}).get_json()
        assert close(state["elapsedTime"], 4 * DT)
        assert close(state["player"]["x"], PLAYER_START_X + 4 * FIGHTER_SPEED * DT)
        for ticks in (0, -1, 16, 1.5, "2", True, None):
            assert client.post("/api/update", json={"ticks": ticks}).status_code == 400
            assert close(apiGame.elapsedTime, 4 * DT)


def runAllTests():
    tests = [func for name, func in globals().items()
             if name.startswith("test") and callable(func)]
    passed = 0
    for test in tests:
        try:
            test()
            passed += 1
            print(f"PASS: {test.__name__}")
        except Exception as error:
            print(f"FAIL: {test.__name__}: {error!r}")
    failed = len(tests) - passed
    print(f"\nTotal tests: {len(tests)}\nPassed: {passed}\nFailed: {failed}")
    return failed == 0


if __name__ == "__main__":
    if not runAllTests():
        raise SystemExit(1)