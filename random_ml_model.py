import math
import random


def sigmoid(value):
    return 1 / (1 + math.exp(-value))


def make_dataset(size=200, seed=7):
    random.seed(seed)
    data = []

    for _ in range(size):
        hours_studied = random.uniform(0, 10)
        sleep_hours = random.uniform(3, 10)
        noise = random.uniform(-1.5, 1.5)

        score = (hours_studied * 0.8) + (sleep_hours * 0.45) + noise
        passed = 1 if score >= 7 else 0
        data.append(([hours_studied, sleep_hours], passed))

    return data


class TinyLogisticRegression:
    def __init__(self, learning_rate=0.05, epochs=1200):
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.weights = [random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1)]
        self.bias = random.uniform(-0.1, 0.1)

    def predict_probability(self, features):
        linear_value = self.bias
        for weight, feature in zip(self.weights, features):
            linear_value += weight * feature
        return sigmoid(linear_value)

    def predict(self, features):
        return 1 if self.predict_probability(features) >= 0.5 else 0

    def train(self, rows):
        for _ in range(self.epochs):
            for features, label in rows:
                prediction = self.predict_probability(features)
                error = prediction - label

                for index, feature in enumerate(features):
                    self.weights[index] -= self.learning_rate * error * feature
                self.bias -= self.learning_rate * error


def accuracy(model, rows):
    correct = 0
    for features, label in rows:
        if model.predict(features) == label:
            correct += 1
    return correct / len(rows)


def main():
    rows = make_dataset()
    split_at = int(len(rows) * 0.8)
    training_rows = rows[:split_at]
    test_rows = rows[split_at:]

    model = TinyLogisticRegression()
    model.train(training_rows)

    print("Random tiny machine learning model")
    print(f"Test accuracy: {accuracy(model, test_rows):.2%}")
    print(f"Weights: {model.weights}")
    print(f"Bias: {model.bias:.3f}")

    examples = [
        [9, 8],
        [2, 5],
        [5, 7],
    ]

    print("\nPredictions:")
    for example in examples:
        probability = model.predict_probability(example)
        label = "pass" if model.predict(example) else "not pass"
        print(f"study={example[0]}h sleep={example[1]}h -> {label} ({probability:.1%})")


if __name__ == "__main__":
    main()
