from flask import Flask, jsonify, request
from game import Game
from constants import DT, DEFEAT, DRAW
import os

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

game = Game()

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


@app.route("/api/update", methods=["POST"])
def updateGame():
    playerInput = request.get_json(silent=True)

    if playerInput is None:
        playerInput = {}

    if not isinstance(playerInput, dict):
        return jsonify({"error": "Invalid input"}), 400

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