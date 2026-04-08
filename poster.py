import os
import random
import time
from datetime import datetime, date, timedelta

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

from config import (
    QUORA_ACCOUNTS,
    COOLDOWN_MINUTES,
    MAX_POSTS_PER_ACCOUNT_PER_DAY,
    MAX_TOTAL_POSTS_PER_DAY,
)
from db import get_session, Entry

# Persistent browser profile directory (saves cookies/session across runs)
PROFILE_DIR = os.path.join(os.path.dirname(__file__), ".browser_profiles")


def _get_profile_path(email):
    """Get or create a persistent browser profile folder for an account."""
    safe_name = email.replace("@", "_at_").replace(".", "_")
    path = os.path.join(PROFILE_DIR, safe_name)
    os.makedirs(path, exist_ok=True)
    return path


def _get_last_post_time():
    """Get the most recent posted_at timestamp from DB."""
    session = get_session()
    last = (
        session.query(Entry)
        .filter(Entry.status == "posted", Entry.posted_at.isnot(None))
        .order_by(Entry.posted_at.desc())
        .first()
    )
    session.close()
    if last and last.posted_at:
        return last.posted_at
    return None


def _check_cooldown():
    """Check if enough time has passed since last post. Returns (ok, minutes_remaining)."""
    last_post = _get_last_post_time()
    if not last_post:
        return True, 0

    elapsed = datetime.utcnow() - last_post
    required = timedelta(minutes=COOLDOWN_MINUTES)
    if elapsed >= required:
        return True, 0

    remaining = required - elapsed
    return False, remaining.total_seconds() / 60


def _get_today_total_posts():
    session = get_session()
    today_start = datetime.combine(date.today(), datetime.min.time())
    count = session.query(Entry).filter(
        Entry.posted_at >= today_start,
        Entry.status == "posted",
    ).count()
    session.close()
    return count


def _human_delay(min_sec=1.0, max_sec=3.0):
    time.sleep(random.uniform(min_sec, max_sec))


def _is_cloudflare_challenge(page):
    """Check if the page is showing a Cloudflare challenge."""
    content = page.content()
    return "Verify you are human" in content or "security verification" in content.lower()


def _wait_for_cloudflare(page, timeout=60):
    """Wait for Cloudflare challenge to be solved (user clicks checkbox in headed mode)."""
    start = time.time()
    while time.time() - start < timeout:
        if not _is_cloudflare_challenge(page):
            return True
        time.sleep(2)
    return False


def _is_logged_in(page):
    """Check if user is logged in on Quora by looking for logged-in indicators."""
    try:
        # Logged-in users see profile icon, add question button, or notifications
        indicators = [
            'a[href*="/profile/"]',
            '[aria-label="Profile"]',
            'button:has-text("Add question")',
            '[class*="SiteHeaderNotificationButton"]',
        ]
        for sel in indicators:
            if page.locator(sel).count() > 0:
                return True
        # Also check if login/signup form is NOT visible
        if page.locator('button:has-text("Log in")').count() > 0:
            return False
        if page.locator('input[type="password"]').count() > 0:
            return False
        return False
    except Exception:
        return False


def login_account(account):
    """
    One-time login: opens browser, you login manually, session saves.
    Run once per account. After that, cookies are reused automatically.
    """
    profile_path = _get_profile_path(account["email"])

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            profile_path,
            headless=False,
            slow_mo=50,
            viewport={"width": 1280, "height": 800},
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        Stealth().apply_stealth_sync(page)

        print(f"  Opening Quora for {account['email']}...")
        page.goto("https://www.quora.com/", timeout=60000)

        # Wait for Cloudflare if present
        if _is_cloudflare_challenge(page):
            print("  Cloudflare challenge — please click 'Verify you are human'")
            _wait_for_cloudflare(page, timeout=120)

        _human_delay(3, 5)

        # Check if already logged in from a previous session
        if _is_logged_in(page):
            print(f"  [OK] Already logged in! Session is valid.")
            context.close()
            return

        # Not logged in — wait for user to complete login manually
        print("  NOT logged in. Please login in the browser window now.")
        print("  (You have 5 minutes. Browser closes automatically after login.)\n")

        # Poll until logged in or timeout
        start = time.time()
        while time.time() - start < 300:  # 5 min timeout
            time.sleep(3)
            try:
                if _is_logged_in(page):
                    print(f"  [OK] Logged in! Session saved to {profile_path}")
                    _human_delay(2, 3)
                    context.close()
                    return
            except Exception:
                continue

        print("  Login timed out. Try again: python3 main.py login")
        context.close()


def post_answer(question_url, answer_text, account):
    """Post an answer using saved browser session. Returns answer URL or None."""
    profile_path = _get_profile_path(account["email"])

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            profile_path,
            headless=False,
            slow_mo=50,
            viewport={"width": 1280, "height": 800},
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        Stealth().apply_stealth_sync(page)

        try:
            # ── Navigate to question ─────────────────────────────────
            page.goto(question_url, timeout=60000)
            _human_delay(2, 4)

            # Handle Cloudflare if it appears
            if _is_cloudflare_challenge(page):
                print("    Cloudflare challenge — waiting for auto-solve...")
                if not _wait_for_cloudflare(page, timeout=60):
                    print("    Cloudflare not solved. Aborting.")
                    context.close()
                    return None
                _human_delay(2, 3)

            page.wait_for_load_state("domcontentloaded", timeout=30000)
            _human_delay(3, 5)

            # Verify we're logged in
            if not _is_logged_in(page):
                print("    NOT logged in. Run 'python3 main.py login' first.")
                page.screenshot(path="debug_not_logged_in.png")
                context.close()
                return None

            # Random scroll
            page.mouse.wheel(0, random.randint(100, 400))
            _human_delay(1, 3)

            # ── Click Answer button ──────────────────────────────────
            # Quora has multiple possible answer triggers
            answer_selectors = [
                'button:has-text("Answer")',
                'a:has-text("Answer")',
                '[class*="answer" i]:has-text("Answer")',
                'text="Answer"',
            ]
            clicked = False
            for sel in answer_selectors:
                btn = page.locator(sel)
                if btn.count() > 0:
                    try:
                        btn.first.click(timeout=5000)
                        clicked = True
                        print("    Clicked Answer button")
                        break
                    except Exception:
                        continue

            if not clicked:
                print("    Could not find Answer button — taking screenshot for debug")
                page.screenshot(path="debug_answer_btn.png")
                context.close()
                return None

            _human_delay(3, 5)

            # ── Find and click the editor ────────────────────────────
            editor_selectors = [
                '.doc [contenteditable="true"]',
                '[contenteditable="true"][data-placeholder]',
                '[role="textbox"]',
                '.q-box [contenteditable="true"]',
                '[contenteditable="true"]',
            ]
            editor_found = False
            for sel in editor_selectors:
                editor = page.locator(sel)
                if editor.count() > 0:
                    try:
                        editor.last.click(timeout=5000)
                        editor_found = True
                        print(f"    Found editor: {sel}")
                        break
                    except Exception:
                        continue

            if not editor_found:
                print("    Could not find text editor — taking screenshot for debug")
                page.screenshot(path="debug_editor.png")
                context.close()
                return None

            _human_delay(0.5, 1.5)

            # ── Type the answer ──────────────────────────────────────
            chunks = answer_text.split("\n")
            for chunk in chunks:
                page.keyboard.type(chunk, delay=random.randint(15, 40))
                page.keyboard.press("Enter")
                _human_delay(0.2, 0.6)

            _human_delay(2, 4)

            # ── Submit ───────────────────────────────────────────────
            submit_selectors = [
                'button:has-text("Post")',
                'button:has-text("Submit")',
                'button[type="submit"]',
            ]
            submitted = False
            for sel in submit_selectors:
                btn = page.locator(sel)
                if btn.count() > 0:
                    try:
                        btn.first.click(timeout=5000)
                        submitted = True
                        print("    Clicked Submit/Post button")
                        break
                    except Exception:
                        continue

            if not submitted:
                print("    Could not find Submit button — taking screenshot for debug")
                page.screenshot(path="debug_submit.png")
                context.close()
                return None

            # Wait for post to go through
            _human_delay(5, 8)
            page.wait_for_load_state("domcontentloaded", timeout=15000)

            # Try to find the actual answer permalink
            # Quora answer URLs look like: /question-slug/answer/Username
            answer_url = page.url
            try:
                # Look for the most recent answer link (ours, just posted)
                answer_links = page.locator('a[href*="/answer/"]')
                if answer_links.count() > 0:
                    href = answer_links.last.get_attribute("href")
                    if href:
                        if href.startswith("/"):
                            answer_url = f"https://www.quora.com{href}"
                        else:
                            answer_url = href
            except Exception:
                pass  # Fall back to question page URL

            context.close()
            return answer_url

        except Exception as e:
            print(f"    Posting error: {e}")
            context.close()
            return None


def post_one_answer():
    """Post exactly ONE answer, respecting the 2-hour cooldown from DB."""
    if not QUORA_ACCOUNTS:
        print("No Quora accounts configured. Add QUORA_ACCOUNTS to .env")
        return False

    ok, mins_left = _check_cooldown()
    if not ok:
        print(f"Cooldown active. Last post was less than {COOLDOWN_MINUTES} min ago.")
        print(f"  Next post available in {mins_left:.0f} minutes.")
        return False

    today_total = _get_today_total_posts()
    if today_total >= MAX_TOTAL_POSTS_PER_DAY:
        print(f"Daily limit reached ({MAX_TOTAL_POSTS_PER_DAY} posts). Try again tomorrow.")
        return False

    session = get_session()
    entry = session.query(Entry).filter(Entry.status == "answered").first()
    if not entry:
        print("No answered entries waiting to be posted.")
        session.close()
        return False

    account = QUORA_ACCOUNTS[0]
    print(f"  Posting to: {entry.question_url}")
    print(f"  Account: {account['email']}")
    print(f"  Question: {entry.question_title[:70]}")

    answer_url = post_answer(entry.question_url, entry.answer_text, account)

    if answer_url:
        entry.answer_url = answer_url
        entry.account_used = account["email"]
        entry.status = "posted"
        entry.posted_at = datetime.utcnow()
        session.commit()
        print(f"  [OK] Posted! Answer URL: {answer_url}")
        session.close()
        return True
    else:
        entry.status = "failed"
        session.commit()
        print(f"  [FAIL] Could not post answer.")
        session.close()
        return False
