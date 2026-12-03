import math

from main import app, game

from constants import (
    PLAYING,
    VICTORY,
    DEFEAT,
    DRAW,
    CAMPAIGN_COMPLETE,
    MAX_HEALTH,
    ROUND_DURATION
)


def createClient():
    game.reset()
    app.config["TESTING"] = True

    return app.test_client()


def defeatEnemy():
    for enemy in game.enemies:
        enemy.health = 0

    game.checkGameOver()


def defeatPlayer():
    game.player.health = 0
    game.checkGameOver()


def testInitialStateEndpoint():

    client = createClient()

    response = client.get("/api/state")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 1

    assert data["state"] == PLAYING

    assert data["enemies"][0]["name"] == "Scout"

    assert data["enemyPolicy"] == "DeterministicEnemy"


def testAdvanceAfterVictory():

    client = createClient()

    defeatEnemy()

    response = client.post("/api/next-level")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 2

    assert data["enemies"][0]["name"] == "Sentinel"

    assert data["state"] == PLAYING

    assert data["enemyPolicy"] == "MarkovEnemy"

    assert game.level == 2


def testAdvanceWhilePlayingRejected():

    client = createClient()

    previousState = game.getState()

    response = client.post("/api/next-level")

    assert response.status_code == 409

    assert "error" in response.get_json()

    assert game.getState() == previousState


def testAdvanceAfterDefeatRejected():

    client = createClient()

    defeatPlayer()

    response = client.post("/api/next-level")

    assert response.status_code == 409

    assert "error" in response.get_json()

    assert game.level == 1

    assert game.state == DEFEAT


def testRestartAfterDefeat():

    client = createClient()

    game.loadLevel(2)

    defeatPlayer()

    response = client.post("/api/restart")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 2

    assert data["state"] == PLAYING

    assert data["player"]["health"] == MAX_HEALTH

    assert data["enemies"][0]["health"] == MAX_HEALTH

    assert math.isclose(data["remainingTime"], ROUND_DURATION)

    assert data["enemies"][0]["name"] == "Sentinel"


def testRestartAfterDraw():

    client = createClient()

    game.loadLevel(2)

    game.player.health = 50
    game.enemies[0].health = 50
    game.remainingTime = 0

    game.checkGameOver()

    assert game.state == DRAW

    response = client.post("/api/restart")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 2

    assert data["state"] == PLAYING

    assert data["player"]["health"] == MAX_HEALTH

    assert data["enemies"][0]["health"] == MAX_HEALTH

    assert math.isclose(data["remainingTime"], ROUND_DURATION)


def testRestartWhilePlayingRejected():

    client = createClient()

    originalState = game.getState()

    response = client.post("/api/restart")

    assert response.status_code == 409

    assert "error" in response.get_json()

    assert game.getState() == originalState


def testResetEntireCampaign():

    client = createClient()

    game.loadLevel(3)

    game.player.health = 20

    response = client.post("/api/reset")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 1

    assert data["enemies"][0]["name"] == "Scout"

    assert data["state"] == PLAYING

    assert data["player"]["health"] == MAX_HEALTH

    assert math.isclose(data["remainingTime"], ROUND_DURATION)

    assert data["enemyPolicy"] == "DeterministicEnemy"


def testFinalVictoryEndpoint():

    client = createClient()

    game.loadLevel(3)

    defeatEnemy()

    response = client.get("/api/state")

    assert response.status_code == 200

    data = response.get_json()

    assert data["state"] == CAMPAIGN_COMPLETE

    assert data["level"] == 3

    response = client.post("/api/next-level")

    assert response.status_code == 409

    assert game.level == 3

    assert game.state == CAMPAIGN_COMPLETE


def testCompleteCampaignThroughAPI():

    client = createClient()

    response = client.get("/api/state")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 1

    assert data["state"] == PLAYING

    defeatEnemy()

    assert game.state == VICTORY

    response = client.post("/api/next-level")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 2

    assert data["enemyPolicy"] == "MarkovEnemy"

    defeatPlayer()

    assert game.state == DEFEAT

    response = client.post("/api/restart")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 2

    assert data["state"] == PLAYING

    defeatEnemy()

    assert game.state == VICTORY

    response = client.post("/api/next-level")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 3

    assert data["enemyPolicy"] == "AdaptiveMarkovEnemy"

    policy = game.enemyPolicy

    assert policy.totalObservations == 0

    response = client.post("/api/update", json={})

    assert response.status_code == 200

    response = client.post("/api/update", json={"right": True})

    assert response.status_code == 200

    assert policy.totalObservations == 1

    idleIndex = policy.PLAYER_ACTIONS.index("idle")
    movingIndex = policy.PLAYER_ACTIONS.index("moving")

    assert policy.transitionCounts[idleIndex][movingIndex] == 1

    defeatEnemy()

    response = client.get("/api/state")

    assert response.status_code == 200

    data = response.get_json()

    assert data["state"] == CAMPAIGN_COMPLETE

    response = client.post("/api/reset")

    assert response.status_code == 200

    data = response.get_json()

    assert data["level"] == 1

    assert data["state"] == PLAYING

    assert data["enemies"][0]["name"] == "Scout"


def runTests():

    tests = [
        testInitialStateEndpoint,
        testAdvanceAfterVictory,
        testAdvanceWhilePlayingRejected,
        testAdvanceAfterDefeatRejected,
        testRestartAfterDefeat,
        testRestartAfterDraw,
        testRestartWhilePlayingRejected,
        testResetEntireCampaign,
        testFinalVictoryEndpoint,
        testCompleteCampaignThroughAPI
    ]

    passed = 0
    failed = 0

    print("=" * 55)
    print("EXODUS - API PROGRESSION TEST SUITE")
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

            print(f"FAIL: {test.__name__}: {error!r}")
            failed += 1

    print("=" * 55)

    print(f"Total tests: {len(tests)}")
    print(f"Passed:      {passed}")
    print(f"Failed:      {failed}")

    print("=" * 55)

    if failed == 0:

        print("ALL TESTS PASSED!")

    else:

        print("SOME TESTS FAILED OR INCOMPLETE!")
        raise SystemExit(1)


if __name__ == "__main__":
    runTests()