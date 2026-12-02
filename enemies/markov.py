import random

from constants import LIGHT_RANGE, HEAVY_RANGE
from combat import getDistance


class MarkovEnemy:

    ACTIONS = (
        "approach",
        "light",
        "heavy",
        "block",
        "retreat"
    )

    TRANSITION_MATRIX = (
        (0.10, 0.40, 0.25, 0.15, 0.10),
        (0.15, 0.20, 0.30, 0.25, 0.10),
        (0.15, 0.35, 0.05, 0.20, 0.25),
        (0.15, 0.30, 0.30, 0.10, 0.15),
        (0.55, 0.10, 0.05, 0.20, 0.10)
    )

    ACTION_DURATION = {
        "approach": 24,
        "retreat": 18,
        "block": 21,
        "light": 1,
        "heavy": 1
    }

    def __init__(self, seed=None):

        self.rng = random.Random(seed)

        self.previousAction = "approach"
        self.currentAction = "idle"
        self.remainingTicks = 0

    def getFeasibleActions(self, enemy, player):

        feasible = {"approach", "retreat", "block"}

        distance = getDistance(enemy, player)

        if distance <= LIGHT_RANGE:
            feasible.add("light")

        if distance <= HEAVY_RANGE:
            feasible.add("heavy")

        return feasible

    def getTransitionWeights(self):

        index = self.ACTIONS.index(self.previousAction)
        return self.TRANSITION_MATRIX[index]

    def getProbabilities(self, enemy, player):

        weights = self.getTransitionWeights()
        feasible = self.getFeasibleActions(enemy, player)

        masked = [
            weight if action in feasible else 0.0
            for action, weight in zip(self.ACTIONS, weights)
        ]

        total = sum(masked)

        if total <= 0:
            uniform = 1.0 / 3.0
            return [
                uniform if action in ("approach", "retreat", "block") else 0.0
                for action in self.ACTIONS
            ]

        return [weight / total for weight in masked]

    def sampleAction(self, probabilities):

        return self.rng.choices(self.ACTIONS, weights=probabilities, k=1)[0]

    def decide(self, enemy, player):
        if not enemy.isAlive() or not player.isAlive():
            return "idle"

        if enemy.isAttacking():
            return "idle"

        if self.remainingTicks > 0:
            self.remainingTicks -= 1
            return self.currentAction

        probabilities = self.getProbabilities(enemy, player)
        action = self.sampleAction(probabilities)

        self.previousAction = action
        self.currentAction = action
        self.remainingTicks = self.ACTION_DURATION[action] - 1

        return action