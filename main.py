from collections import OrderedDict
from threading import Lock

from flask import Flask, has_request_context, jsonify, request
from werkzeug.local import LocalProxy
from game import Game
from constants import DT, DEFEAT, DRAW
import os

# A quarter of a second. static/timestep.js has the same limit.
MAX_TICKS_PER_UPDATE = 15

app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

@app.after_request
def disableCache(response):
    # The page loads the same textures for several models, so let the browser
    # reuse them. Code and API responses are always fetched again.
    if (request.path.startswith("/static/assets/") and
            response.status_code in (200, 206, 304)):
        response.headers["Cache-Control"] = "public, max-age=3600"
        response.headers.pop("Expires", None)
    else:
        response.headers["Cache-Control"] = "no-store"

    return response

MAX_GAMES = 100
MAX_GAME_ID_LENGTH = 64

defaultGame = Game()
games = OrderedDict()
gamesLock = Lock()


def getCurrentGame():
    """Return the game for this browser tab, named by the X-Game-Id header."""
    gameId = request.headers.get("X-Game-Id") if has_request_context() else None

    if not gameId or len(gameId) > MAX_GAME_ID_LENGTH:
        return defaultGame

    with gamesLock:
        if gameId not in games:
            games[gameId] = Game()

            # Drop the least recently used game once there are too many.
            if len(games) > MAX_GAMES:
                games.popitem(last=False)

        games.move_to_end(gameId)
        return games[gameId]


# Every route uses this name and gets the game that belongs to its request.
game = LocalProxy(getCurrentGame)

@app.route("/")
def index():
    return app.send_static_file("main.html")


@app.route("/api/next-level", methods=["POST"])
def advanceLevel():
    advanced = game.advanceLevel()

    if not advanced:
        return jsonify({"error": "Cannot advance to the next level"}), 409

    return jsonify(game.getState())

@app.route("/api/state", methods=["GET"])
def getGameState():
    return jsonify(game.getState())


def isValidInput(playerInput):
    return isinstance(playerInput, dict) and all(
        type(playerInput.get(action, False)) is bool
        for action in ("left", "right", "light", "heavy", "block")
    )


@app.route("/api/update", methods=["POST"])
def updateGame():
    # A request with no body still counts as a tick with no keys pressed.
    playerInput = request.get_json(silent=True) if request.data else {}

    if not isValidInput(playerInput):
        return jsonify({"error": "Invalid input"}), 400

    ticks = playerInput.get("ticks", 1)

    if type(ticks) is not int or not 1 <= ticks <= MAX_TICKS_PER_UPDATE:
        return jsonify({"error": "Invalid ticks"}), 400

    for _ in range(ticks):
        game.update(playerInput, DT)

    return jsonify(game.getState())


@app.route("/api/reset", methods=["POST"])
def resetGame():
    game.reset()
    return jsonify(game.getState())


@app.route("/api/restart", methods=["POST"])
def restartLevel():
    if game.state not in (DEFEAT, DRAW):
        return jsonify({"error": "Cannot restart the level right now"}), 409

    game.restartLevel()

    return jsonify(game.getState())

@app.route("/api/demo-level", methods=["POST"])
def demoLevel():

    if os.environ.get("EXODUS_DEMO") != "1":
        return jsonify({"error": "Demo mode disabled"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request"}), 400

    level = data.get("level")

    if type(level) is not int or level not in (1, 2, 3):
        return jsonify({"error": "Invalid level"}), 400

    game.loadLevel(level)

    return jsonify(game.getState())

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )