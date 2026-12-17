import argparse

from app import create_app
from app.extensions import db
from app.models import Answer, AnswerVote, Question, QuestionVote, Tag, User


SAMPLE_USERS = [
    {"username": "shreyshi", "email": "shreyshi@askhub.dev", "password": "password123"},
    {"username": "alex_dev", "email": "alex@askhub.dev", "password": "password123"},
    {"username": "maya_ml", "email": "maya@askhub.dev", "password": "password123"},
    {"username": "sam_ops", "email": "sam@askhub.dev", "password": "password123"},
]

SAMPLE_QUESTIONS = [
    {
        "title": "How do I configure SQLAlchemy in Flask to support both SQLite and PostgreSQL?",
        "body": (
            "I am building a Flask REST API using SQLite for local development, and I want to deploy "
            "with PostgreSQL in production without rewriting queries.\n\n"
            "What is the cleanest way to configure `DATABASE_URL` and normalize `postgres://` URLs?"
        ),
        "author": "shreyshi",
        "tags": ["python", "flask", "sqlalchemy", "postgresql", "sqlite"],
        "answers": [
            {
                "author": "alex_dev",
                "accepted": True,
                "body": (
                    "Read `DATABASE_URL` from environment variables in `config.py` and replace `postgres://` "
                    "with `postgresql+psycopg2://` if needed. Then stick to SQLAlchemy ORM queries and avoid "
                    "SQLite-specific raw SQL so the same models work seamlessly in both engines."
                ),
            },
            {
                "author": "sam_ops",
                "accepted": False,
                "body": (
                    "Also remember to include `psycopg2-binary` in `requirements.txt` and keep `sqlite:///askhub.db` "
                    "as the default fallback in `.env.example`."
                ),
            },
        ],
    },
    {
        "title": "Why does my React Vite app get a CORS error when calling Flask API?",
        "body": (
            "My Vite dev server runs on `http://localhost:5173` and my Flask backend runs on port `5000`.\n\n"
            "Every `fetch` call with an `Authorization` header fails preflight OPTIONS checks. How should I fix this?"
        ),
        "author": "alex_dev",
        "tags": ["react", "vite", "flask", "rest-api"],
        "answers": [
            {
                "author": "shreyshi",
                "accepted": True,
                "body": (
                    "Use `Flask-CORS` and explicitly allow your Vite origin (`http://localhost:5173`) under `/api/*`. "
                    "You can also configure a Vite dev proxy or pass `CORS_ORIGINS` via `.env`."
                ),
            },
        ],
    },
    {
        "title": "How to implement JWT logout and token revocation in a Flask REST API?",
        "body": (
            "JWT tokens are stateless by default, so deleting the token on the client does not invalidate it "
            "if someone captured it.\n\n"
            "How can I make `/api/auth/logout` genuinely revoke the active JWT?"
        ),
        "author": "sam_ops",
        "tags": ["jwt", "authentication", "flask", "security"],
        "answers": [
            {
                "author": "shreyshi",
                "accepted": True,
                "body": (
                    "Include a unique `jti` (UUID) claim when signing each JWT, then store revoked `jti` values "
                    "in a `revoked_tokens` table on `/api/auth/logout`. Check that table inside your token "
                    "verification decorator before trusting the payload."
                ),
            },
        ],
    },
    {
        "title": "How can I detect duplicate questions using TF-IDF and cosine similarity in scikit-learn?",
        "body": (
            "Before a user submits a new question, I want to suggest similar existing questions while they type "
            "the title.\n\n"
            "Should I use `TfidfVectorizer` with unigrams and bigrams, and how should I combine title and body text?"
        ),
        "author": "maya_ml",
        "tags": ["scikit-learn", "machine-learning", "python", "performance"],
        "answers": [
            {
                "author": "alex_dev",
                "accepted": False,
                "body": (
                    "Use `TfidfVectorizer(stop_words='english', ngram_range=(1, 2))` and weight the title higher "
                    "than the body by repeating title tokens or scoring title similarity separately. Debounce the "
                    "frontend input by ~300ms so you don't spam the API on every keystroke."
                ),
            },
        ],
    },
    {
        "title": "Best way to handle optimistic UI and loading states in React hooks?",
        "body": (
            "When users upvote or submit a form in React, what pattern keeps loading, error, and stale request "
            "states clean without extra state management libraries?"
        ),
        "author": "alex_dev",
        "tags": ["react", "javascript", "css"],
        "answers": [],
    },
    {
        "title": "How to package a Flask backend and React Vite frontend with Docker Compose?",
        "body": (
            "I want contributors to spin up both the Flask API and the built React frontend with one command.\n\n"
            "Should the frontend container serve static Vite assets via Nginx and proxy `/api` to the backend service?"
        ),
        "author": "sam_ops",
        "tags": ["docker", "flask", "react", "vite"],
        "answers": [
            {
                "author": "maya_ml",
                "accepted": True,
                "body": (
                    "Yes! Build the Vite bundle in a multi-stage `node` -> `nginx` Dockerfile, and add a `proxy_pass "
                    "http://backend:5000;` block for `/api/` in `nginx.conf` so browser requests avoid cross-origin issues."
                ),
            },
        ],
    },
]


def seed_database(reset: bool = False) -> dict:
    if reset:
        db.drop_all()
        db.create_all()

    if User.query.first() is not None:
        return {"status": "skipped", "reason": "Database already contains data"}

    users_by_name: dict[str, User] = {}
    for item in SAMPLE_USERS:
        user = User(username=item["username"], email=item["email"])
        user.set_password(item["password"])
        db.session.add(user)
        users_by_name[item["username"]] = user
    db.session.flush()

    tags_cache: dict[str, Tag] = {}

    def get_tag(name: str) -> Tag:
        if name not in tags_cache:
            tag = Tag(name=name)
            db.session.add(tag)
            tags_cache[name] = tag
        return tags_cache[name]

    created_questions: list[Question] = []
    created_answers: list[Answer] = []

    for q_data in SAMPLE_QUESTIONS:
        question = Question(
            title=q_data["title"],
            body=q_data["body"],
            author_id=users_by_name[q_data["author"]].id,
            tags=[get_tag(t) for t in q_data["tags"]],
        )
        db.session.add(question)
        db.session.flush()
        created_questions.append(question)

        for a_data in q_data["answers"]:
            answer = Answer(
                body=a_data["body"],
                question_id=question.id,
                author_id=users_by_name[a_data["author"]].id,
            )
            db.session.add(answer)
            db.session.flush()
            created_answers.append(answer)
            if a_data.get("accepted"):
                question.accepted_answer_id = answer.id

    # Add sample votes for realistic initial scores
    sample_q_votes = [
        (0, "alex_dev", 1),
        (0, "maya_ml", 1),
        (0, "sam_ops", 1),
        (1, "shreyshi", 1),
        (1, "maya_ml", 1),
        (2, "alex_dev", 1),
        (3, "shreyshi", 1),
        (3, "sam_ops", 1),
    ]
    for q_idx, uname, val in sample_q_votes:
        db.session.add(
            QuestionVote(
                user_id=users_by_name[uname].id,
                question_id=created_questions[q_idx].id,
                value=val,
            )
        )

    if created_answers:
        db.session.add(
            AnswerVote(user_id=users_by_name["shreyshi"].id, answer_id=created_answers[0].id, value=1)
        )
        db.session.add(
            AnswerVote(user_id=users_by_name["maya_ml"].id, answer_id=created_answers[0].id, value=1)
        )

    db.session.commit()
    return {
        "status": "seeded",
        "users": len(users_by_name),
        "questions": len(created_questions),
        "answers": len(created_answers),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed AskHub database with sample data.")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate tables before seeding.")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        result = seed_database(reset=args.reset)
        print(result)
