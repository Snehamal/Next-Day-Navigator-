# Next-Day Navigator (Streamlit edition) 🌙→☀️

Plan tomorrow before bed. Wake up to a motivational quote and your locked-in focus list.
Reflect each evening on yesterday. Track your streak. Export your week to Power BI.

## Setup

1. Install Python 3.9+.
2. From this folder, install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run the app:
   ```
   streamlit run app.py
   ```
4. It opens in your browser at `http://localhost:8501`.

Your data is stored locally in `data/navigator.db` (SQLite) — nothing leaves your machine, and it persists between sessions.

## Pages

- **☀️ Today's Focus** — your morning view: a fresh motivational quote (pulled live from the free ZenQuotes API, with an offline fallback if you're not connected), your intention from last night, your checklist, today's completion %, and your current streak.
- **🌙 Plan Tonight** — your evening view: first reflect on (check off) yesterday's tasks, then write tomorrow's one-line intention and add 3–8 priorities for tomorrow.
- **📊 Weekly Insights** — a 7-day completion chart, an auto-generated text insight about your week, the full task log, and a **CSV export button** so you can pull your whole history into **Power BI** (or Excel) for deeper trend analysis, heatmaps, monthly views, etc.

## Power BI workflow (optional)
1. Use the app daily for at least a few days so there's data to analyze.
2. Go to **📊 Weekly Insights → Download CSV for Power BI**.
3. In Power BI Desktop: `Get Data → Text/CSV` → select the downloaded file.
4. Each row is one task with its date, text, intention, and done/not-done flag, plus a same-row `day_completion_pct` column — ready to build a date-axis line chart, a completion heatmap by weekday, or whatever view you like.

## Notes
- Streak counts consecutive days (walking backward from yesterday) where completion was 70% or higher. You can change `STREAK_THRESHOLD` near the top of `app.py` if you want a stricter/looser bar.
- The quote refreshes hourly automatically, or tap "🔁 New" any time.
- To reset everything, just delete the `data/navigator.db` file.
