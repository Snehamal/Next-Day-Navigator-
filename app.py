"""
Next-Day Navigator — Streamlit edition
A nightly-planning / morning-focus ritual app.
"""

import streamlit as st
import sqlite3
import pandas as pd
import requests
import random
from datetime import date, timedelta, datetime
from pathlib import Path

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "data" / "navigator.db"
DB_PATH.parent.mkdir(exist_ok=True)

STREAK_THRESHOLD = 70  # % completion needed to count a day toward the streak

FALLBACK_QUOTES = [
    ("The secret of getting ahead is getting started.", "Mark Twain"),
    ("Discipline is choosing between what you want now and what you want most.", "Abraham Lincoln"),
    ("Small daily improvements lead to staggering long-term results.", "Robin Sharma"),
    ("You do not need motivation to start a habit you've already decided on.", "James Clear"),
    ("Plans are nothing; planning is everything.", "Dwight D. Eisenhower"),
    ("What you do today can improve all your tomorrows.", "Ralph Marston"),
    ("Focus on being productive instead of busy.", "Tim Ferriss"),
    ("Action is the foundational key to all success.", "Pablo Picasso"),
    ("Well begun is half done.", "Aristotle"),
    ("Until we can manage time, we can manage nothing else.", "Peter Drucker"),
]

st.set_page_config(
    page_title="Next-Day Navigator",
    page_icon="🌙",
    layout="centered",
)

# ----------------------------------------------------------------------
# DATABASE HELPERS
# ----------------------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS days (
            day TEXT PRIMARY KEY,
            intention TEXT DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT,
            text TEXT,
            done INTEGER DEFAULT 0,
            position INTEGER
        )
    """)
    return conn


def ensure_day(conn, day_str):
    conn.execute("INSERT OR IGNORE INTO days (day, intention) VALUES (?, '')", (day_str,))
    conn.commit()


def get_intention(conn, day_str):
    row = conn.execute("SELECT intention FROM days WHERE day=?", (day_str,)).fetchone()
    return row[0] if row else ""


def set_intention(conn, day_str, text):
    ensure_day(conn, day_str)
    conn.execute("UPDATE days SET intention=? WHERE day=?", (text, day_str))
    conn.commit()


def get_tasks(conn, day_str):
    rows = conn.execute(
        "SELECT id, text, done FROM tasks WHERE day=? ORDER BY position", (day_str,)
    ).fetchall()
    return [{"id": r[0], "text": r[1], "done": bool(r[2])} for r in rows]


def add_task(conn, day_str, text):
    ensure_day(conn, day_str)
    count = conn.execute("SELECT COUNT(*) FROM tasks WHERE day=?", (day_str,)).fetchone()[0]
    conn.execute(
        "INSERT INTO tasks (day, text, done, position) VALUES (?, ?, 0, ?)",
        (day_str, text, count),
    )
    conn.commit()


def remove_task(conn, task_id):
    conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    conn.commit()


def set_task_done(conn, task_id, done):
    conn.execute("UPDATE tasks SET done=? WHERE id=?", (1 if done else 0, task_id))
    conn.commit()


def day_completion_pct(conn, day_str):
    rows = conn.execute("SELECT done FROM tasks WHERE day=?", (day_str,)).fetchall()
    if not rows:
        return None
    done = sum(r[0] for r in rows)
    return round(100 * done / len(rows))


def all_days_dataframe(conn):
    """Full export for Power BI: one row per task with date, completion, etc."""
    query = """
        SELECT t.day, d.intention, t.text AS task, t.done, t.position
        FROM tasks t
        LEFT JOIN days d ON d.day = t.day
        ORDER BY t.day, t.position
    """
    df = pd.read_sql_query(query, conn)
    if not df.empty:
        df["done"] = df["done"].astype(bool)
        df["day"] = pd.to_datetime(df["day"])
        # daily rollup columns, useful for Power BI date-axis charts
        daily = df.groupby("day")["done"].mean().rename("day_completion_pct") * 100
        df = df.merge(daily.round(1), on="day", how="left")
    return df


# ----------------------------------------------------------------------
# QUOTE FETCH
# ----------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_quote(seed):
    try:
        resp = requests.get("https://zenquotes.io/api/random", timeout=4)
        resp.raise_for_status()
        data = resp.json()[0]
        return data["q"], data["a"]
    except Exception:
        return random.choice(FALLBACK_QUOTES)


# ----------------------------------------------------------------------
# STYLE
# ----------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400..600;1,9..144,400..500&family=Outfit:wght@400;500;600;700&display=swap');

html, body, [class*="css"]  { font-family: 'Outfit', sans-serif; }
h1, h2, h3 { font-family: 'Fraunces', serif !important; }

.stApp {
    background: linear-gradient(180deg, #1B1B3A 0%, #2D1B4E 55%, #150f2c 100%);
    color: #FAF6F0;
}
[data-testid="stSidebar"] {
    background: #150f2c;
}
.ndn-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(250,246,240,0.12);
    border-radius: 16px;
    padding: 22px 24px;
    margin-bottom: 18px;
}
.ndn-quote {
    font-family: 'Fraunces', serif;
    font-style: italic;
    font-size: 19px;
    border-left: 3px solid #E8B86D;
    padding-left: 14px;
    line-height: 1.5;
}
.ndn-author {
    font-size: 12.5px;
    opacity: .6;
    text-transform: uppercase;
    letter-spacing: .07em;
    margin-top: 6px;
}
.ndn-eyebrow {
    font-size: 12.5px;
    letter-spacing: .12em;
    text-transform: uppercase;
    opacity: .6;
}
.streak-badge {
    display:inline-block; background: rgba(232,184,109,0.15); color:#E8B86D;
    border-radius: 999px; padding: 4px 14px; font-weight:600; font-size: 14px;
}
</style>
""", unsafe_allow_html=True)

# ----------------------------------------------------------------------
# SETUP
# ----------------------------------------------------------------------
conn = get_conn()

today = date.today()
yesterday = today - timedelta(days=1)
tomorrow = today + timedelta(days=1)

today_s = today.isoformat()
yesterday_s = yesterday.isoformat()
tomorrow_s = tomorrow.isoformat()

ensure_day(conn, today_s)
ensure_day(conn, yesterday_s)
ensure_day(conn, tomorrow_s)

# ----------------------------------------------------------------------
# SIDEBAR NAV
# ----------------------------------------------------------------------
st.sidebar.markdown("## 🌙 Next-Day Navigator")
page = st.sidebar.radio(
    "Go to",
    ["☀️ Today's Focus", "🌙 Plan Tonight", "📊 Weekly Insights"],
    label_visibility="collapsed",
)
st.sidebar.markdown("---")
st.sidebar.caption(f"Today: {today.strftime('%A, %d %B %Y')}")

# ===========================================================================
# PAGE 1 — TODAY'S FOCUS (morning)
# ===========================================================================
if page == "☀️ Today's Focus":
    st.markdown(f'<div class="ndn-eyebrow">Good Morning Sneha🌸˚ ̊.</div>', unsafe_allow_html=True)
    st.title("Today's Focus")

    quote_text, quote_author = fetch_quote(today_s)
    colq, colbtn = st.columns([5, 1])
    with colq:
        st.markdown(
            f'<div class="ndn-card"><div class="ndn-quote">“{quote_text}”</div>'
            f'<div class="ndn-author">— {quote_author}</div></div>',
            unsafe_allow_html=True,
        )
    with colbtn:
        if st.button("🔁 New", use_container_width=True):
            fetch_quote.clear()
            st.rerun()

    intention = get_intention(conn, today_s)
    if intention:
        st.markdown(
            f'<div class="ndn-card"><div class="ndn-eyebrow">Your intention</div>'
            f'<div style="font-size:17px;font-style:italic;margin-top:6px;">“{intention}”</div></div>',
            unsafe_allow_html=True,
        )

    tasks = get_tasks(conn, today_s)

    pct = day_completion_pct(conn, today_s) or 0
    streak = 0
    d = yesterday
    while True:
        p = day_completion_pct(conn, d.isoformat())
        if p is not None and p >= STREAK_THRESHOLD:
            streak += 1
            d -= timedelta(days=1)
        else:
            break

    c1, c2, c3 = st.columns(3)
    c1.metric("Today's progress", f"{pct}%")
    c2.metric("Tasks", f"{sum(t['done'] for t in tasks)}/{len(tasks)}" if tasks else "0/0")
    c3.markdown(f'<br><span class="streak-badge">🔥 {streak}-day streak</span>', unsafe_allow_html=True)

    st.progress(pct / 100)

    st.markdown("### Your priorities for today")
    if not tasks:
        st.info("No plan set for today yet. Head to **🌙 Plan Tonight** the evening before to set tomorrow's focus list.")
    else:
        for t in tasks:
            checked = st.checkbox(t["text"], value=t["done"], key=f"today_{t['id']}")
            if checked != t["done"]:
                set_task_done(conn, t["id"], checked)
                st.rerun()

# ===========================================================================
# PAGE 2 — PLAN TONIGHT (evening)
# ===========================================================================
elif page == "🌙 Plan Tonight":
    st.markdown('<div class="ndn-eyebrow">Wind down & plan ahead</div>', unsafe_allow_html=True)
    st.title("Plan Tonight")

    # --- Reflection on yesterday ---
    st.markdown("### Reflect on yesterday")
    yesterday_tasks = get_tasks(conn, yesterday_s)
    if not yesterday_tasks:
        st.caption("No plan was set for yesterday — nothing to reflect on. Fresh start!")
    else:
        st.caption("Mark off what you actually got done yesterday before planning ahead.")
        for t in yesterday_tasks:
            checked = st.checkbox(t["text"], value=t["done"], key=f"yest_{t['id']}")
            if checked != t["done"]:
                set_task_done(conn, t["id"], checked)
                st.rerun()
        pct_y = day_completion_pct(conn, yesterday_s) or 0
        st.caption(f"Yesterday's completion: **{pct_y}%**")

    st.markdown("---")

    # --- Tomorrow's intention ---
    st.markdown("### Tomorrow's intention")
    current_intention = get_intention(conn, tomorrow_s)
    new_intention = st.text_area(
        "One sentence — what does a good day look like tomorrow?",
        value=current_intention,
        placeholder="e.g. Deep-focus on the proposal, move my body, be present at dinner.",
        height=70,
        label_visibility="collapsed",
    )
    if new_intention != current_intention:
        set_intention(conn, tomorrow_s, new_intention)

    # --- Tomorrow's priorities ---
    st.markdown("### Top priorities for tomorrow")
    st.caption("Keep it short — 3 to 8 things that actually matter.")

    tomorrow_tasks = get_tasks(conn, tomorrow_s)
    for t in tomorrow_tasks:
        col1, col2 = st.columns([6, 1])
        col1.write(f"• {t['text']}")
        if col2.button("✕", key=f"rm_{t['id']}"):
            remove_task(conn, t["id"])
            st.rerun()

    with st.form("add_task_form", clear_on_submit=True):
        new_task = st.text_input("Add a priority", placeholder="Type a priority and press Add…")
        submitted = st.form_submit_button("Add priority")
        if submitted and new_task.strip():
            if len(tomorrow_tasks) >= 8:
                st.warning("Try to stay under 8 priorities — keep tomorrow focused.")
            else:
                add_task(conn, tomorrow_s, new_task.strip())
                st.rerun()

    if tomorrow_tasks:
        st.success(f"✅ {len(tomorrow_tasks)} priorities locked in for tomorrow. See you in the morning!")

# ===========================================================================
# PAGE 3 — WEEKLY INSIGHTS
# ===========================================================================
else:
    st.markdown('<div class="ndn-eyebrow">Look back to move forward</div>', unsafe_allow_html=True)
    st.title("Weekly Insights")

    df = all_days_dataframe(conn)

    if df.empty:
        st.info("No data yet — start planning and checking off tasks to see insights here.")
    else:
        last_7 = df[df["day"] >= pd.Timestamp(today - timedelta(days=6))]
        daily_pct = (
            last_7.groupby("day")["done"].mean().mul(100).round(1).rename("Completion %")
        )

        avg_pct = round(daily_pct.mean(), 1) if not daily_pct.empty else 0
        total_tasks = len(last_7)
        total_done = int(last_7["done"].sum())

        c1, c2, c3 = st.columns(3)
        c1.metric("7-day average completion", f"{avg_pct}%")
        c2.metric("Tasks planned (7d)", total_tasks)
        c3.metric("Tasks completed (7d)", total_done)

        st.markdown("#### Daily completion, last 7 days")
        chart_df = daily_pct.reset_index()
        chart_df["day"] = chart_df["day"].dt.strftime("%a %d")
        st.bar_chart(chart_df.set_index("day"))

        # simple auto-generated insight
        if not daily_pct.empty:
            best_day = daily_pct.idxmax().strftime("%A")
            worst_day = daily_pct.idxmin().strftime("%A")
            if avg_pct >= 80:
                msg = f"Strong week — you're averaging **{avg_pct}%** completion. {best_day} was your best day. Keep the list short and specific to sustain this."
            elif avg_pct >= 50:
                msg = f"Solid but uneven week (**{avg_pct}%** average). {best_day} worked well, while {worst_day} slipped — consider what was different about that day's plan."
            else:
                msg = f"This week's completion averaged **{avg_pct}%**. That's often a sign the lists were too long — try trimming tomorrow's plan to 3 must-do items instead of a long list."
            st.markdown(f'<div class="ndn-card">💡 {msg}</div>', unsafe_allow_html=True)

        st.markdown("#### All logged tasks")
        st.dataframe(
            df[["day", "task", "done", "intention"]].sort_values("day", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("---")
        st.markdown("#### Export for Power BI")
        st.caption(
            "Download the full task-level history as CSV — import it directly into Power BI "
            "(Get Data → Text/CSV) to build your own weekly/monthly dashboards, trend lines, "
            "or completion heatmaps."
        )
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download CSV for Power BI",
            data=csv,
            file_name=f"next_day_navigator_export_{today_s}.csv",
            mime="text/csv",
        )
