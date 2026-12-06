# PulseHub — Community Discussion Forum with Real-Time Chat

A community discussion platform built with **Python**, **Streamlit**, and **SQLAlchemy** combining long-form forum threads with live chat channels and direct messages.

## Features

- **Authentication & Roles**: Sign up, log in, or use quick demo accounts (`alice` as `MEMBER`, `moderator` as `MOD`, `admin` as `ADMIN`), with PBKDF2-HMAC-SHA256 password hashing.
- **Forum Threads**: Categorized posts, tags, keyword/tag search, sorting by newest or top score, upvote/downvote toggles, and nested/threaded replies.
- **Real-Time Channels & DMs**: Public chat rooms (`#general`, `#dev-chat`), one-on-one direct messages, presence indicators, typing state, and auto-refreshing message fragments.
- **Mentions, Notifications & Daily Digest**: `@username` mentions in posts, comments, and chat generate notifications; includes a one-click daily digest generator.
- **Moderation & Rate Limiting**: Manual flagging plus keyword screening routes items into a moderator queue (`APPROVED` hides content; `REJECTED` dismisses flags), backed by per-user rate limits.
- **Activity Snapshot**: Metrics and Plotly charts tracking threads, replies, chat messages, and post scores.

## Project Structure

```text
community_forum_streamlit/
├── app.py              # Streamlit UI, auth, forum, live chat, moderation, analytics
├── db.py               # SQLAlchemy models, password helpers, seed data
├── services.py         # Search, voting, @mentions, flags, digest logic
├── requirements.txt    # Core Python dependencies
├── .gitignore          # Git exclusions
└── README.md           # Project documentation