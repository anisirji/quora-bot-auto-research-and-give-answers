# Quora Auto-Reply Bot for Viraluxx - Setup Guide

## 1. Install Dependencies

```bash
pip3 install -r requirements.txt
python3 -m playwright install chromium
```

## 2. Configure .env

```
DB_URL=postgresql://...your-neon-url...
SERP_API_KEY=your-serpapi-key
OPENAI_API_KEY=your-openai-key
QUORA_ACCOUNTS=email1:password1,email2:password2
```

## 3. One-Time Quora Login

```bash
python3 main.py login
```
- A browser window opens
- Solve Cloudflare captcha if it appears
- Login to Quora manually
- Browser closes automatically once logged in
- Session is saved — you won't need to login again

## 4. Daily Usage

### Option A: Full Pipeline (recommended)
```bash
python3 main.py run
```
This does everything in order:
1. Extracts new questions from Quora (4 API calls)
2. Generates AI answers for all pending questions
3. Posts one answer to Quora (if 2h cooldown has passed)

### Option B: Step by Step
```bash
python3 main.py extract    # Find new questions
python3 main.py generate   # Generate answers for pending questions
python3 main.py post       # Post one answer (respects 2h cooldown)
```

### View Status
```bash
python3 main.py show       # Table view in terminal
streamlit run dashboard.py # Web dashboard with clickable links
```

## 5. Anti-Spam Rules (automatic)

- 1 post every 2 hours minimum
- Max 3 posts per account per day
- Max 10 posts total per day
- Random scrolling and typing delays
- Account rotation when multiple accounts configured

## 6. Commands Reference

| Command | What it does |
|---------|-------------|
| `python3 main.py login` | One-time browser login to Quora |
| `python3 main.py extract` | Find Quora questions (4 SerpAPI calls) |
| `python3 main.py generate` | Generate AI answers for pending questions |
| `python3 main.py post` | Post one answer (checks 2h cooldown) |
| `python3 main.py run` | Full pipeline: extract + generate + post |
| `python3 main.py show` | Show all entries in terminal |
| `streamlit run dashboard.py` | Web dashboard with links |
