import json, random, uuid
from collections import defaultdict
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import Question, QuizSession, UserAnswer, Favorite
from app.schemas.quiz import QuizStartRequest, AnswerRequest
from app.services.question_bank import question_to_public

router = APIRouter(prefix="/api")

@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    rows = db.execute(
        select(Question.category, func.count(Question.id))
        .where(Question.active.is_(True)).group_by(Question.category)
        .order_by(Question.category)
    ).all()
    return [{"id": c, "count": n} for c, n in rows]

@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(Question.id)).where(Question.active.is_(True))) or 0
    answered = db.scalar(select(func.count(UserAnswer.id))) or 0
    correct = db.scalar(select(func.count(UserAnswer.id)).where(UserAnswer.is_correct.is_(True))) or 0
    sessions = db.scalar(select(func.count(QuizSession.id)).where(QuizSession.status == "finished")) or 0
    favs = db.scalar(select(func.count(Favorite.question_id))) or 0
    return {
        "question_bank": total, "answered": answered, "correct": correct,
        "accuracy": round(correct / answered * 100) if answered else 0,
        "completed_quizzes": sessions, "favorites": favs,
    }

@router.post("/quizzes")
def start_quiz(payload: QuizStartRequest, db: Session = Depends(get_db)):
    query = select(Question).where(Question.active.is_(True))
    if payload.difficulty != "all":
        query = query.where(Question.difficulty == payload.difficulty)
    if payload.categories:
        query = query.where(Question.category.in_(payload.categories))
    questions = list(db.scalars(query).all())
    if not payload.include_seen:
        seen = set(db.scalars(select(UserAnswer.question_id).distinct()).all())
        questions = [q for q in questions if q.id not in seen]
    if not questions:
        raise HTTPException(400, "По выбранным фильтрам вопросов не найдено.")
    if len(questions) < payload.count:
        count = len(questions)
    else:
        count = payload.count
    random.shuffle(questions)
    if payload.mode == "mixed" and len(payload.categories) != 1:
        # Reduce long streaks from one category while keeping random selection.
        grouped = defaultdict(list)
        for q in questions:
            grouped[q.category].append(q)
        ordered, last = [], None
        while any(grouped.values()) and len(ordered) < count:
            choices = [k for k, v in grouped.items() if v and k != last]
            if not choices:
                choices = [k for k, v in grouped.items() if v]
            key = random.choice(choices)
            ordered.append(grouped[key].pop())
            last = key
        questions = ordered
    else:
        questions = questions[:count]
    session_id = str(uuid.uuid4())
    session = QuizSession(
        id=session_id,
        question_ids_json=json.dumps([q.id for q in questions]),
        mode=payload.mode,
    )
    db.add(session)
    db.commit()
    return {
        "session_id": session_id,
        "mode": payload.mode,
        "total": len(questions),
        "questions": [question_to_public(q) for q in questions],
    }

@router.post("/quizzes/{session_id}/answer")
def answer(session_id: str, payload: AnswerRequest, db: Session = Depends(get_db)):
    session = db.get(QuizSession, session_id)
    if session is None:
        raise HTTPException(404, "Квиз не найден.")
    if session.status != "active":
        raise HTTPException(409, "Этот квиз уже завершён.")
    ids = json.loads(session.question_ids_json)
    if payload.question_id not in ids:
        raise HTTPException(400, "Вопрос не относится к этой сессии.")
    existing = db.scalar(select(UserAnswer).where(
        UserAnswer.session_id == session_id,
        UserAnswer.question_id == payload.question_id
    ))
    if existing:
        raise HTTPException(409, "На этот вопрос уже дан ответ.")
    q = db.get(Question, payload.question_id)
    if q is None:
        raise HTTPException(404, "Вопрос не найден.")
    option_ids = {x["id"] for x in json.loads(q.options_json)}
    if payload.selected_option not in option_ids:
        raise HTTPException(400, "Некорректный вариант ответа.")
    correct = payload.selected_option == q.correct_answer
    db.add(UserAnswer(
        session_id=session_id, question_id=q.id,
        selected_option=payload.selected_option, is_correct=correct
    ))
    db.commit()
    return {
        "is_correct": correct,
        "correct_answer": q.correct_answer,
        "explanation": q.explanation,
        "wrong_answers_explanation": json.loads(q.wrong_explanations_json),
        "interesting_fact": q.interesting_fact,
        "source": json.loads(q.source_json),
        "answered": db.scalar(select(func.count(UserAnswer.id)).where(UserAnswer.session_id == session_id)),
        "total": len(ids),
    }

@router.post("/quizzes/{session_id}/finish")
def finish_quiz(session_id: str, db: Session = Depends(get_db)):
    session = db.get(QuizSession, session_id)
    if session is None:
        raise HTTPException(404, "Квиз не найден.")
    ids = json.loads(session.question_ids_json)
    answers = list(db.scalars(select(UserAnswer).where(UserAnswer.session_id == session_id)).all())
    correct = sum(1 for a in answers if a.is_correct)
    if session.status == "active":
        session.status = "finished"
        session.finished_at = datetime.utcnow()
        db.commit()
    answer_map = {a.question_id: a for a in answers}
    details = []
    for qid in ids:
        q = db.get(Question, qid)
        a = answer_map.get(qid)
        if q:
            details.append({
                "question": question_to_public(q, reveal=True),
                "selected_option": a.selected_option if a else None,
                "is_correct": a.is_correct if a else False,
                "skipped": a is None,
            })
    return {
        "session_id": session_id, "total": len(ids), "answered": len(answers),
        "correct": correct, "wrong": len(answers) - correct,
        "skipped": len(ids) - len(answers),
        "accuracy": round(correct / len(ids) * 100) if ids else 0,
        "details": details,
    }

@router.post("/favorites/{question_id}")
def toggle_favorite(question_id: str, db: Session = Depends(get_db)):
    if db.get(Question, question_id) is None:
        raise HTTPException(404, "Вопрос не найден.")
    favorite = db.get(Favorite, question_id)
    if favorite:
        db.delete(favorite)
        db.commit()
        return {"favorite": False}
    db.add(Favorite(question_id=question_id))
    db.commit()
    return {"favorite": True}

@router.get("/favorites")
def favorites(db: Session = Depends(get_db)):
    ids = list(db.scalars(select(Favorite.question_id)).all())
    questions = [db.get(Question, qid) for qid in ids]
    return [question_to_public(q, reveal=True) for q in questions if q]
