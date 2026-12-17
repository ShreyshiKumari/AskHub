import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Edit3, Trash2 } from "lucide-react";
import { api } from "../api/client";
import RichText from "../components/RichText";
import VoteControl from "../components/VoteControl";
import { useAuth } from "../context/AuthContext";
import { formatRelativeTime } from "../utils/formatDate";

export default function QuestionDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [question, setQuestion] = useState(null);
  const [answers, setAnswers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");

  // Question editing
  const [editingQuestion, setEditingQuestion] = useState(false);
  const [editTitle, setEditTitle] = useState("");
  const [editBody, setEditBody] = useState("");
  const [editTags, setEditTags] = useState("");
  const [savingQuestion, setSavingQuestion] = useState(false);

  // New answer
  const [answerBody, setAnswerBody] = useState("");
  const [submittingAnswer, setSubmittingAnswer] = useState(false);

  // Answer editing
  const [editingAnswerId, setEditingAnswerId] = useState(null);
  const [editingAnswerBody, setEditingAnswerBody] = useState("");
  const [busyId, setBusyId] = useState(null);

  const loadDetail = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.getQuestion(id);
      setQuestion(data.question);
      setAnswers(data.answers || []);
    } catch (err) {
      setError(err.message || "Unable to load question.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDetail();
  }, [id, user?.id]);

  const handleQuestionVote = async (value) => {
    if (!user) {
      setActionError("Please log in to vote on questions.");
      return;
    }
    setActionError("");
    setBusyId("q-vote");
    try {
      const res = await api.voteQuestion(question.id, value);
      setQuestion((prev) => ({
        ...prev,
        vote_score: res.vote_score,
        user_vote: res.user_vote,
      }));
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleAnswerVote = async (answerId, value) => {
    if (!user) {
      setActionError("Please log in to vote on answers.");
      return;
    }
    setActionError("");
    setBusyId(`a-vote-${answerId}`);
    try {
      const res = await api.voteAnswer(answerId, value);
      setAnswers((prev) =>
        prev.map((a) =>
          a.id === answerId ? { ...a, vote_score: res.vote_score, user_vote: res.user_vote } : a
        )
      );
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const startEditQuestion = () => {
    setEditTitle(question.title);
    setEditBody(question.body);
    setEditTags(question.tags.join(", "));
    setEditingQuestion(true);
    setActionError("");
  };

  const saveEditQuestion = async (e) => {
    e.preventDefault();
    setSavingQuestion(true);
    setActionError("");
    try {
      const parsedTags = editTags
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      const res = await api.updateQuestion(question.id, {
        title: editTitle,
        body: editBody,
        tags: parsedTags,
      });
      setQuestion(res.question);
      setEditingQuestion(false);
    } catch (err) {
      setActionError(err.message);
    } finally {
      setSavingQuestion(false);
    }
  };

  const handleDeleteQuestion = async () => {
    if (!window.confirm("Delete this question and all its answers?")) return;
    setActionError("");
    try {
      await api.deleteQuestion(question.id);
      navigate("/");
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleCreateAnswer = async (e) => {
    e.preventDefault();
    setSubmittingAnswer(true);
    setActionError("");
    try {
      const res = await api.createAnswer(question.id, answerBody);
      setAnswers((prev) => [...prev, res.answer]);
      setAnswerBody("");
    } catch (err) {
      setActionError(err.message);
    } finally {
      setSubmittingAnswer(false);
    }
  };

  const handleSaveAnswer = async (answerId) => {
    setActionError("");
    setBusyId(`a-save-${answerId}`);
    try {
      const res = await api.updateAnswer(answerId, editingAnswerBody);
      setAnswers((prev) => prev.map((a) => (a.id === answerId ? res.answer : a)));
      setEditingAnswerId(null);
      setEditingAnswerBody("");
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleDeleteAnswer = async (answerId) => {
    if (!window.confirm("Delete this answer?")) return;
    setActionError("");
    try {
      await api.deleteAnswer(answerId);
      setAnswers((prev) => prev.filter((a) => a.id !== answerId));
      if (question.accepted_answer_id === answerId) {
        setQuestion((prev) => ({ ...prev, accepted_answer_id: null }));
      }
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleAcceptAnswer = async (answerId) => {
    setActionError("");
    setBusyId(`a-acc-${answerId}`);
    try {
      const res = await api.acceptAnswer(answerId);
      const acceptedId = res.accepted_answer_id;
      setQuestion((prev) => ({ ...prev, accepted_answer_id: acceptedId }));
      setAnswers((prev) =>
        prev
          .map((a) => ({ ...a, is_accepted: a.id === acceptedId }))
          .sort((a, b) => Number(b.is_accepted) - Number(a.is_accepted) || b.vote_score - a.vote_score)
      );
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  if (loading) {
    return (
      <div className="detail-container">
        <div className="skeleton-card tall" />
        <div className="skeleton-card" />
      </div>
    );
  }

  if (error || !question) {
    return (
      <div className="detail-container">
        <div className="alert alert-error">{error || "Question not found."}</div>
        <Link to="/" className="btn btn-secondary">
          <ArrowLeft size={16} /> Back to questions
        </Link>
      </div>
    );
  }

  const isQuestionAuthor = user && question.author && user.id === question.author.id;

  return (
    <div className="detail-container">
      <Link to="/" className="back-link">
        <ArrowLeft size={16} />
        <span>All Questions</span>
      </Link>

      {actionError && (
        <div className="alert alert-error" role="alert">
          <span>{actionError}</span>
        </div>
      )}

      <article className="card detail-card">
        {editingQuestion ? (
          <form onSubmit={saveEditQuestion} className="stack-form">
            <h2>Edit Question</h2>
            <label className="field">
              <span>Title</span>
              <input
                type="text"
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                required
                minLength={8}
              />
            </label>
            <label className="field">
              <span>Details</span>
              <textarea
                rows={7}
                value={editBody}
                onChange={(e) => setEditBody(e.target.value)}
                required
                minLength={15}
              />
            </label>
            <label className="field">
              <span>Tags (comma separated)</span>
              <input
                type="text"
                value={editTags}
                onChange={(e) => setEditTags(e.target.value)}
                required
              />
            </label>
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={savingQuestion}>
                {savingQuestion ? "Saving..." : "Save Changes"}
              </button>
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => setEditingQuestion(false)}
              >
                Cancel
              </button>
            </div>
          </form>
        ) : (
          <div className="post-layout">
            <VoteControl
              score={question.vote_score}
              userVote={question.user_vote}
              onVote={handleQuestionVote}
              disabled={busyId === "q-vote"}
            />

            <div className="post-content">
              <h1 className="detail-title">{question.title}</h1>
              <div className="detail-meta">
                <span>
                  Asked by <strong>{question.author?.username}</strong>
                </span>
                <span className="dot">•</span>
                <span>{formatRelativeTime(question.created_at)}</span>
              </div>

              <RichText content={question.body} />

              <div className="post-footer">
                <div className="tag-list">
                  {question.tags.map((tag) => (
                    <Link key={tag} to={`/?tag=${encodeURIComponent(tag)}`} className="tag-pill">
                      {tag}
                    </Link>
                  ))}
                </div>

                {isQuestionAuthor && (
                  <div className="owner-actions">
                    <button type="button" className="btn btn-ghost btn-sm" onClick={startEditQuestion}>
                      <Edit3 size={14} /> Edit
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm danger-text"
                      onClick={handleDeleteQuestion}
                    >
                      <Trash2 size={14} /> Delete
                    </button>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </article>

      <section className="answers-section">
        <h2 className="section-heading">
          {answers.length} {answers.length === 1 ? "Answer" : "Answers"}
        </h2>

        {answers.length === 0 ? (
          <div className="card empty-answers">
            <p className="muted">No answers yet. Share what you know below!</p>
          </div>
        ) : (
          <div className="answers-list">
            {answers.map((answer) => {
              const isAnswerAuthor = user && answer.author && user.id === answer.author.id;
              const isEditingThis = editingAnswerId === answer.id;

              return (
                <article
                  key={answer.id}
                  className={`card answer-card ${answer.is_accepted ? "accepted-card" : ""}`}
                >
                  <div className="post-layout">
                    <div className="vote-col">
                      <VoteControl
                        score={answer.vote_score}
                        userVote={answer.user_vote}
                        onVote={(val) => handleAnswerVote(answer.id, val)}
                        disabled={busyId === `a-vote-${answer.id}`}
                      />
                      {answer.is_accepted && (
                        <div className="accepted-icon" title="Accepted answer">
                          <CheckCircle2 size={24} />
                        </div>
                      )}
                    </div>

                    <div className="post-content">
                      {answer.is_accepted && (
                        <div className="accepted-banner">
                          <CheckCircle2 size={15} />
                          <span>Accepted Answer</span>
                        </div>
                      )}

                      {isEditingThis ? (
                        <div className="stack-form">
                          <textarea
                            rows={5}
                            value={editingAnswerBody}
                            onChange={(e) => setEditingAnswerBody(e.target.value)}
                          />
                          <div className="form-actions">
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              disabled={busyId === `a-save-${answer.id}`}
                              onClick={() => handleSaveAnswer(answer.id)}
                            >
                              Save Answer
                            </button>
                            <button
                              type="button"
                              className="btn btn-ghost btn-sm"
                              onClick={() => setEditingAnswerId(null)}
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      ) : (
                        <RichText content={answer.body} />
                      )}

                      <div className="post-footer">
                        <div className="question-meta">
                          <span>
                            Answered by <strong>{answer.author?.username}</strong>
                          </span>
                          <span className="dot">•</span>
                          <span>{formatRelativeTime(answer.created_at)}</span>
                        </div>

                        <div className="owner-actions">
                          {isQuestionAuthor && (
                            <button
                              type="button"
                              className={`btn btn-sm ${
                                answer.is_accepted ? "btn-accepted" : "btn-secondary"
                              }`}
                              disabled={busyId === `a-acc-${answer.id}`}
                              onClick={() => handleAcceptAnswer(answer.id)}
                            >
                              <CheckCircle2 size={14} />
                              <span>{answer.is_accepted ? "Accepted" : "Accept Answer"}</span>
                            </button>
                          )}

                          {isAnswerAuthor && !isEditingThis && (
                            <>
                              <button
                                type="button"
                                className="btn btn-ghost btn-sm"
                                onClick={() => {
                                  setEditingAnswerId(answer.id);
                                  setEditingAnswerBody(answer.body);
                                }}
                              >
                                <Edit3 size={14} /> Edit
                              </button>
                              <button
                                type="button"
                                className="btn btn-ghost btn-sm danger-text"
                                onClick={() => handleDeleteAnswer(answer.id)}
                              >
                                <Trash2 size={14} /> Delete
                              </button>
                            </>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>

      <section className="card answer-composer">
        <h3>Your Answer</h3>
        {user ? (
          <form onSubmit={handleCreateAnswer} className="stack-form">
            <textarea
              rows={6}
              value={answerBody}
              onChange={(e) => setAnswerBody(e.target.value)}
              placeholder="Write a clear, detailed solution. You can wrap code in ```fences``` or `backticks`."
              required
              minLength={10}
            />
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={submittingAnswer}>
                {submittingAnswer ? "Posting Answer..." : "Post Your Answer"}
              </button>
            </div>
          </form>
        ) : (
          <div className="auth-prompt">
            <p className="muted">Log in or create an account to post an answer or vote.</p>
            <div className="form-actions">
              <Link to="/login" className="btn btn-primary btn-sm">
                Log in
              </Link>
              <Link to="/register" className="btn btn-secondary btn-sm">
                Sign up
              </Link>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
