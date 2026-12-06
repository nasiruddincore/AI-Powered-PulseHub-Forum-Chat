from datetime import datetime, timedelta, timezone
import time
import pandas as pd
import plotly.express as px
import streamlit as st
from db import (
    Category,
    Comment,
    Flag,
    Message,
    Notification,
    Post,
    Room,
    SessionLocal,
    User,
    create_password_hash,
    init_db_and_seed,
    utcnow,
    verify_password,
)
from services import (
    auto_screen_text,
    create_mention_notifications,
    generate_daily_digest,
    resolve_flag,
    search_posts,
    submit_flag,
    vote_post,
)
from theme_styles import apply_multi_color_theme

st.set_page_config(
    page_title="PulseHub — Forum & Real-Time Chat",
    page_icon="💬",
    layout="wide",
)

apply_multi_color_theme()
init_db_and_seed()


def get_session():
    return SessionLocal()


def touch_presence(user_id: int, typing_room: str | None = None) -> None:
    with get_session() as db:
        u = db.query(User).filter(User.id == user_id).first()
        if u and not u.is_banned:
            u.last_seen = utcnow()
            u.is_typing_room = typing_room
            db.commit()


def rate_limit_ok(action_key: str, max_calls: int = 12, window_sec: int = 60) -> bool:
    now = time.time()
    bucket = st.session_state.setdefault("rate_limits", {}).setdefault(action_key, [])
    bucket[:] = [t for t in bucket if now - t < window_sec]
    if len(bucket) >= max_calls:
        return False
    bucket.append(now)
    return True


def render_auth_sidebar() -> User | None:
    if "user_id" not in st.session_state:
        st.session_state.user_id = None

    with st.sidebar:
        st.title("💬 PulseHub")
        st.caption("Community Forum + Live Chat")

        with get_session() as db:
            user = (
                db.query(User).filter(User.id == st.session_state.user_id).first()
                if st.session_state.user_id
                else None
            )

            if user:
                if user.is_banned:
                    st.error("Your account has been suspended by a moderator.")
                    if st.button("Sign out", use_container_width=True):
                        st.session_state.user_id = None
                        st.rerun()
                    return None

                touch_presence(user.id)
                unread = (
                    db.query(Notification)
                    .filter(Notification.user_id == user.id, Notification.seen.is_(False))
                    .count()
                )
                st.success(f"**{user.username}** (`{user.role}`)")
                st.metric("Unread Notifications", unread)

                cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
                online_users = (
                    db.query(User)
                    .filter(User.last_seen >= cutoff, User.is_banned.is_(False))
                    .all()
                )
                st.markdown("**Online Now:** " + (", ".join(u.username for u in online_users) or "None"))

                if st.button("Log out", use_container_width=True):
                    st.session_state.user_id = None
                    st.rerun()
                return user

            auth_tab1, auth_tab2 = st.tabs(["Sign In", "Register"])
            with auth_tab1:
                email = st.text_input("Email", key="login_email")
                pw = st.text_input("Password", type="password", key="login_pw")
                if st.button("Sign In", type="primary", use_container_width=True):
                    found = db.query(User).filter(User.email == email.strip().lower()).first()
                    if found and verify_password(pw, found.password_hash):
                        st.session_state.user_id = found.id
                        st.rerun()
                    else:
                        st.error("Invalid credentials.")

                st.divider()
                st.caption("Quick Demo Logins:")
                c1, c2 = st.columns(2)
                if c1.button("Alice (Member)", use_container_width=True):
                    u = db.query(User).filter(User.username == "alice").first()
                    if u:
                        st.session_state.user_id = u.id
                        st.rerun()
                if c2.button("Mod", use_container_width=True):
                    u = db.query(User).filter(User.username == "moderator").first()
                    if u:
                        st.session_state.user_id = u.id
                        st.rerun()

            with auth_tab2:
                new_user = st.text_input("Username", key="reg_user")
                new_email = st.text_input("Email", key="reg_email")
                new_pw = st.text_input("Password (min 6 chars)", type="password", key="reg_pw")
                if st.button("Create Account", use_container_width=True):
                    clean_u = new_user.strip().lower()
                    clean_e = new_email.strip().lower()
                    if len(clean_u) < 3 or len(new_pw) < 6 or "@" not in clean_e:
                        st.warning("Enter a valid username (3+ chars), email, and password (6+ chars).")
                    elif db.query(User).filter((User.username == clean_u) | (User.email == clean_e)).first():
                        st.error("Username or email already exists.")
                    else:
                        created = User(
                            username=clean_u,
                            email=clean_e,
                            password_hash=create_password_hash(new_pw),
                            role="MEMBER",
                        )
                        db.add(created)
                        db.commit()
                        db.refresh(created)
                        st.session_state.user_id = created.id
                        st.rerun()

    return None


def render_forum_tab(current_user: User | None) -> None:
    st.markdown(
        '<div class="page-banner-forum"><h3 style="margin:0;color:white;">🧵 Discussion Forum</h3>'
        '<span style="opacity:0.92;">Explore threads, tags, votes, and nested replies</span></div>',
        unsafe_allow_html=True,
    )

    with get_session() as db:
        categories = db.query(Category).order_by(Category.name).all()
        cat_map = {c.name: c.id for c in categories}
        users_by_id = {u.id: u.username for u in db.query(User).all()}

        f1, f2, f3, f4 = st.columns([3, 2, 2, 1.5])
        query_str = f1.text_input("Search posts", placeholder="Keywords, topics, @mentions...")
        selected_cat = f2.selectbox("Category", ["All"] + list(cat_map.keys()))
        tag_filter = f3.text_input("Tag filter", placeholder="e.g. python")
        sort_choice = f4.selectbox("Sort", ["new", "top"])

        with st.expander("✍️ Create a New Thread", expanded=False):
            if not current_user:
                st.info("Sign in from the sidebar to publish a new post.")
            else:
                with st.form("new_post_form", clear_on_submit=True):
                    p_title = st.text_input("Thread Title")
                    p_cat = st.selectbox("Category", list(cat_map.keys()))
                    p_tags = st.text_input("Tags (comma-separated)", placeholder="python, fastapi, release")
                    p_body = st.text_area("Body (Markdown supported — use @username to notify)", height=130)
                    submitted = st.form_submit_button("Publish Thread", type="primary")
                    if submitted:
                        if not rate_limit_ok(f"post_{current_user.id}", max_calls=8, window_sec=60):
                            st.error("Rate limit exceeded. Wait a minute before posting again.")
                        elif not p_title.strip() or not p_body.strip():
                            st.warning("Title and body are required.")
                        else:
                            new_post = Post(
                                author_id=current_user.id,
                                category_id=cat_map[p_cat],
                                title=p_title.strip(),
                                content_md=p_body.strip(),
                                tags_csv=",".join([t.strip().lower() for t in p_tags.split(",") if t.strip()]),
                                score=1,
                            )
                            db.add(new_post)
                            db.flush()

                            created_mentions = create_mention_notifications(
                                db, current_user, p_body, f"post '{p_title.strip()}'"
                            )
                            auto_reason = auto_screen_text(f"{p_title} {p_body}")
                            if auto_reason:
                                submit_flag(db, current_user.id, "POST", new_post.id, auto_reason)

                            db.commit()
                            st.success(f"Thread published! ({created_mentions} mention notification(s) sent)")
                            st.rerun()

        posts = search_posts(
            db,
            query=query_str,
            category_id=cat_map.get(selected_cat) if selected_cat != "All" else None,
            tag=tag_filter,
            sort_by=sort_choice,
        )

        if not posts:
            st.info("No matching forum threads found.")
            return

        for p in posts:
            author_name = users_by_id.get(p.author_id, "member")
            cat_name = p.category.name if p.category else "General"
            comment_count = (
                db.query(Comment)
                .filter(Comment.post_id == p.id, Comment.is_hidden.is_(False))
                .count()
            )

            with st.container(border=True):
                left, main_col = st.columns([1.2, 8.8])

                with left:
                    st.markdown(
                        f'<div class="score-badge">★ {p.score}<br><span style="font-size:0.75rem;">pts</span></div>',
                        unsafe_allow_html=True,
                    )
                    if current_user:
                        if st.button("▲", key=f"up_{p.id}", use_container_width=True):
                            vote_post(db, current_user.id, p.id, 1)
                            st.rerun()
                        if st.button("▼", key=f"dn_{p.id}", use_container_width=True):
                            vote_post(db, current_user.id, p.id, -1)
                            st.rerun()

                with main_col:
                    st.markdown(f"### {p.title}")
                    st.caption(f"By **@{author_name}** in **{cat_name}** • {comment_count} replies")
                    if p.tags_csv:
                        pills = "".join([f'<span class="tag-pill">#{t}</span>' for t in p.tags_csv.split(",") if t])
                        st.markdown(pills, unsafe_allow_html=True)
                    st.markdown(p.content_md)

                    c_reply, c_flag = st.columns([6, 2])
                    with c_reply:
                        with st.expander(f"💬 Replies ({comment_count})"):
                            comments = (
                                db.query(Comment)
                                .filter(Comment.post_id == p.id, Comment.is_hidden.is_(False))
                                .order_by(Comment.created_at.asc())
                                .all()
                            )
                            for c in comments:
                                c_author = users_by_id.get(c.author_id, "member")
                                prefix = "↳ " if c.parent_id else "• "
                                st.markdown(f"{prefix}**@{c_author}**: {c.content_md}")

                            if current_user:
                                with st.form(f"comment_form_{p.id}", clear_on_submit=True):
                                    c_text = st.text_input("Add a reply (@username supported)")
                                    parent_options = {0: "Top-level comment"} | {
                                        c.id: f"Reply to @{users_by_id.get(c.author_id, 'user')}: {c.content_md[:30]}"
                                        for c in comments
                                    }
                                    parent_choice = st.selectbox(
                                        "Reply target",
                                        options=list(parent_options.keys()),
                                        format_func=lambda k: parent_options[k],
                                    )
                                    if st.form_submit_button("Post Reply"):
                                        if c_text.strip():
                                            new_c = Comment(
                                                post_id=p.id,
                                                author_id=current_user.id,
                                                parent_id=parent_choice or None,
                                                content_md=c_text.strip(),
                                            )
                                            db.add(new_c)
                                            db.flush()
                                            create_mention_notifications(db, current_user, c_text, f"reply on '{p.title}'")
                                            auto_r = auto_screen_text(c_text)
                                            if auto_r:
                                                submit_flag(db, current_user.id, "COMMENT", new_c.id, auto_r)
                                            db.commit()
                                            st.rerun()

                    with c_flag:
                        if current_user and st.button("🚩 Flag", key=f"flag_post_{p.id}", use_container_width=True):
                            submit_flag(db, current_user.id, "POST", p.id, "Reported by community member")
                            st.toast("Flag submitted to moderation queue.")


@st.fragment(run_every=4)
def live_messages_feed(room_id: int, room_name: str, users_by_id: dict[int, str]) -> None:
    with get_session() as db:
        msgs = (
            db.query(Message)
            .filter(Message.room_id == room_id)
            .order_by(Message.created_at.asc())
            .limit(100)
            .all()
        )
        typing_users = (
            db.query(User)
            .filter(
                User.is_typing_room == room_name,
                User.last_seen >= datetime.now(timezone.utc) - timedelta(seconds=10),
            )
            .all()
        )

    box = st.container(height=360, border=True)
    with box:
        if not msgs:
            st.caption("No messages yet. Start the conversation!")
        for m in msgs:
            who = users_by_id.get(m.author_id, "member")
            st.markdown(
                f'<div class="chat-bubble"><b>@{who}</b> '
                f'<span style="opacity:0.65;font-size:0.8em;">{m.created_at.strftime("%H:%M")}</span>: {m.text}</div>',
                unsafe_allow_html=True,
            )

    if typing_users:
        st.caption("✍️ " + ", ".join(f"@{u.username}" for u in typing_users) + " typing...")


def render_chat_tab(current_user: User | None) -> None:
    st.markdown(
        '<div class="page-banner-chat"><h3 style="margin:0;color:white;">💬 Real-Time Channels & DMs</h3>'
        '<span style="opacity:0.92;">Live rooms, direct messages, and active presence</span></div>',
        unsafe_allow_html=True,
    )

    with get_session() as db:
        rooms = db.query(Room).order_by(Room.kind, Room.name).all()
        users = db.query(User).filter(User.is_banned.is_(False)).order_by(User.username).all()
        users_by_id = {u.id: u.username for u in users}

        col_rooms, col_chat = st.columns([1.2, 3])
        with col_rooms:
            st.markdown("**Channels & DMs**")
            room_names = [r.name for r in rooms]
            selected_room_name = st.radio("Active Room", room_names, label_visibility="collapsed")

            if current_user:
                st.divider()
                st.caption("Start a Direct Message")
                other_users = [u for u in users if u.id != current_user.id]
                if other_users:
                    target_u = st.selectbox("Message user", other_users, format_func=lambda u: f"@{u.username}")
                    if st.button("Open DM", use_container_width=True):
                        pair = sorted([current_user.username, target_u.username])
                        dm_name = f"dm:{pair[0]}-{pair[1]}"
                        existing_dm = db.query(Room).filter(Room.name == dm_name).first()
                        if not existing_dm:
                            db.add(Room(name=dm_name, kind="DM", description=f"DM between {pair[0]} and {pair[1]}"))
                            db.commit()
                        st.session_state["active_dm_override"] = dm_name
                        st.rerun()

        active_name = st.session_state.pop("active_dm_override", None) or selected_room_name
        active_room = db.query(Room).filter(Room.name == active_name).first() or rooms[0]

        with col_chat:
            st.markdown(f"### #{active_room.name}")
            st.caption(active_room.description or "Live room")
            live_messages_feed(active_room.id, active_room.name, users_by_id)

            if not current_user:
                st.info("Sign in from the sidebar to send messages.")
                return

            with st.form("chat_send_form", clear_on_submit=True):
                msg_text = st.text_input("Type a message (@username to mention)")
                send_btn = st.form_submit_button("Send", type="primary")
                if send_btn and msg_text.strip():
                    if not rate_limit_ok(f"msg_{current_user.id}", max_calls=30, window_sec=60):
                        st.error("Slow down — rate limit reached.")
                    else:
                        new_msg = Message(
                            room_id=active_room.id,
                            author_id=current_user.id,
                            text=msg_text.strip(),
                        )
                        db.add(new_msg)
                        db.flush()
                        create_mention_notifications(db, current_user, msg_text, f"#{active_room.name}")

                        if active_room.kind == "DM":
                            for u in users:
                                if u.id != current_user.id and u.username in active_room.name:
                                    db.add(
                                        Notification(
                                            user_id=u.id,
                                            kind="dm",
                                            message=f"New DM from @{current_user.username}: {msg_text.strip()[:80]}",
                                        )
                                    )

                        auto_r = auto_screen_text(msg_text)
                        if auto_r:
                            submit_flag(db, current_user.id, "MESSAGE", new_msg.id, auto_r)

                        db.commit()
                        touch_presence(current_user.id, typing_room=None)
                        st.rerun()


def render_notifications_and_mod_tab(current_user: User | None) -> None:
    st.markdown(
        '<div class="page-banner-mod"><h3 style="margin:0;color:white;">🔔 Notifications & Moderation</h3>'
        '<span style="opacity:0.92;">Mentions, daily digests, and moderator flag review</span></div>',
        unsafe_allow_html=True,
    )

    if not current_user:
        st.info("Sign in from the sidebar to view notifications and community tools.")
        return

    col_n, col_m = st.columns(2)

    with col_n:
        st.subheader("🔔 Notifications & Digests")
        if st.button("Generate Daily Digest Now"):
            with get_session() as db:
                digest_msg = generate_daily_digest(db, current_user.id)
            st.success(digest_msg)
            st.rerun()

        with get_session() as db:
            notifs = (
                db.query(Notification)
                .filter(Notification.user_id == current_user.id)
                .order_by(Notification.created_at.desc())
                .limit(25)
                .all()
            )
            if not notifs:
                st.caption("No notifications yet.")
            for n in notifs:
                card_cls = "alert-card-unread" if not n.seen else "alert-card-read"
                badge = "🆕" if not n.seen else "✅"
                st.markdown(
                    f'<div class="{card_cls}">{badge} <b>[{n.kind.upper()}]</b> {n.message}</div>',
                    unsafe_allow_html=True,
                )

            if any(not n.seen for n in notifs) and st.button("Mark All Read"):
                for n in notifs:
                    n.seen = True
                db.commit()
                st.rerun()

    with col_m:
        st.subheader("🛡️ Moderation Queue")
        if current_user.role not in {"ADMIN", "MOD"}:
            st.warning("Moderator or Admin role required to resolve flags.")
            return

        with get_session() as db:
            pending_flags = (
                db.query(Flag)
                .filter(Flag.status == "PENDING")
                .order_by(Flag.created_at.asc())
                .all()
            )
            if not pending_flags:
                st.success("Moderation queue is clear!")
            for fl in pending_flags:
                with st.container(border=True):
                    st.markdown(f"**Flag #{fl.id}** • `{fl.target_type} #{fl.target_id}`")
                    st.caption(f"Reason: {fl.reason}")
                    b1, b2 = st.columns(2)
                    if b1.button("Remove Content (Approve Flag)", key=f"app_{fl.id}", use_container_width=True):
                        resolve_flag(db, fl.id, "APPROVED")
                        st.rerun()
                    if b2.button("Dismiss Flag (Reject)", key=f"rej_{fl.id}", use_container_width=True):
                        resolve_flag(db, fl.id, "REJECTED")
                        st.rerun()


def render_analytics_tab() -> None:
    st.markdown(
        '<div class="page-banner-analytics"><h3 style="margin:0;color:white;">📊 Community Activity Snapshot</h3>'
        '<span style="opacity:0.92;">Live engagement metrics and thread score charts</span></div>',
        unsafe_allow_html=True,
    )

    with get_session() as db:
        posts = db.query(Post).filter(Post.is_hidden.is_(False)).all()
        msgs = db.query(Message).all()
        comments = db.query(Comment).filter(Comment.is_hidden.is_(False)).all()

    m1, m2, m3 = st.columns(3)
    m1.metric("Active Threads", len(posts))
    m2.metric("Threaded Replies", len(comments))
    m3.metric("Live Chat Messages", len(msgs))

    if posts:
        df = pd.DataFrame(
            [
                {"Title": p.title[:35], "Score": p.score, "Category": p.category.name if p.category else "General"}
                for p in posts
            ]
        )
        fig = px.bar(
            df,
            x="Title",
            y="Score",
            color="Category",
            title="Post Scores by Thread",
            color_discrete_sequence=["#2563eb", "#ec4899", "#10b981", "#f59e0b", "#8b5cf6"],
        )
        st.plotly_chart(fig, use_container_width=True)


def main() -> None:
    user = render_auth_sidebar()
    tab1, tab2, tab3, tab4 = st.tabs(["🧵 Forum", "💬 Live Chat", "🔔 Alerts & Mod", "📊 Analytics"])
    with tab1:
        render_forum_tab(user)
    with tab2:
        render_chat_tab(user)
    with tab3:
        render_notifications_and_mod_tab(user)
    with tab4:
        render_analytics_tab()


if __name__ == "__main__":
    main()
