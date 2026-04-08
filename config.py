import os
from dotenv import load_dotenv

load_dotenv()

# ── Database ─────────────────────────────────────────────────────────────────
DB_URL = os.getenv("DB_URL")

# ── API Keys ─────────────────────────────────────────────────────────────────
SERP_API_KEY = os.getenv("SERP_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ── Quora Accounts (format: email1:pass1,email2:pass2,...) ───────────────────
def parse_quora_accounts():
    raw = os.getenv("QUORA_ACCOUNTS", "")
    if not raw:
        return []
    accounts = []
    for pair in raw.split(","):
        pair = pair.strip()
        if ":" in pair:
            email, password = pair.split(":", 1)
            accounts.append({"email": email.strip(), "password": password.strip()})
    return accounts

QUORA_ACCOUNTS = parse_quora_accounts()

# ── Anti-Spam Settings ───────────────────────────────────────────────────────
COOLDOWN_MINUTES = 1  # minimum minutes between posts (per account)
MAX_POSTS_PER_ACCOUNT_PER_DAY = 3
MAX_TOTAL_POSTS_PER_DAY = 10

# ── Optimized Search Queries (3-4 broad queries instead of 50+ keywords) ────
SEARCH_QUERIES = [
    # Tool/service discovery questions (high purchase intent)
    'site:quora.com "best tool" OR "best app" OR "best site" to grow OR increase followers',
    'site:quora.com "paid tool" OR "paid service" OR "top 10" followers OR growth OR engagement',
    'site:quora.com "any tool" OR "recommend" OR "which platform" buy followers OR likes OR views',
    'site:quora.com "is there" OR "what is" best way to get OR buy OR increase followers fast',
    # General growth questions (still valuable)
    'site:quora.com "how to grow" instagram OR youtube OR tiktok followers 2024 OR 2025',
    'site:quora.com "grow telegram" OR "grow twitter" OR "grow X" followers OR subscribers',
]
