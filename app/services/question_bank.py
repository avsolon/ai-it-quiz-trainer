import json
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.core.config import DATA_FILE
from app.models.models import Question

def load_bank(db: Session) -> int:
    """Import new/updated question records from the versioned JSON bank."""
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Question bank not found: {DATA_FILE}")
    payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    imported = 0
    for item in payload.get("questions", []):
        qid = str(item["id"])
        values = {
            "category": item["category"],
            "subcategory": item.get("subcategory", ""),
            "difficulty": item.get("difficulty", "middle"),
            "type": item.get("type", "factual"),
            "question": item["question"],
            "options_json": json.dumps(item["options"], ensure_ascii=False),
            "correct_answer": item["correct_answer"],
            "explanation": item.get("explanation", ""),
            "wrong_explanations_json": json.dumps(item.get("wrong_answers_explanation", {}), ensure_ascii=False),
            "interesting_fact": item.get("interesting_fact", ""),
            "source_json": json.dumps(item.get("source", {}), ensure_ascii=False),
            "tags_json": json.dumps(item.get("tags", []), ensure_ascii=False),
            "active": True,
        }
        existing = db.get(Question, qid)
        if existing is None:
            db.add(Question(id=qid, **values))
            imported += 1
        else:
            for key, value in values.items():
                setattr(existing, key, value)
    db.commit()
    return imported

def question_to_public(q: Question, reveal: bool = False) -> dict:
    data = {
        "id": q.id, "category": q.category, "subcategory": q.subcategory,
        "difficulty": q.difficulty, "type": q.type, "question": q.question,
        "options": json.loads(q.options_json), "tags": json.loads(q.tags_json),
    }
    if reveal:
        data.update({
            "correct_answer": q.correct_answer,
            "explanation": q.explanation,
            "wrong_answers_explanation": json.loads(q.wrong_explanations_json),
            "interesting_fact": q.interesting_fact,
            "source": json.loads(q.source_json),
        })
    return data
