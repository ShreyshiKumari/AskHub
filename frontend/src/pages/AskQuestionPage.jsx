import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Check, Loader2, Plus, Sparkles, Tag as TagIcon, X } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function AskQuestionPage() {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();

  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [tags, setTags] = useState([]);
  const [tagInput, setTagInput] = useState("");

  const [similarQuestions, setSimilarQuestions] = useState([]);
  const [loadingSimilar, setLoadingSimilar] = useState(false);

  const [suggestedTags, setSuggestedTags] = useState([]);
  const [loadingTags, setLoadingTags] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  // Live debounced TF-IDF similar question lookup as user types title
  useEffect(() => {
    const trimmed = title.trim();
    if (trimmed.length < 4) {
      setSimilarQuestions([]);
      setLoadingSimilar(false);
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(() => {
      setLoadingSimilar(true);
      api
        .findSimilar(trimmed, controller.signal)
        .then((res) => setSimilarQuestions(res.similar_questions || []))
        .catch((err) => {
          if (err.name !== "AbortError") setSimilarQuestions([]);
        })
        .finally(() => {
          if (!controller.signal.aborted) setLoadingSimilar(false);
        });
    }, 300);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [title]);

  // Live debounced ML tag suggestions from title + body
  useEffect(() => {
    const combined = `${title} ${body}`.trim();
    if (combined.length < 6) {
      setSuggestedTags([]);
      setLoadingTags(false);
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(() => {
      setLoadingTags(true);
      api
        .suggestTags(title, body, controller.signal)
        .then((res) => setSuggestedTags(res.suggestions || []))
        .catch((err) => {
          if (err.name !== "AbortError") setSuggestedTags([]);
        })
        .finally(() => {
          if (!controller.signal.aborted) setLoadingTags(false);
        });
    }, 350);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [title, body]);

  const addTag = (raw) => {
    const normalized = raw.trim().toLowerCase().replace(/\s+/g, "-");
    if (!normalized || tags.includes(normalized) || tags.length >= 5) return;
    setTags((prev) => [...prev, normalized]);
  };

  const removeTag = (tagToRemove) => {
    setTags((prev) => prev.filter((t) => t !== tagToRemove));
  };

  const toggleSuggestedTag = (tagName) => {
    if (tags.includes(tagName)) {
      removeTag(tagName);
    } else {
      addTag(tagName);
    }
  };

  const handleTagKeyDown = (e) => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      if (tagInput.trim()) {
        addTag(tagInput);
        setTagInput("");
      }
    } else if (e.key === "Backspace" && !tagInput && tags.length > 0) {
      removeTag(tags[tags.length - 1]);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const finalTags = [...tags];
    if (tagInput.trim() && finalTags.length < 5) {
      const pending = tagInput.trim().toLowerCase().replace(/\s+/g, "-");
      if (pending && !finalTags.includes(pending)) {
        finalTags.push(pending);
      }
    }

    if (finalTags.length === 0) {
      setError("Please add at least one tag (or click a suggested tag).");
      return;
    }

    setSubmitting(true);
    setError("");
    try {
      const res = await api.createQuestion({ title, body, tags: finalTags });
      navigate(`/questions/${res.question.id}`);
    } catch (err) {
      setError(err.message || "Failed to publish question.");
    } finally {
      setSubmitting(false);
    }
  };

  if (authLoading) {
    return (
      <div className="detail-container">
        <div className="skeleton-card tall" />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="detail-container">
        <div className="card empty-state">
          <h2>Sign in to ask a question</h2>
          <p className="muted">You need an AskHub account to publish a new question.</p>
          <div className="empty-actions">
            <Link to="/login" className="btn btn-primary">
              Log in
            </Link>
            <Link to="/register" className="btn btn-secondary">
              Sign up
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="detail-container">
      <div>
        <h1 style={{ margin: "0 0 0.25rem" }}>Ask a Public Question</h1>
        <p className="muted small">
          As you type, AskHub checks for similar existing questions and recommends tags using TF-IDF.
        </p>
      </div>

      {error && (
        <div className="alert alert-error" role="alert">
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="card detail-card stack-form">
        <label className="field">
          <span>Title</span>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. How to fix CORS errors between React Vite and Flask?"
            required
            minLength={8}
            maxLength={200}
          />
        </label>

        {(loadingSimilar || similarQuestions.length > 0) && (
          <div className="ml-panel" aria-live="polite">
            <div className="ml-panel-header">
              <span className="ml-panel-title">
                <Sparkles size={15} />
                <span>Similar existing questions (reduce duplicates)</span>
              </span>
              {loadingSimilar && <Loader2 size={14} className="spin" />}
            </div>

            {similarQuestions.length > 0 && (
              <ul className="similar-list">
                {similarQuestions.map((item) => (
                  <li key={item.id} className="similar-item">
                    <Link to={`/questions/${item.id}`} target="_blank" rel="noreferrer">
                      {item.title}
                    </Link>
                    <span className="similar-badges">
                      <span className="sim-score">{Math.round(item.similarity * 100)}% match</span>
                      <span>
                        {item.answer_count} {item.answer_count === 1 ? "answer" : "answers"}
                      </span>
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        <label className="field">
          <span>Body</span>
          <textarea
            rows={8}
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="Include context, what you tried, and code snippets wrapped in ```fences```..."
            required
            minLength={15}
          />
        </label>

        <div className="field">
          <span>Tags (up to 5 — press Enter or comma to add)</span>
          <div className="tag-input-box">
            {tags.map((tagName) => (
              <span key={tagName} className="tag-pill active">
                <span>{tagName}</span>
                <button
                  type="button"
                  className="tag-remove-btn"
                  onClick={() => removeTag(tagName)}
                  aria-label={`Remove ${tagName}`}
                >
                  <X size={12} />
                </button>
              </span>
            ))}
            {tags.length < 5 && (
              <input
                type="text"
                className="tag-raw-input"
                value={tagInput}
                onChange={(e) => setTagInput(e.target.value)}
                onKeyDown={handleTagKeyDown}
                placeholder={tags.length === 0 ? "e.g. python, flask, react" : "Add another tag..."}
              />
            )}
          </div>
        </div>

        {(loadingTags || suggestedTags.length > 0) && (
          <div className="suggested-tags-box">
            <div className="suggested-tags-label">
              <TagIcon size={14} />
              <span>ML Suggested Tags:</span>
              {loadingTags && <Loader2 size={13} className="spin" />}
            </div>
            <div className="suggested-tags-row">
              {suggestedTags.map(({ tag }) => {
                const isSelected = tags.includes(tag);
                return (
                  <button
                    key={tag}
                    type="button"
                    className={`suggest-tag-btn ${isSelected ? "selected" : ""}`}
                    onClick={() => toggleSuggestedTag(tag)}
                    disabled={!isSelected && tags.length >= 5}
                  >
                    {isSelected ? <Check size={13} /> : <Plus size={13} />}
                    <span>{tag}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Publishing..." : "Publish Question"}
          </button>
          <Link to="/" className="btn btn-ghost">
            Cancel
          </Link>
        </div>
      </form>
    </div>
  );
}
