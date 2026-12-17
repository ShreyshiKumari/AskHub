from flask import Blueprint, g, jsonify, request

from app.auth_utils import login_required
from app.extensions import db
from app.models import Answer, Question

answers_bp = Blueprint("answers", __name__, url_prefix="/api")


@answers_bp.post("/questions/<int:question_id>/answers")
@login_required
def create_answer(question_id: int):
    question = db.session.get(Question, question_id)
    if not question:
        return jsonify({"error": "Question not found"}), 404

    data = request.get_json(silent=True) or {}
    body = (data.get("body") or "").strip()
    if len(body) < 10:
        return jsonify({"error": "Answer must be at least 10 characters"}), 400

    answer = Answer(body=body, question_id=question.id, author_id=g.current_user.id)
    db.session.add(answer)
    db.session.commit()

    return jsonify({"answer": answer.to_dict(g.current_user.id)}), 201


@answers_bp.put("/answers/<int:answer_id>")
@login_required
def update_answer(answer_id: int):
    answer = db.session.get(Answer, answer_id)
    if not answer:
        return jsonify({"error": "Answer not found"}), 404
    if answer.author_id != g.current_user.id:
        return jsonify({"error": "Only the answer author can edit this answer"}), 403

    data = request.get_json(silent=True) or {}
    body = (data.get("body") or "").strip()
    if len(body) < 10:
        return jsonify({"error": "Answer must be at least 10 characters"}), 400

    answer.body = body
    db.session.commit()
    return jsonify({"answer": answer.to_dict(g.current_user.id)}), 200


@answers_bp.delete("/answers/<int:answer_id>")
@login_required
def delete_answer(answer_id: int):
    answer = db.session.get(Answer, answer_id)
    if not answer:
        return jsonify({"error": "Answer not found"}), 404
    if answer.author_id != g.current_user.id:
        return jsonify({"error": "Only the answer author can delete this answer"}), 403

    question = answer.question
    if question and question.accepted_answer_id == answer.id:
        question.accepted_answer_id = None

    db.session.delete(answer)
    db.session.commit()
    return jsonify({"message": "Answer deleted"}), 200


@answers_bp.post("/answers/<int:answer_id>/accept")
@login_required
def accept_answer(answer_id: int):
    answer = db.session.get(Answer, answer_id)
    if not answer:
        return jsonify({"error": "Answer not found"}), 404

    question = answer.question
    if not question or question.author_id != g.current_user.id:
        return jsonify({"error": "Only the question author can accept an answer"}), 403

    if question.accepted_answer_id == answer.id:
        question.accepted_answer_id = None
    else:
        question.accepted_answer_id = answer.id

    db.session.commit()
    return jsonify(
        {
            "accepted_answer_id": question.accepted_answer_id,
            "answer": answer.to_dict(g.current_user.id),
        }
    ), 200
