"""Dry-run the agent without ever submitting.

    python dry_run.py --fixtures tests/fixtures/questions.json   # local, original fixtures
    python dry_run.py --live --limit 3                           # official questions, GET only

This script has no code path that calls /submit: it only reads questions and
attachments and prints the agent's answers. It needs the same model secrets as
the Space (MODEL_API_KEY or HF_TOKEN, optionally MODEL_ID and MODEL_BASE_URL).
"""

import argparse
import json
import os
import sys

import requests

from agent import Agent, MissingCredentialsError, answer_questions, render_attachment, Attachment

SCORING_API_URL = "https://agents-course-unit4-scoring.hf.space"


def load_fixture_questions(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def run_fixtures(agent, path: str) -> list[dict]:
    """Fixtures reference local files via 'local_file' instead of the scoring API."""
    base = os.path.dirname(os.path.abspath(path))
    rows = []
    for item in load_fixture_questions(path):
        attachment = None
        if item.get("local_file"):
            file_path = os.path.join(base, item["local_file"])
            attachment = Attachment(item["local_file"], file_path,
                                    render_attachment(file_path, item["local_file"]))
        try:
            answer = agent(item["question"], attachment)
        except Exception as exc:
            answer = f"AGENT ERROR: {exc}"
        rows.append({"task_id": item["task_id"], "question": item["question"],
                     "answer": answer, "expected": item.get("expected")})
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--fixtures", help="path to a local fixtures JSON file")
    group.add_argument("--live", action="store_true", help="fetch official questions (GET only)")
    parser.add_argument("--limit", type=int, default=3, help="max questions in --live mode")
    args = parser.parse_args(argv)

    try:
        agent = Agent()
    except MissingCredentialsError as exc:
        print(f"Cannot start agent: {exc}", file=sys.stderr)
        return 2

    if args.fixtures:
        rows = run_fixtures(agent, args.fixtures)
        passed = sum(1 for r in rows if r["expected"] is not None and r["answer"] == r["expected"])
        for r in rows:
            mark = "PASS" if r["answer"] == r["expected"] else "FAIL"
            print(f"[{mark}] {r['task_id']}: {r['answer']!r} (expected {r['expected']!r})")
        print(f"{passed}/{len(rows)} local fixtures matched. Nothing was submitted.")
        return 0

    resp = requests.get(f"{SCORING_API_URL}/questions", timeout=15)
    resp.raise_for_status()
    questions = resp.json()[: max(1, args.limit)]
    results, _ = answer_questions(agent, questions, SCORING_API_URL)
    for r in results:
        print(f"{r['Task ID']}: {r['Submitted Answer']!r}")
    print(f"Answered {len(results)} official questions locally. Nothing was submitted; no score exists for this run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
