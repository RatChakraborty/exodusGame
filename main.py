from flask import Flask, jsonify, request
from game import Game
from constants import DT, DEFEAT, DRAW
import os

# A quarter of a second. static/timestep.js has the same limit.
MAX_TICKS_PER_UPDATE = 15

app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

@app.after_request
def disableCache(response):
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