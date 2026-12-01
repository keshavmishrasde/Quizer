"""Quiz Engine + Result Analyzer

User category choose karta hai. Har category me 5 questions
(2 easy, 2 medium, 1 hard). Result ke baad pie chart banta hai.
Run:  python quiz.py
"""
import csv
import json
import math
import os
import random
from datetime import datetime

import matplotlib.pyplot as plt

QUESTIONS_FILE = "questions.json"
RESULTS_FILE = "results.csv"
CHART_FILE = "result_chart.png"
DIFFICULTIES = ["easy", "medium", "hard"]


# ---------------- Question classes ----------------
class Question:
    def __init__(self, category, difficulty, text, answer):
        self.category = category
        self.difficulty = difficulty
        self.text = text
        self.answer = answer

    def display(self):
        raise NotImplementedError

    def is_valid(self, response):
        raise NotImplementedError

    def check_answer(self, response):
        raise NotImplementedError


class MCQ(Question):
    LETTERS = "abcd"

    def __init__(self, category, difficulty, text, answer, options):
        super().__init__(category, difficulty, text, answer)
        self.options = options[:]
        random.shuffle(self.options)  # option shuffling

    def display(self):
        print(f"\n[{self.category} | {self.difficulty}] {self.text}")
        for letter, opt in zip(self.LETTERS, self.options):
            print(f"  {letter}) {opt}")

    def is_valid(self, response):
        return response in self.LETTERS[: len(self.options)]

    def check_answer(self, response):
        return self.options[self.LETTERS.index(response)] == self.answer


class TrueFalse(Question):
    def display(self):
        print(f"\n[{self.category} | {self.difficulty}] {self.text}")
        print("  (t = True, f = False)")

    def is_valid(self, response):
        return response in ("t", "f")

    def check_answer(self, response):
        return (response == "t") == self.answer


# ---------------- Loading ----------------
def load_bank(path=QUESTIONS_FILE):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_questions(bank, category):
    questions = []
    for difficulty in DIFFICULTIES:
        for q in bank[category][difficulty]:
            if q["type"] == "mcq":
                questions.append(MCQ(category, difficulty, q["question"], q["answer"], q["options"]))
            else:
                questions.append(TrueFalse(category, difficulty, q["question"], q["answer"]))
    random.shuffle(questions)  # question shuffling
    return questions


# ---------------- Category selection ----------------
def choose_categories(categories):
    print("\nCategories:")
    for i, c in enumerate(categories, 1):
        print(f"  {i}) {c}")
    print("Enter the number(s) of the category/categories you want to include (e.g., 2), multiple selections with a comma (e.g., 1,3), or 'all' for all categories.")

    while True:
        raw = input("Choice: ").strip().lower()
        if raw == "all":
            return categories[:]
        try:
            picks = sorted({int(x) for x in raw.split(",") if x.strip()})
        except ValueError:
            picks = []
        if picks and all(1 <= p <= len(categories) for p in picks):
            return [categories[p - 1] for p in picks]
        print("Invalid choice, dobara try karo.")


# ---------------- Quiz ----------------
def ask(question):
    while True:
        response = input("Answer: ").strip().lower()
        if question.is_valid(response):
            return question.check_answer(response)
        print("Invalid input, dobara try karo.")


def run_quiz(bank, chosen):
    # results[category][difficulty] = [correct, total]
    results = {c: {d: [0, 0] for d in DIFFICULTIES} for c in chosen}
    log = []

    for category in chosen:
        print(f"\n{'=' * 10} {category} {'=' * 10}")
        for q in build_questions(bank, category):
            q.display()
            correct = ask(q)
            print("Correct!" if correct else f"Wrong. Answer: {q.answer}")
            results[category][q.difficulty][1] += 1
            if correct:
                results[category][q.difficulty][0] += 1
            log.append((category, q.difficulty, q.text, int(correct)))
    return results, log


# ---------------- Saving ----------------
def save_to_csv(player, log, path=RESULTS_FILE):
    new_file = not os.path.exists(path)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["timestamp", "player", "category", "difficulty", "question", "correct"])
        for category, difficulty, text, correct in log:
            writer.writerow([stamp, player, category, difficulty, text, correct])


# ---------------- Results ----------------
def category_score(levels):
    correct = sum(v[0] for v in levels.values())
    total = sum(v[1] for v in levels.values())
    return correct, total


def print_results(results):
    print(f"\n{'=' * 10} RESULT {'=' * 10}")
    all_correct = all_total = 0
    for category, levels in results.items():
        correct, total = category_score(levels)
        all_correct += correct
        all_total += total
        print(f"\n{category}: {correct}/{total}")
        for d in DIFFICULTIES:
            c, t = levels[d]
            print(f"   {d:<7}: {c}/{t}")
    if len(results) > 1:
        print(f"\nOverall: {all_correct}/{all_total}")


def plot_results(results):
    n = len(results)
    cols = min(n, 3)
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(4.5 * cols, 4.5 * rows), squeeze=False)
    flat = axes.flatten()

    for ax, (category, levels) in zip(flat, results.items()):
        correct, total = category_score(levels)
        wrong = total - correct
        ax.pie(
            [correct, wrong],
            labels=["Correct", "Wrong"],
            colors=["#2ecc71", "#e74c3c"],
            autopct=lambda p: f"{p:.0f}%" if p > 0 else "",
            startangle=90,
            counterclock=False,
            wedgeprops={"edgecolor": "white"},
        )
        ax.set_title(f"{category}: {correct}/{total}", fontweight="bold")

    for ax in flat[n:]:
        ax.axis("off")

    fig.suptitle("Quiz Result")
    plt.tight_layout()
    fig.savefig(CHART_FILE)
    print(f"\nChart saved: {CHART_FILE}")
    plt.show()


def main():
    player = input("Your Name: ").strip() or "anonymous"
    bank = load_bank()
    chosen = choose_categories(list(bank.keys()))
    results, log = run_quiz(bank, chosen)
    save_to_csv(player, log)
    print_results(results)
    plot_results(results)


if __name__ == "__main__":
    main()
