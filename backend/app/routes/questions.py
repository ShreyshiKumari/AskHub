import re
from flask import Blueprint, g, jsonify, request
from sqlalchemy import func, or_

from app.auth_utils import load_optional_user, login_required
from app.extensions import db
from app.models import Answer, Question, Tag, question_tags

questions_bp = Blueprint("questions", __name__, url_prefix="/api")

TAG_RE = re.compile(r"^[a-z0-9][a-z0-9.+#-]{0,30}$")


def _parse_tags(raw_tags) -> tuple[list[str], str | None]:
    if not isinstance(raw_tags, list):
        return [], "Tags must be provided as a list"
    cleaned = []
    seen = set()
    for item in raw_tags:
        if not isinstance(item, str):
            continue
        tag_name = item.strip().lower().replace(" ", "-")
        if not tag_name:
            continue
        if not TAG_RE.match(tag_name):
            return [], f"Invalid tag '{item}'. Use 1-31 lowercase letters, numbers, or .+#-"
        if tag_name not in seen:
            seen.add(tag_name)
            cleaned.append(tag_name)
    if not cleaned:
        return [], "Please provide at least one tag"
    if len(cleaned) > 5:
        return [], "A question can have at most 5 tags"
    return cleaned, None


def _get_or_create_tags(tag_names: list[str]) -> list[Tag]:
    existing = {t.name: t for t in Tag.query.filter(Tag.name.in_(tag_names)).all()}
    result = []
    for name in tag_names:
        tag = existing.get(name)
        if not tag:
            tag = Tag(name=name)
            db.session.add(tag)
        result.append(tag)
    return result


@questions_bp.get("/tags")
def list_tags():
    rows = (
        db.session.query(Tag.name, func.count(question_tags.c.question_id).label("count"))
        .outerjoin(question_tags, Tag.id == question_tags.c.tag_id)
        .group_by(Tag.id)
        .order_by(func.count(question_tags.c.question_id).desc(), Tag.name.asc())
        .all()
    )
    return jsonify({"tags": [{"name": name, "count": count} for name, count in rows if count > 0]}), 200


@questions_bp.get("/questions")
def list_questions():
    current_user = load_optional_user()
    current_user_id = current_user.id if current_user else None

    search = (request.args.get("q") or "").strip()
    tag_filter = (request.args.get("tag") or "").strip().lower()
    sort_by = (request.args.get("sort") or "newest").strip().lower()

    try:
        page = max(1, int(request.args.get("page", 1)))
        per_page = min(50, max(1, int(request.args.get("per_page", 15))))
    except ValueError:
        return jsonify({"error": "Invalid pagination parameters"}), 400

    query = Question.query
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(Question.title.ilike(pattern), Question.body.ilike(pattern)))
    if tag_filter:
        query = query.filter(Question.tags.any(Tag.name == tag_filter))
    if sort_by == "unanswered":
        query = query.filter(~Question.answers.any())

    items = query.order_by(Question.created_at.desc()).all()
    if sort_by == "votes":
        items.sort(key=lambda q: (q.vote_score, q.created_at), reverse=True)

    total = len(items)
    pages = max(1, (total + per_page - 1) // per_page)
    start = (page - 1) * per_page
    paged_items = items[start : start + per_page]

    return jsonify(
        {
            "questions": [q.to_dict(current_user_id) for q in paged_items],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": pages,
        }
    ), 200


@questions_bp.post("/questions")
@login_required
def create_question():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    body = (data.get("body") or "").strip()
    tags_raw = data.get("tags") or []

    if len(title) < 8 or len(title) > 200:
        return jsonify({"error": "Title must be between 8 and 200 characters"}), 400
    if len(body) < 15:
        return jsonify({"error": "Question body must be at least 15 characters"}), 400

    tag_names, err = _parse_tags(tags_raw)
    if err:
        return jsonify({"error": err}), 400

    question = Question(
        title=title,
        body=body,
        author_id=g.current_user.id,
        tags=_get_or_create_tags(tag_names),
    )
    db.session.add(question)
    db.session.commit()

    return jsonify({"question": question.to_dict(g.current_user.id)}), 201


@questions_bp.get("/questions/<int:question_id>")
def get_question(question_id: int):
    current_user = load_optional_user()
    current_user_id = current_user.id if current_user else None

    question = db.session.get(Question, question_id)
    if not question:
        return jsonify({"error": "Question not found"}), 404

    sorted_answers = sorted(
        question.answers,
        key=lambda a: (
            0 if question.accepted_answer_id == a.id else 1,
            -a.vote_score,
            a.created_at,
        ),
    )
    return jsonify(
        {
            "question": question.to_dict(current_user_id),
            "answers": [a.to_dict(current_user_id) for a in sorted_answers],
        }
    ), 200


@questions_bp.put("/questions/<int:question_id>")
@login_required
def update_question(question_id: int):
    question = db.session.get(Question, question_id)
    if not question:
        return jsonify({"error": "Question not found"}), 404
    if question.author_id != g.current_user.id:
        return jsonify({"error": "Only the question author can edit this question"}), 403

    data = request.get_json(silent=True) or {}
    title = (data.get("title") if "title" in data else question.title or "").strip()
    body = (data.get("body") if "body" in data else question.body or "").strip()

    if len(title) < 8 or len(title) > 200:
        return jsonify({"error": "Title must be between 8 and 200 characters"}), 400
    if len(body) < 15:
        return jsonify({"error": "Question body must be at least 15 characters"}), 400

    if "tags" in data:
        tag_names, err = _parse_tags(data.get("tags"))
        if err:
            return jsonify({"error": err}), 400
        question.tags = _get_or_create_tags(tag_names)

    question.title = title
    question.body = body
    db.session.commit()

    return jsonify({"question": question.to_dict(g.current_user.id)}), 200


@questions_bp.delete("/questions/<int:question_id>")
@login_required
def delete_question(question_id: int):
    question = db.session.get(Question, question_id)
    if not question:
        return jsonify({"error": "Question not found"}), 404
    if question.author_id != g.current_user.id:
        return jsonify({"error": "Only the question author can delete this question"}), 403

    db.session.delete(question)
    db.session.commit()
    return jsonify({"message": "Question deleted"}), 200
