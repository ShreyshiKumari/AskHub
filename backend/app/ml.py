from collections import defaultdict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Curated developer topic profiles so tag suggestions work cleanly even on a fresh database.
DEFAULT_TAG_PROFILES: dict[str, str] = {
    "python": "python pip virtualenv venv decorator asyncio list comprehension dict python3",
    "flask": "flask blueprint sqlalchemy app factory jinja2 cors werkzeug flask-cors route",
    "react": "react jsx usestate useeffect hook component props context router vite frontend",
    "vite": "vite bundler dev server hmr import meta env build proxy react",
    "javascript": "javascript js es6 promise async await fetch array object closure dom",
    "typescript": "typescript ts interface type generic tsconfig compiler typecheck",
    "sqlalchemy": "sqlalchemy orm model relationship session query sqlite postgresql migration",
    "sqlite": "sqlite sqlite3 database file lock in-memory sql table",
    "postgresql": "postgresql postgres psycopg2 database connection pool pg sql",
    "jwt": "jwt json web token bearer authorization header decode pyjwt refresh logout",
    "authentication": "auth login register signup password hash bcrypt session token user",
    "scikit-learn": "scikit-learn sklearn tfidf tfidfvectorizer cosine similarity ml vectorize model",
    "machine-learning": "machine learning ml nlp classification clustering similarity recommendation feature",
    "rest-api": "rest api endpoint json http status code post get put delete cors request response",
    "pytest": "pytest unit test fixture mock assert test client coverage",
    "docker": "docker dockerfile docker-compose container image volume port build",
    "css": "css flexbox grid responsive layout styling tailwind dark mode media query",
    "git": "git commit branch merge push pull rebase conflict repository",
    "security": "security xss csrf cors sanitization secret hash permission validation",
    "performance": "performance slow optimize query index cache debounce latency memory",
}


def _build_question_document(question: dict) -> str:
    title = (question.get("title") or "").strip()
    body = (question.get("body") or "").strip()[:500]
    tags = " ".join(question.get("tags") or [])
    # Repeat title to give title terms higher TF-IDF weight than body prose.
    return f"{title} {title} {tags} {body}".strip()


def _compute_tfidf_similarities(query_text: str, documents: list[str]) -> list[float]:
    if not query_text.strip() or not documents:
        return []

    corpus = documents + [query_text]
    for stop_words in ("english", None):
        try:
            vectorizer = TfidfVectorizer(
                stop_words=stop_words,
                ngram_range=(1, 2),
                lowercase=True,
                token_pattern=r"(?u)\b[a-zA-Z0-9_+#.-]{2,}\b",
            )
            matrix = vectorizer.fit_transform(corpus)
            sims = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
            return [float(s) for s in sims]
        except ValueError:
            continue
    return [0.0] * len(documents)


def find_similar_questions(
    query_text: str,
    questions: list[dict],
    *,
    limit: int = 5,
    min_score: float = 0.08,
    exclude_id: int | None = None,
) -> list[dict]:
    """Return top similar questions ranked by TF-IDF cosine similarity."""
    cleaned_query = (query_text or "").strip()
    if len(cleaned_query) < 3 or not questions:
        return []

    candidates = [q for q in questions if exclude_id is None or q.get("id") != exclude_id]
    if not candidates:
        return []

    documents = [_build_question_document(q) for q in candidates]
    scores = _compute_tfidf_similarities(cleaned_query, documents)

    ranked = []
    for question, score in zip(candidates, scores):
        if score >= min_score:
            ranked.append(
                {
                    "id": question["id"],
                    "title": question["title"],
                    "tags": question.get("tags", []),
                    "vote_score": question.get("vote_score", 0),
                    "answer_count": question.get("answer_count", 0),
                    "accepted_answer_id": question.get("accepted_answer_id"),
                    "similarity": round(score, 4),
                }
            )

    ranked.sort(key=lambda item: item["similarity"], reverse=True)
    return ranked[:limit]


def suggest_tags(
    title: str,
    body: str = "",
    existing_questions: list[dict] | None = None,
    *,
    limit: int = 5,
    min_score: float = 0.05,
) -> list[dict]:
    """Suggest relevant tags using TF-IDF cosine similarity over tagged questions and topic profiles."""
    query_text = f"{(title or '').strip()} {(title or '').strip()} {(body or '').strip()[:600]}".strip()
    if len(query_text) < 3:
        return []

    documents: list[str] = []
    doc_tags: list[tuple[list[str], float]] = []

    for tag_name, profile_text in DEFAULT_TAG_PROFILES.items():
        documents.append(f"{tag_name} {profile_text}")
        doc_tags.append(([tag_name], 1.0))

    for q in existing_questions or []:
        tags = q.get("tags") or []
        if tags:
            documents.append(_build_question_document(q))
            doc_tags.append((tags, 1.25))

    scores = _compute_tfidf_similarities(query_text, documents)
    tag_scores: dict[str, float] = defaultdict(float)

    for (tags, weight), sim in zip(doc_tags, scores):
        if sim < min_score:
            continue
        for tag in tags:
            tag_scores[tag] = max(tag_scores[tag], sim * weight)

    # Boost explicit mentions of known or corpus tags in the question text.
    lowered_query = f" {query_text.lower()} "
    for tag in list(DEFAULT_TAG_PROFILES.keys()) + [
        t for q in (existing_questions or []) for t in (q.get("tags") or [])
    ]:
        if f" {tag.lower()} " in lowered_query or f"#{tag.lower()}" in lowered_query:
            tag_scores[tag] = max(tag_scores[tag], 0.65)

    suggestions = [
        {"tag": tag, "score": round(min(score, 1.0), 4)}
        for tag, score in tag_scores.items()
        if score >= min_score
    ]
    suggestions.sort(key=lambda item: item["score"], reverse=True)
    return suggestions[:limit]
