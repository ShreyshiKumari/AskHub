from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


question_tags = db.Table(
    "question_tags",
    db.Column("question_id", db.Integer, db.ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    questions = db.relationship("Question", back_populates="author", lazy="dynamic")
    answers = db.relationship("Answer", back_populates="author", lazy="dynamic")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def to_public_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
        }


class RevokedToken(db.Model):
    __tablename__ = "revoked_tokens"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    revoked_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class Tag(db.Model):
    __tablename__ = "tags"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(32), unique=True, nullable=False, index=True)

    questions = db.relationship("Question", secondary=question_tags, back_populates="tags")


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    body = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    accepted_answer_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    author = db.relationship("User", back_populates="questions")
    tags = db.relationship("Tag", secondary=question_tags, back_populates="questions")
    answers = db.relationship(
        "Answer",
        back_populates="question",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    votes = db.relationship(
        "QuestionVote",
        back_populates="question",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def vote_score(self) -> int:
        return sum(v.value for v in self.votes)

    def user_vote_value(self, user_id: int | None) -> int:
        if not user_id:
            return 0
        for v in self.votes:
            if v.user_id == user_id:
                return v.value
        return 0

    def to_dict(self, current_user_id: int | None = None) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "body": self.body,
            "tags": sorted(tag.name for tag in self.tags),
            "author": self.author.to_public_dict() if self.author else None,
            "accepted_answer_id": self.accepted_answer_id,
            "vote_score": self.vote_score,
            "user_vote": self.user_vote_value(current_user_id),
            "answer_count": len(self.answers),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Answer(db.Model):
    __tablename__ = "answers"

    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    question = db.relationship("Question", back_populates="answers")
    author = db.relationship("User", back_populates="answers")
    votes = db.relationship(
        "AnswerVote",
        back_populates="answer",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def vote_score(self) -> int:
        return sum(v.value for v in self.votes)

    def user_vote_value(self, user_id: int | None) -> int:
        if not user_id:
            return 0
        for v in self.votes:
            if v.user_id == user_id:
                return v.value
        return 0

    def to_dict(self, current_user_id: int | None = None) -> dict:
        is_accepted = bool(self.question and self.question.accepted_answer_id == self.id)
        return {
            "id": self.id,
            "body": self.body,
            "question_id": self.question_id,
            "author": self.author.to_public_dict() if self.author else None,
            "is_accepted": is_accepted,
            "vote_score": self.vote_score,
            "user_vote": self.user_vote_value(current_user_id),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class QuestionVote(db.Model):
    __tablename__ = "question_votes"
    __table_args__ = (db.UniqueConstraint("user_id", "question_id", name="uq_user_question_vote"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    value = db.Column(db.Integer, nullable=False)

    question = db.relationship("Question", back_populates="votes")


class AnswerVote(db.Model):
    __tablename__ = "answer_votes"
    __table_args__ = (db.UniqueConstraint("user_id", "answer_id", name="uq_user_answer_vote"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    answer_id = db.Column(db.Integer, db.ForeignKey("answers.id", ondelete="CASCADE"), nullable=False, index=True)
    value = db.Column(db.Integer, nullable=False)

    answer = db.relationship("Answer", back_populates="votes")
