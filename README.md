# Quora Auto-Research & Answer Bot

Automatically finds relevant Quora questions, generates human-like story-based answers using AI, and posts them — all on autopilot.

## How It Works

```
SerpAPI (Google Search) → Find Quora questions
         ↓
OpenAI GPT-4o → Generate story-based answers
         ↓
Playwright → Auto-post answers to Quora
         ↓
Neon PostgreSQL → Track everything
         ↓
Dashboard → View question/answer links
```

## Tech Stack

| Component | Tech |
|-----------|------|
| Question Discovery | SerpAPI (Google Search API) |
| Answer Generation | OpenAI GPT-4o |
| Auto-Posting | Playwright + playwright-stealth |
| Database | Neon PostgreSQL + SQLAlchemy |
| CLI | Typer + Rich |
| Local Dashboard | Streamlit |
| Static Dashboard | HTML + Neon Serverless JS Driver |

## Setup

### 1. Install Dependencies

```bash
pip3 install -r requirements.txt
python3 -m playwright install chromium
```

### 2. Configure `.env`

```
DB_URL=postgresql://...your-neon-url...
SERP_API_KEY=your-serpapi-key
OPENAI_API_KEY=your-openai-key
QUORA_ACCOUNTS=email1:password1,email2:password2
```

### 3. One-Time Quora Login

```bash
python3 main.py login
```

A browser opens — login to Quora manually. Session is saved and reused automatically.

## Usage

### Full Pipeline (recommended)

```bash
python3 main.py run
```

This does everything in order:
1. Extracts new questions from Quora (6 optimized API calls)
2. Generates AI answers for all pending questions
3. Posts one answer to Quora (respects cooldown)

### Step by Step

```bash
python3 main.py extract      # Find new questions
python3 main.py generate     # Generate answers for pending questions
python3 main.py regenerate   # Re-generate answers for all non-posted entries
python3 main.py post          # Post one answer (respects cooldown)
python3 main.py show          # View all entries in terminal
```

### Dashboard

```bash
python3 -m streamlit run dashboard.py    # Local dashboard with action buttons
open dashboard.html                       # Static dashboard (reads from Neon DB)
```

## Anti-Spam Protection

- Configurable cooldown between posts (default: 1 min, recommended: 120 min)
- Max 3 posts per account per day
- Max 10 posts total per day
- Random scrolling and typing delays
- Account rotation with multiple accounts
- playwright-stealth for bot detection bypass

## Answer Style

Answers are generated as personal stories — not generic advice. The AI writes as a 20-something sharing their real experience with growing social media accounts, including failures, emotions, and specific details that make it feel authentic.

## Project Structure

```
main.py              # CLI entry point (Typer)
config.py            # Environment vars, search queries, anti-spam settings
db.py                # PostgreSQL database (SQLAlchemy ORM)
scraper.py           # SerpAPI question extraction
reply_generator.py   # GPT-4o answer generation
poster.py            # Playwright auto-poster
dashboard.py         # Streamlit local dashboard
dashboard.html       # Static HTML dashboard (Neon serverless)
generate_html.py     # Generate static HTML from DB
```
