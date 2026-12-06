import os
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./community.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(20), default="MEMBER", nullable=False)  # ADMIN | MOD | MEMBER
    is_banned = Column(Boolean, default=False, nullable=False)
    last_seen = Column(DateTime, default=utcnow, nullable=False)
    is_typing_room = Column(String(80), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    posts = relationship("Post", back_populates="author", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="author", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="author", cascade="all, delete-orphan")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(60), unique=True, nullable=False)
    slug = Column(String(60), unique=True, nullable=False)
    description = Column(String(255), default="")

    posts = relationship("Post", back_populates="category")


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    title = Column(String(200), nullable=False)
    content_md = Column(Text, nullable=False)
    tags_csv = Column(String(255), default="")
    score = Column(Integer, default=0, nullable=False)
    is_hidden = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    author = relationship("User", back_populates="posts")
    category = relationship("Category", back_populates="posts")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")
    votes = relationship("Vote", back_populates="post", cascade="all, delete-orphan")


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    parent_id = Column(Integer, ForeignKey("comments.id"), nullable=True)
    content_md = Column(Text, nullable=False)
    is_hidden = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    post = relationship("Post", back_populates="comments")
    author = relationship("User", back_populates="comments")


class Vote(Base):
    __tablename__ = "votes"
    __table_args__ = (UniqueConstraint("user_id", "post_id", name="uq_user_post_vote"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    value = Column(Integer, nullable=False)  # +1 or -1

    post = relationship("Post", back_populates="votes")


class Room(Base):
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False)
    kind = Column(String(20), default="CHANNEL", nullable=False)  # CHANNEL | DM
    description = Column(String(200), default="")

    messages = relationship("Message", back_populates="room", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    room = relationship("Room", back_populates="messages")
    author = relationship("User", back_populates="messages")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    kind = Column(String(30), nullable=False)  # mention | reply | dm | digest
    message = Column(String(400), nullable=False)
    seen = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Flag(Base):
    __tablename__ = "flags"

    id = Column(Integer, primary_key=True, index=True)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_type = Column(String(20), nullable=False)  # POST | COMMENT | MESSAGE
    target_id = Column(Integer, nullable=False)
    reason = Column(String(300), nullable=False)
    status = Column(String(20), default="PENDING", nullable=False)  # PENDING | APPROVED | REJECTED
    created_at = Column(DateTime, default=utcnow, nullable=False)


def init_db_and_seed() -> None:
    import hashlib
    import secrets

    Base.metadata.create_all(bind=engine)

    def hash_pw(raw: str) -> str:
        salt = secrets.token_hex(8)
        digest = hashlib.pbkdf2_hmac("sha256", raw.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
        return f"{salt}${digest}"

    with SessionLocal() as db:
        if db.query(User).count() == 0:
            admin = User(username="admin", email="admin@forum.local", password_hash=hash_pw("admin123"), role="ADMIN")
            mod = User(username="moderator", email="mod@forum.local", password_hash=hash_pw("mod123"), role="MOD")
            alice = User(username="alice", email="alice@forum.local", password_hash=hash_pw("alice123"), role="MEMBER")
            bob = User(username="bob", email="bob@forum.local", password_hash=hash_pw("bob123"), role="MEMBER")
            db.add_all([admin, mod, alice, bob])
            db.flush()

            cat_general = Category(name="General", slug="general", description="Community announcements and open threads")
            cat_tech = Category(name="Engineering", slug="engineering", description="Architecture, Python, APIs, and systems")
            cat_help = Category(name="Help & Q&A", slug="help", description="Troubleshooting and peer assistance")
            db.add_all([cat_general, cat_tech, cat_help])
            db.flush()

            p1 = Post(
                author_id=alice.id,
                category_id=cat_tech.id,
                title="Designing Hybrid Forum + Live Chat Systems",
                content_md="Persistent threads keep **long-form context** searchable, while chat channels handle *fast coordination*. Ping @bob for thoughts!",
                tags_csv="architecture,realtime,python",
                score=5,
            )
            p2 = Post(
                author_id=bob.id,
                category_id=cat_help.id,
                title="Best practices for moderation queues in growing communities",
                content_md="Combining lightweight keyword screening with human review keeps noise low without over-blocking legitimate posts.",
                tags_csv="moderation,safety,community",
                score=3,
            )
            db.add_all([p1, p2])
            db.flush()

            c1 = Comment(post_id=p1.id, author_id=bob.id, content_md="Great breakdown. Linking live room threads back to a summary post works really well.")
            c2 = Comment(post_id=p1.id, author_id=alice.id, parent_id=c1.id, content_md="Agreed—especially for cohorts and hackathons.")
            db.add_all([c1, c2])

            r_gen = Room(name="general", kind="CHANNEL", description="Main community lounge")
            r_dev = Room(name="dev-chat", kind="CHANNEL", description="Code, bugs, and architecture")
            r_dm = Room(name="dm:alice-bob", kind="DM", description="Direct message between alice and bob")
            db.add_all([r_gen, r_dev, r_dm])
            db.flush()

            db.add_all([
                Message(room_id=r_gen.id, author_id=alice.id, text="Welcome to #general! Anyone testing the new forum + chat app?"),
                Message(room_id=r_gen.id, author_id=bob.id, text="Here! Presence, mentions, and moderation are all wired up."),
            ])

            db.add(
                Notification(
                    user_id=bob.id,
                    kind="mention",
                    message="@alice mentioned you in 'Designing Hybrid Forum + Live Chat Systems'",
                )
            )
            db.commit()


def verify_password(raw: str, stored_hash: str) -> bool:
    import hashlib
    import hmac

    try:
        salt, digest = stored_hash.split("$", 1)
        computed = hashlib.pbkdf2_hmac("sha256", raw.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
        return hmac.compare_digest(computed, digest)
    except ValueError:
        return False


def create_password_hash(raw: str) -> str:
    import hashlib
    import secrets

    salt = secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", raw.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return f"{salt}${digest}"


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def optional_user_label(u: Optional[User]) -> str:
    return u.username if u else "unknown"