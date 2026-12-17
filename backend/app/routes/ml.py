from flask import Blueprint, jsonify, request

from app.ml import find_similar_questions, suggest_tags
from app.models import Question

ml_bp = Blueprint("ml", __name__, url_prefix="/api")


def _load_question_dicts() -> list[dict]:
    questions = Question.query.all()
    return [q.to_dict() for q in questions]


@ml_bp.route("/similar", methods=["GET", "POST"])
def similar_questions():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or data.get("q") or "").strip()
        body = (data.get("body") or "").strip()
        raw_limit = data.get("limit", 5)
        raw_exclude = data.get("exclude_id")
    else:
        title = (request.args.get("title") or request.args.get("q") or "").strip()
        body = (request.args.get("body") or "").strip()
        raw_limit = request.args.get("limit", 5)
        raw_exclude = request.args.get("exclude_id")

    try:
        limit = min(10, max(1, int(raw_limit)))
        exclude_id = int(raw_exclude) if raw_exclude not in (None, "") else None
    except ValueError:
        return jsonify({"error": "Invalid query parameter"}), 400

    query_text = f"{title} {body}".strip()
    if len(query_text) < 3:
        return jsonify({"similar_questions": [], "query": query_text}), 200

    questions = _load_question_dicts()
    matches = find_similar_questions(
        query_text,
        questions,
        limit=limit,
        exclude_id=exclude_id,
    )
    return jsonify({"similar_questions": matches, "query": title or query_text}), 200


@ml_bp.route("/suggest-tags", methods=["GET", "POST"])
def suggest_question_tags():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        body = (data.get("body") or "").strip()
        raw_limit = data.get("limit", 5)
    else:
        title = (request.args.get("title") or "").strip()
        body = (request.args.get("body") or "").strip()
        raw_limit = request.args.get("limit", 5)

    try:
        limit = min(8, max(1, int(raw_limit)))
    except ValueError:
        return jsonify({"error": "Invalid limit parameter"}), 400

    questions = _load_question_dicts()
    suggestions = suggest_tags(title, body, questions, limit=limit)
    return jsonify(
        {
            "tags": [item["tag"] for item in suggestions],
            "suggestions": suggestions,
        }
    ), 200
