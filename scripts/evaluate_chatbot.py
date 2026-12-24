import json
import logging
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "app"))
logging.getLogger("streamlit").setLevel(logging.ERROR)

from chatbot import ask
from number_check import states_number
from service_errors import SERVICE_ERRORS

QUESTIONS = ROOT / "evaluation" / "questions.json"
RESULTS = ROOT / "evaluation" / "results.csv"
SECONDS_PER_QUESTION = 12
MAX_ATTEMPTS = 3


def ask_with_retry(item):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.monotonic()
        try:
            return ask(item["question"], item["history"]), time.monotonic() - start
        except SERVICE_ERRORS:
            if attempt < MAX_ATTEMPTS:
                time.sleep(60)
    return None, None


def find_problems(item, reply):
    answer = reply["answer"]
    problems = []
    if reply["route"] != item["route"]:
        problems.append(f"route {reply['route']}")
    for number in item["numbers"]:
        options = number if isinstance(number, list) else [number]
        if not any(states_number(answer, option) for option in options):
            problems.append("missing number " + " or ".join(map(str, options)))
    problems += [
        f"missing word {options}"
        for options in item["words"]
        if not any(option.casefold() in answer.casefold() for option in options.split("|"))
    ]
    problems += [
        f"tool {options} not used"
        for options in item["tools"]
        if not set(options.split("|")) & set(reply["tools"])
    ]
    return problems


def main():
    rows = []
    for item in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        start = time.monotonic()
        reply, seconds = ask_with_retry(item)
        problems = find_problems(item, reply) if reply else ["no reply from Gemini"]
        rows.append(
            {
                "Category": item["category"],
                "Question": item["question"],
                "Correct": not problems,
                "Problems": "; ".join(problems),
                "Tools": ", ".join(reply["tools"]) if reply else "",
                "Seconds": round(seconds, 1) if reply else None,
                "Answer": reply["answer"] if reply else "",
            }
        )
        print("ok   " if not problems else "WRONG", item["question"], "|", rows[-1]["Problems"], flush=True)
        time.sleep(max(0, SECONDS_PER_QUESTION - (time.monotonic() - start)))

    results = pd.DataFrame(rows)
    results.to_csv(RESULTS, index=False)
    summary = results.groupby("Category", sort=False)["Correct"].agg(["sum", "count"])
    print(summary.to_string())
    print(f"Correct: {results['Correct'].sum()} of {len(results)} ({results['Correct'].mean():.0%})")
    print(f"Median time: {results['Seconds'].median():.1f} seconds")


if __name__ == "__main__":
    main()
