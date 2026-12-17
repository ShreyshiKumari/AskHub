from flask import Blueprint, g, jsonify, request

from app.auth_utils import login_required
from app.extensions import db
from app.models import Answer, AnswerVote, Question, QuestionVote

votes_bp = Blueprint("votes", __name__, url_prefix="/api")


def _apply_vote(target, vote_model, fk_column: str, user_id: int, value: int):
    existing = vote_model.query.filter_by(**{"user_id": user_id, fk_column: target.id}).first()

    if value == 0:
        if existing:
            db.session.delete(existing)
    elif existing:
        if existing.value == value:
            db.session.delete(existing)
        else:
            existing.value = value
    else:
        db.session.add(vote_model(**{"user_id": user_id, fk_column: target.id, "value": value}))

    db.session.commit()
    db.session.refresh(target)
    return {
        "vote_score": target.vote_score,
        "user_vote": target.user_vote_value(user_id),
    }


def _parse_vote_value() -> tuple[int | None, tuple | None]:
    data = request.get_json(silent=True) or {}
    value = data.get("value")
    if value not in (1, -1, 0):
        return None, (jsonify({"error": "Vote value must be 1, -1, or 0"}), 400)
    return value, None


@votes_bp.post("/questions/<int:question_id>/vote")
@login_required
def vote_question(question_id: int):
    question = db.session.get(Question, question_id)
    if not question:
        return jsonify({"error": "Question not found"}), 404

    value, err_resp = _parse_vote_value()
    if err_resp:
        return err_resp

    result = _apply_vote(question, QuestionVote, "question_id", g.current_user.id, value)
    return jsonify(result), 200


@votes_bp.post("/answers/<int:answer_id>/vote")
@login_required
def vote_answer(answer_id: int):
    answer = db.session.get(Answer, answer_id)
    if not answer:
        return jsonify({"error": "Answer not found"}), 404

    value, err_resp = _parse_vote_value()
    if err_resp:
        return err_resp

    result = _apply_vote(answer, AnswerVote, "answer_id", g.current_user.id, value)
    return jsonify(result), 200
