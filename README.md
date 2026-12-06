# 💬 PulseHub — Community Forum & Real-Time Chat (`AI-Powered-PulseHub-Forum-Chat`)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.39%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?logo=sqlite&logoColor=white)](https://www.sqlalchemy.org/)
[![Plotly](https://img.shields.io/badge/Plotly-Charts-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/)
[![Shell](https://img.shields.io/badge/PowerShell-Windows%20Ready-5391FE?logo=powershell&logoColor=white)](https://learn.microsoft.com/powershell/)
[![Status](https://img.shields.io/badge/Status-Active%20Build-10B981)](.)

> **Repository:** `AI-Powered-PulseHub-Forum-Chat`  
> **Short Summary:** A Python & Streamlit community hub blending forum threads, tags, voting, and threaded replies with real-time chat channels, DMs, presence indicators, `@mentions`, notifications, moderation queues, and analytics.

---

## ✨ Key Features

- **🔐 Authentication & Roles:** Account registration, sign-in, and quick demo logins (`alice` as `MEMBER`, `moderator` as `MOD`, `admin` as `ADMIN`) secured with salted `PBKDF2-HMAC-SHA256` password hashing.
- **🧵 Discussion Forum:** Categorized posts, comma-separated tags, keyword/tag search, `new` vs. `top` sorting, upvote/downvote toggles, and parent-linked nested replies.
- **💬 Real-Time Channels & DMs:** Public channels (`#general`, `#dev-chat`), one-on-one direct messages (`dm:<user1>-<user2>`), active presence tracking, typing indicators, and auto-refreshing message fragments.
- **🔔 Mentions, Alerts & Daily Digest:** `@username` mentions across posts, comments, and chat trigger notifications; includes a **Mark All Read** action and **Generate Daily Digest Now** button.
- **🛡️ Safety & Moderation Queue:** Manual post flagging plus automated keyword screening routes suspicious items into a moderator queue (`APPROVED` hides/removes content; `REJECTED` dismisses flags), protected by sliding-window rate limits.
- **📊 Multi-Color UI & Analytics:** Custom multi-color banners, tag pills, score badges, chat bubbles, alert cards, and interactive Plotly thread score visualizations.

---

## 📁 Project Structure

```text
AI-Powered-PulseHub-Forum-Chat/
├── app.py              # Streamlit UI, sidebar auth, forum, live chat, moderation & analytics
├── db.py               # SQLAlchemy models, password hashing, DB engine & initial seed data
├── services.py         # Search, voting, @mentions, notifications, flags & digest logic
├── theme_styles.py     # Multi-color CSS theme & page styling helpers
├── requirements.txt    # Python dependencies
├── .gitignore          # Git ignore rules for local DB, virtualenvs & cache
└── README.md           # Project documentation

⚡ PowerShell Setup & Run Guide

Run these commands in PowerShell inside your project directory:
1. Navigate to the Project & Create Virtual Environment
PowerShell

cd "F:\IIT DELHI-1\community_forum_streamlit"
python -m venv .venv
.\.venv\Scripts\Activate.ps1

2. Upgrade pip & Install Libraries
PowerShell

python -m pip install --upgrade pip
pip install -r requirements.txt

3. Compile-Check All Python Modules
PowerShell

python -m py_compile app.py db.py services.py theme_styles.py

4. Launch the Streamlit App
PowerShell

streamlit run app.py

5. Optional PowerShell Utilities
PowerShell

# Run on a custom port
streamlit run app.py --server.port 8502

# Reset SQLite database cleanly and re-seed sample data
if (Test-Path ".\community.db") { Remove-Item ".\community.db" -Force }
streamlit run app.py

# Optional: switch to PostgreSQL via environment variable
$env:DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/community"
pip install psycopg2-binary
streamlit run app.py

🧪 Quick Demo Accounts
Username	Email	Password	Role
alice	alice@forum.local	alice123	MEMBER
moderator	mod@forum.local	mod123	MOD
admin	admin@forum.local	admin123	ADMIN


<ElicitationsGroup message="Would you like to add anything else to your repo or project?">
  <Elicitation label="Add a .env.example file" query="Create a .env.example file for AI-Powered-PulseHub-Forum-Chat with DATABASE_URL and environment notes."/>
  <Elicitation label="Add pytest tests for core services" query="Write pytest unit tests for voting, @mentions, search, and moderation in services.py."/>
  <Elicitation label="Add file and image uploads" query="Add file upload and image attachment support for forum posts and chat messages in the Streamlit app."/>
</ElicitationsGroup>
