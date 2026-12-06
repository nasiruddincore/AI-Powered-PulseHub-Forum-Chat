import re
from datetime import datetime, timedelta, timezone
from typing import List, Tuple
from sqlalchemy import or_
from sqlalchemy.orm import Session
from db import Comment, Flag, Message, Notification, Post, User

MENTION_PATTERN = re.compile(r"@([a-zA-Z0-9_.-]+)")
BLOCKED_WORDS = {"spam-link-xyz", "scam-token-drop"}


def extract_mentions(text: str) -> List[str]:
    return sorted(set(m.lower() for m in MENTION_PATTERN.findall(text or "")))


def create_mention_notifications(db: Session, actor: User, text: str, context_label: str) -> int:
    mentioned_names = extract_mentions(text)
    if not mentioned_names:
        return 0
    matched_users = db.query(User).filter(User.username.in_(mentioned_names)).all()
    count = 0
    for target in matched_users:
        if target.id != actor.id:
            db.add(
                Notification(
                    user_id=target.id,
                    kind="mention",
                    message=f"@{actor.username} mentioned you in {context_label}",
                )
            )
            count += 1
    return count


def search_posts(
    db: Session,
    query: str = "",
    category_id: int | None = None,
    tag: str = "",
    sort_by: str = "new",
) -> List[Post]:
    q = db.query(Post).filter(Post.is_hidden.is_(False))
    if category_id:
        q = q.filter(Post.category_id == category_id)
    if tag.strip():
        q = q.filter(Post.tags_csv.ilike(f"%{tag.strip()}%"))
    if query.strip():
        pattern = f"%{query.strip()}%"
        q = q.filter(
            or_(
                Post.title.ilike(pattern),
                Post.content_md.ilike(pattern),
                Post.tags_csv.ilike(pattern),
            )
        )
    if sort_by == "top":
        q = q.order_by(Post.score.desc(), Post.created_at.desc())
    else:
        q = q.order_by(Post.created_at.desc())
    return q.all()


def vote_post(db: Session, user_id: int, post_id: int, delta: int) -> Tuple[bool, str]:
    from db import Vote

    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        return False, "Post not found."

    existing = db.query(Vote).filter(Vote.user_id == user_id, Vote.post_id == post_id).first()
    if not existing:
        db.add(Vote(user_id=user_id, post_id=post_id, value=delta))
        post.score += delta
    elif existing.value == delta:
        # Toggle off if clicking same vote again
        post.score -= existing.value
        db.delete(existing)
    else:
        # Switch vote (-1 <-> +1)
        post.score += delta - existing.value
        existing.value = delta

    db.commit()
    return True, "Vote updated."


def submit_flag(
    db: Session,
    reporter_id: int,
    target_type: str,
    target_id: int,
    reason: str,
) -> Flag:
    flag = Flag(
        reporter_id=reporter_id,
        target_type=target_type,
        target_id=target_id,
        reason=reason.strip() or "Flagged for moderator review",
        status="PENDING",
    )
    db.add(flag)
    db.commit()
    db.refresh(flag)
    return flag


def auto_screen_text(text: str) -> str | None:
    lowered = (text or "").lower()
    for word in BLOCKED_WORDS:
        if word in lowered:
            return f"Auto-flagged keyword match: '{word}'"
    return None


def resolve_flag(db: Session, flag_id: int, decision: str) -> bool:
    flag = db.query(Flag).filter(Flag.id == flag_id).first()
    if not flag or decision not in {"APPROVED", "REJECTED"}:
        return False

    flag.status = decision
    if decision == "APPROVED":
        # APPROVED = content violation confirmed -> hide target content
        if flag.target_type == "POST":
            obj = db.query(Post).filter(Post.id == flag.target_id).first()
            if obj:
                obj.is_hidden = True
        elif flag.target_type == "COMMENT":
            obj = db.query(Comment).filter(Comment.id == flag.target_id).first()
            if obj:
                obj.is_hidden = True
        elif flag.target_type == "MESSAGE":
            obj = db.query(Message).filter(Message.id == flag.target_id).first()
            if obj:
                obj.text = "[Message removed by moderator]"

    db.commit()
    return True


def generate_daily_digest(db: Session, for_user_id: int) -> str:
    since = datetime.now(timezone.utc) - timedelta(days=1)
    top_posts = (
        db.query(Post)
        .filter(Post.is_hidden.is_(False), Post.created_at >= since)
        .order_by(Post.score.desc())
        .limit(5)
        .all()
    )
    if not top_posts:
        top_posts = db.query(Post).filter(Post.is_hidden.is_(False)).order_by(Post.score.desc()).limit(3).all()

    summary = ", ".join([f"{p.title} ({p.score} pts)" for p in top_posts]) or "No posts yet"
    notif = Notification(
        user_id=for_user_id,
        kind="digest",
        message=f"Daily Digest: {summary}",
    )
    db.add(notif)
    db.commit()
    return notif.message