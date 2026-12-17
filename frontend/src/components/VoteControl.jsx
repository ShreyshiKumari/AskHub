import { ChevronDown, ChevronUp } from "lucide-react";

export default function VoteControl({ score, userVote, onVote, disabled = false }) {
  return (
    <div className="vote-control" aria-label="Voting controls">
      <button
        type="button"
        className={`vote-btn ${userVote === 1 ? "active-up" : ""}`}
        onClick={() => onVote(1)}
        disabled={disabled}
        title="Upvote"
        aria-label="Upvote"
      >
        <ChevronUp size={20} />
      </button>
      <span className={`vote-score ${score > 0 ? "positive" : score < 0 ? "negative" : ""}`}>
        {score}
      </span>
      <button
        type="button"
        className={`vote-btn ${userVote === -1 ? "active-down" : ""}`}
        onClick={() => onVote(-1)}
        disabled={disabled}
        title="Downvote"
        aria-label="Downvote"
      >
        <ChevronDown size={20} />
      </button>
    </div>
  );
}
