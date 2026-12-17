import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Check, MessageSquare, Sparkles, Tag as TagIcon, X } from "lucide-react";
import { api } from "../api/client";
import { formatRelativeTime } from "../utils/formatDate";

const SORT_OPTIONS = [
  { value: "newest", label: "Newest" },
  { value: "votes", label: "Top Voted" },
  { value: "unanswered", label: "Unanswered" },
];

export default function HomePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const q = searchParams.get("q") || "";
  const activeTag = searchParams.get("tag") || "";
  const sort = searchParams.get("sort") || "newest";
  const page = Number(searchParams.get("page") || "1");

  const [questions, setQuestions] = useState([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [tags, setTags] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .listTags()
      .then((res) => setTags(res.tags || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");

    api
      .listQuestions({ q, tag: activeTag, sort, page })
      .then((res) => {
        if (cancelled) return;
        setQuestions(res.questions || []);
        setTotal(res.total || 0);
        setPages(res.pages || 1);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err.message || "Failed to load questions.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [q, activeTag, sort, page]);

  const updateParam = (updates) => {
    const next = new URLSearchParams(searchParams);
    Object.entries(updates).forEach(([key, val]) => {
      if (!val) next.delete(key);
      else next.set(key, String(val));
    });
    if (!("page" in updates)) {
      next.delete("page");
    }
    setSearchParams(next);
  };

  return (
    <div className="layout-grid">
      <section className="main-col">
        <div className="feed-header">
          <div>
            <h1>
              {activeTag ? `Questions tagged [${activeTag}]` : q ? `Search: "${q}"` : "All Questions"}
            </h1>
            <p className="muted">
              {total} {total === 1 ? "question" : "questions"}
              {q || activeTag ? " matching your filters" : " across the community"}
            </p>
          </div>
          <Link to="/ask" className="btn btn-primary">
            Ask Question
          </Link>
        </div>

        <div className="toolbar">
          <div className="sort-tabs" role="tablist" aria-label="Sort questions">
            {SORT_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                className={`sort-tab ${sort === opt.value ? "active" : ""}`}
                onClick={() => updateParam({ sort: opt.value })}
              >
                {opt.label}
              </button>
            ))}
          </div>

          {(q || activeTag) && (
            <div className="active-filters">
              {q && (
                <button
                  type="button"
                  className="filter-chip"
                  onClick={() => updateParam({ q: "" })}
                >
                  <span>Search: {q}</span>
                  <X size={13} />
                </button>
              )}
              {activeTag && (
                <button
                  type="button"
                  className="filter-chip"
                  onClick={() => updateParam({ tag: "" })}
                >
                  <span>Tag: {activeTag}</span>
                  <X size={13} />
                </button>
              )}
            </div>
          )}
        </div>

        {error && (
          <div className="alert alert-error" role="alert">
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="skeleton-list" aria-busy="true">
            {[1, 2, 3].map((n) => (
              <div key={n} className="skeleton-card" />
            ))}
          </div>
        ) : questions.length === 0 ? (
          <div className="empty-state card">
            <MessageSquare size={34} className="muted" />
            <h3>No questions found</h3>
            <p className="muted">
              {q || activeTag
                ? "Try clearing a filter or broadening your search terms."
                : "Be the first developer to start a discussion on AskHub."}
            </p>
            <div className="empty-actions">
              {(q || activeTag) && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setSearchParams({})}
                >
                  Reset filters
                </button>
              )}
              <Link to="/ask" className="btn btn-primary">
                Ask a Question
              </Link>
            </div>
          </div>
        ) : (
          <div className="question-list">
            {questions.map((question) => {
              const hasAccepted = Boolean(question.accepted_answer_id);
              const hasAnswers = question.answer_count > 0;
              return (
                <article key={question.id} className="question-card card">
                  <div className="question-stats">
                    <div className="stat-box">
                      <strong>{question.vote_score}</strong>
                      <span>{question.vote_score === 1 ? "vote" : "votes"}</span>
                    </div>
                    <div
                      className={`stat-box ${
                        hasAccepted ? "stat-accepted" : hasAnswers ? "stat-answered" : ""
                      }`}
                    >
                      <strong className="stat-count-inline">
                        {hasAccepted && <Check size={13} />}
                        {question.answer_count}
                      </strong>
                      <span>{question.answer_count === 1 ? "answer" : "answers"}</span>
                    </div>
                  </div>

                  <div className="question-summary">
                    <h2 className="question-title">
                      <Link to={`/questions/${question.id}`}>{question.title}</Link>
                    </h2>
                    <p className="question-excerpt">
                      {question.body.length > 190
                        ? `${question.body.slice(0, 190)}...`
                        : question.body}
                    </p>
                    <div className="question-footer">
                      <div className="tag-list">
                        {question.tags.map((tagName) => (
                          <button
                            key={tagName}
                            type="button"
                            className={`tag-pill ${activeTag === tagName ? "active" : ""}`}
                            onClick={() => updateParam({ tag: activeTag === tagName ? "" : tagName })}
                          >
                            {tagName}
                          </button>
                        ))}
                      </div>
                      <div className="question-meta">
                        <span className="author-name">{question.author?.username || "user"}</span>
                        <span className="dot">•</span>
                        <span>asked {formatRelativeTime(question.created_at)}</span>
                      </div>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}

        {pages > 1 && (
          <div className="pagination">
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={page <= 1}
              onClick={() => updateParam({ page: page - 1 })}
            >
              Previous
            </button>
            <span className="muted">
              Page {page} of {pages}
            </span>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={page >= pages}
              onClick={() => updateParam({ page: page + 1 })}
            >
              Next
            </button>
          </div>
        )}
      </section>

      <aside className="side-col">
        <div className="card sidebar-card">
          <div className="sidebar-title">
            <Sparkles size={16} className="accent-icon" />
            <h3>Smart Duplicate Guard</h3>
          </div>
          <p className="muted small">
            AskHub uses scikit-learn TF-IDF cosine similarity to surface existing answers and suggest
            relevant tags while you draft a question.
          </p>
          <Link to="/ask" className="btn btn-secondary btn-sm full-width">
            Try it on Ask Question
          </Link>
        </div>

        <div className="card sidebar-card">
          <div className="sidebar-title">
            <TagIcon size={16} />
            <h3>Popular Tags</h3>
          </div>
          {tags.length === 0 ? (
            <p className="muted small">No tags yet.</p>
          ) : (
            <div className="sidebar-tags">
              {tags.slice(0, 16).map((t) => (
                <button
                  key={t.name}
                  type="button"
                  className={`tag-pill ${activeTag === t.name ? "active" : ""}`}
                  onClick={() => updateParam({ tag: activeTag === t.name ? "" : t.name })}
                >
                  <span>{t.name}</span>
                  <span className="tag-count">{t.count}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}
