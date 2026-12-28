"""Tests the agent. An answer is correct if its rows match the rows of our own SQL."""
import time

import pandas as pd

from agent import ask
from database import run_query
from questions import QUESTIONS


def normalise(df):
    rows = []
    for row in df.itertuples(index=False):
        rows.append(sorted(str(round(v, 2)) if isinstance(v, float) else str(v) for v in row))
    # 5 and 5.0 should count as the same value
    return sorted([[x[:-2] if x.endswith(".0") else x for x in r] for r in rows])


report, correct, tested = [], 0, 0
for i, (question, gold_sql) in enumerate(QUESTIONS, 1):
    try:
        result = ask(question)
    except Exception as e:
        print(f"{i}. API ERROR: {e}")
        report.append({"question": question, "status": "api_error"})
        continue

    ok = result["data"] is not None and normalise(result["data"]) == normalise(run_query(gold_sql))
    tested += 1
    correct += ok
    print(f"{i}. {'PASS' if ok else 'FAIL'}  {question}")
    report.append({"question": question, "status": "pass" if ok else "fail",
                   "agent_sql": result["sql"], "correct_sql": gold_sql,
                   "tries": result["tries"]})
    time.sleep(5)  # stay inside the free plan limits

pd.DataFrame(report).to_csv("report.csv", index=False)
print(f"\nScore: {correct}/{tested} correct. Not tested: {len(QUESTIONS) - tested}")
