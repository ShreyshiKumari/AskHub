import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function AskQuestionPage() {
  const navigate = useNavigate();
  const { user } = useAuth();

  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [tagsInput, setTagsInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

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

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const tags = tagsInput
        .split(",")
        .map((t) => t.trim().toLowerCase())
        .filter(Boolean);
      const res = await api.createQuestion({ title, body, tags });
      navigate(`/questions/${res.question.id}`);
    } catch (err) {
      setError(err.message || "Failed to create question.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="detail-container">
      <h1>Ask a Public Question</h1>
      {error && (
        <div className="alert alert-error" role="alert">
          <span>{error}</span>
        </div>
      )}
      <form onSubmit={handleSubmit} className="card stack-form">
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
        <label className="field">
          <span>Body</span>
          <textarea
            rows={8}
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="Describe what you tried, expected behavior, and error messages..."
            required
            minLength={15}
          />
        </label>
        <label className="field">
          <span>Tags (comma separated, up to 5)</span>
          <input
            type="text"
            value={tagsInput}
            onChange={(e) => setTagsInput(e.target.value)}
            placeholder="python, flask, react"
            required
          />
        </label>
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
