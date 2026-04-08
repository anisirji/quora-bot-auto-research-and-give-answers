import typer
from rich.console import Console
from rich.table import Table

from db import init_db, get_session, Entry
from scraper import extract_all
from reply_generator import generate_answer
from poster import post_one_answer, login_account, _check_cooldown, _get_last_post_time
from config import QUORA_ACCOUNTS

app = typer.Typer(help="Quora Question Extractor & Auto-Reply for Viraluxx")
console = Console()


@app.callback()
def startup():
    """Initialize database on every run."""
    init_db()


@app.command()
def login():
    """One-time login: opens browser for you to login to Quora manually. Saves session."""
    if not QUORA_ACCOUNTS:
        console.print("[red]No accounts in .env. Add QUORA_ACCOUNTS first.[/red]")
        return
    for acc in QUORA_ACCOUNTS:
        console.print(f"[bold]Logging in: {acc['email']}[/bold]")
        login_account(acc)
    console.print("[green]All accounts logged in. Sessions saved.[/green]")


@app.command()
def extract():
    """Extract Quora questions using optimized search queries (3-4 API calls)."""
    console.print("[bold]Extracting Quora questions...[/bold]\n")
    questions = extract_all()
    console.print(f"\n  Found {len(questions)} unique questions")

    session = get_session()
    added = 0
    for q in questions:
        existing = session.query(Entry).filter_by(question_url=q["url"]).first()
        if existing:
            continue
        entry = Entry(question_title=q["title"], question_url=q["url"])
        session.add(entry)
        added += 1

    session.commit()
    session.close()
    console.print(f"[green]  {added} new saved, {len(questions) - added} duplicates skipped.[/green]")


@app.command()
def generate():
    """Generate AI answers for all pending questions."""
    session = get_session()
    pending = session.query(Entry).filter(Entry.status == "pending").all()

    if not pending:
        console.print("[yellow]No pending questions to answer.[/yellow]")
        session.close()
        return

    console.print(f"[bold]Generating answers for {len(pending)} questions...[/bold]\n")

    for i, entry in enumerate(pending):
        console.print(f"  [{i+1}/{len(pending)}] {entry.question_title[:60]}...")
        try:
            answer = generate_answer(entry.question_title)
            entry.answer_text = answer
            entry.status = "answered"
            session.commit()
            console.print(f"       [green]Done[/green]")
        except Exception as e:
            console.print(f"       [red]Error: {e}[/red]")

    session.close()
    console.print(f"\n[green]Answer generation complete.[/green]")


@app.command()
def regenerate():
    """Re-generate AI answers for all non-posted entries (pending, answered, failed)."""
    session = get_session()
    entries = session.query(Entry).filter(Entry.status != "posted").all()

    if not entries:
        console.print("[yellow]No non-posted entries to regenerate.[/yellow]")
        session.close()
        return

    console.print(f"[bold]Regenerating answers for {len(entries)} entries...[/bold]\n")

    for i, entry in enumerate(entries):
        console.print(f"  [{i+1}/{len(entries)}] {entry.question_title[:60]}...")
        try:
            answer = generate_answer(entry.question_title)
            entry.answer_text = answer
            entry.status = "answered"
            session.commit()
            console.print(f"       [green]Done[/green]")
        except Exception as e:
            console.print(f"       [red]Error: {e}[/red]")

    session.close()
    console.print(f"\n[green]Regeneration complete.[/green]")


@app.command()
def post():
    """Post ONE answer to Quora (checks 2h cooldown from DB first)."""
    console.print("[bold]Checking cooldown...[/bold]")

    last = _get_last_post_time()
    if last:
        console.print(f"  Last post: {last.strftime('%Y-%m-%d %H:%M:%S')} UTC")

    ok, mins_left = _check_cooldown()
    if not ok:
        console.print(f"[yellow]  Cooldown active — {mins_left:.0f} min remaining. Try later.[/yellow]")
        return

    console.print("[green]  Cooldown clear. Posting one answer...[/green]\n")
    post_one_answer()


@app.command()
def run():
    """Full pipeline: extract → generate answers → post one (with cooldown check)."""
    console.print("[bold blue]═══ Full Pipeline ═══[/bold blue]\n")

    # Step 1: Extract
    console.print("[bold]Step 1: Extracting questions...[/bold]\n")
    questions = extract_all()
    session = get_session()
    added = 0
    for q in questions:
        existing = session.query(Entry).filter_by(question_url=q["url"]).first()
        if existing:
            continue
        entry = Entry(question_title=q["title"], question_url=q["url"])
        session.add(entry)
        added += 1
    session.commit()
    console.print(f"[green]  {added} new questions saved.[/green]\n")

    # Step 2: Generate answers for pending
    console.print("[bold]Step 2: Generating answers...[/bold]\n")
    pending = session.query(Entry).filter(Entry.status == "pending").all()
    for i, entry in enumerate(pending):
        console.print(f"  [{i+1}/{len(pending)}] {entry.question_title[:60]}...")
        try:
            answer = generate_answer(entry.question_title)
            entry.answer_text = answer
            entry.status = "answered"
            session.commit()
            console.print(f"       [green]Done[/green]")
        except Exception as e:
            console.print(f"       [red]Error: {e}[/red]")
    session.close()

    # Step 3: Post one answer (if cooldown allows)
    console.print(f"\n[bold]Step 3: Posting to Quora...[/bold]\n")
    ok, mins_left = _check_cooldown()
    if not ok:
        console.print(f"[yellow]  Cooldown active — {mins_left:.0f} min remaining. Skipping post.[/yellow]")
    else:
        post_one_answer()

    console.print(f"\n[bold green]═══ Pipeline Complete ═══[/bold green]")


@app.command()
def show():
    """Show all entries in a table."""
    session = get_session()
    entries = session.query(Entry).order_by(Entry.id.desc()).all()

    if not entries:
        console.print("[yellow]No entries yet. Run 'extract' first.[/yellow]")
        session.close()
        return

    table = Table(title="Quora Entries")
    table.add_column("ID", width=4)
    table.add_column("Status", width=10)
    table.add_column("Question", max_width=45)
    table.add_column("Account", width=20)
    table.add_column("Posted At", width=20)

    for e in entries:
        status_color = {
            "pending": "yellow",
            "answered": "blue",
            "posted": "green",
            "failed": "red",
        }.get(e.status, "white")

        table.add_row(
            str(e.id),
            f"[{status_color}]{e.status}[/{status_color}]",
            e.question_title[:45] if e.question_title else "-",
            e.account_used or "-",
            e.posted_at.strftime("%Y-%m-%d %H:%M") if e.posted_at else "-",
        )

    console.print(table)

    # Show cooldown status
    last = _get_last_post_time()
    if last:
        ok, mins_left = _check_cooldown()
        if ok:
            console.print(f"\n[green]Cooldown clear — ready to post.[/green]")
        else:
            console.print(f"\n[yellow]Next post in {mins_left:.0f} minutes.[/yellow]")

    session.close()


if __name__ == "__main__":
    app()
