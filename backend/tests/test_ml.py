from app.ml import find_similar_questions, suggest_tags


SAMPLE_CORPUS = [
    {
        "id": 1,
        "title": "How to configure SQLAlchemy with Flask and PostgreSQL?",
        "body": "Using Flask-SQLAlchemy with SQLite in dev and PostgreSQL in production.",
        "tags": ["python", "flask", "sqlalchemy", "postgresql"],
        "vote_score": 5,
        "answer_count": 2,
        "accepted_answer_id": 10,
    },
    {
        "id": 2,
        "title": "How to fix CORS error in React Vite calling Flask API?",
        "body": "Browser blocks preflight OPTIONS request from localhost:5173 to Flask.",
        "tags": ["react", "vite", "flask"],
        "vote_score": 3,
        "answer_count": 1,
        "accepted_answer_id": None,
    },
    {
        "id": 3,
        "title": "How to center a div vertically using CSS Flexbox?",
        "body": "Using display flex align-items center and justify-content center.",
        "tags": ["css", "frontend"],
        "vote_score": 2,
        "answer_count": 1,
        "accepted_answer_id": None,
    },
]


def test_find_similar_questions_ranks_most_relevant_first():
    results = find_similar_questions(
        "Flask PostgreSQL SQLAlchemy configuration",
        SAMPLE_CORPUS,
        limit=3,
    )
    assert len(results) >= 1
    assert results[0]["id"] == 1
    assert results[0]["similarity"] > 0.2


def test_find_similar_questions_respects_exclude_id_and_short_queries():
    assert find_similar_questions("", SAMPLE_CORPUS) == []
    assert find_similar_questions("hi", SAMPLE_CORPUS) == []

    results = find_similar_questions(
        "Flask PostgreSQL SQLAlchemy",
        SAMPLE_CORPUS,
        exclude_id=1,
    )
    assert all(item["id"] != 1 for item in results)


def test_find_similar_questions_handles_empty_corpus():
    assert find_similar_questions("How to use scikit-learn TF-IDF?", []) == []


def test_suggest_tags_returns_relevant_tags():
    suggestions = suggest_tags(
        "TF-IDF cosine similarity duplicate detection in scikit-learn",
        "Using Python and Flask REST API to suggest tags automatically",
        existing_questions=SAMPLE_CORPUS,
        limit=5,
    )
    tag_names = [item["tag"] for item in suggestions]
    assert "scikit-learn" in tag_names
    assert "python" in tag_names or "flask" in tag_names
    assert all(0.0 < item["score"] <= 1.0 for item in suggestions)
