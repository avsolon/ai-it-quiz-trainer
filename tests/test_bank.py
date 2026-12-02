import json
from pathlib import Path

def test_question_bank_shape():
    path = Path(__file__).resolve().parents[1] / "data" / "questions.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["total_questions"] == len(payload["questions"])
    ids = set()
    for q in payload["questions"]:
        assert q["id"] not in ids
        ids.add(q["id"])
        assert len(q["options"]) == 4
        option_ids = {x["id"] for x in q["options"]}
        assert option_ids == {"A", "B", "C", "D"}
        assert q["correct_answer"] in option_ids
        assert len(q.get("wrong_answers_explanation", {})) == 3
        assert q.get("source", {}).get("url", "").startswith("https://")
