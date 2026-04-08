"""Generate a standalone HTML dashboard from the database. Upload to Netlify."""
import json
from db import init_db, get_session, Entry

init_db()

session = get_session()
entries = session.query(Entry).order_by(Entry.id.desc()).all()

data = []
for e in entries:
    data.append({
        "id": e.id,
        "title": e.question_title or "",
        "question_url": e.question_url or "",
        "answer_url": e.answer_url or "",
        "status": e.status or "pending",
        "account": e.account_used or "",
        "posted_at": e.posted_at.strftime("%Y-%m-%d %H:%M") if e.posted_at else "",
    })

session.close()

total = len(data)
pending = sum(1 for d in data if d["status"] == "pending")
answered = sum(1 for d in data if d["status"] == "answered")
posted = sum(1 for d in data if d["status"] == "posted")
failed = sum(1 for d in data if d["status"] == "failed")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Quora Bot Dashboard - Viraluxx</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f1117; color: #e0e0e0; padding: 24px; }}
  h1 {{ font-size: 1.6rem; margin-bottom: 20px; color: #fff; }}
  .stats {{ display: flex; gap: 16px; margin-bottom: 24px; flex-wrap: wrap; }}
  .stat {{ background: #1a1d27; border: 1px solid #2a2d37; border-radius: 8px; padding: 16px 24px; min-width: 140px; }}
  .stat-label {{ font-size: 0.8rem; color: #888; text-transform: uppercase; letter-spacing: 0.5px; }}
  .stat-value {{ font-size: 1.8rem; font-weight: 700; margin-top: 4px; }}
  .filters {{ margin-bottom: 20px; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
  .filters label {{ font-size: 0.85rem; color: #aaa; }}
  .filters select, .filters input {{ background: #1a1d27; border: 1px solid #2a2d37; color: #e0e0e0; padding: 8px 12px; border-radius: 6px; font-size: 0.85rem; }}
  .filters input {{ width: 260px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
  th {{ background: #1a1d27; text-align: left; padding: 10px 12px; color: #aaa; font-weight: 600; text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.5px; border-bottom: 2px solid #2a2d37; position: sticky; top: 0; }}
  td {{ padding: 10px 12px; border-bottom: 1px solid #1e2130; vertical-align: top; }}
  tr:hover {{ background: #1a1d27; }}
  a {{ color: #6ea8fe; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .badge {{ display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; }}
  .badge-pending {{ background: #3d3200; color: #ffc107; }}
  .badge-answered {{ background: #002b5c; color: #6ea8fe; }}
  .badge-posted {{ background: #0a3622; color: #75d99a; }}
  .badge-failed {{ background: #3d0a0a; color: #ff6b6b; }}
  .title-cell {{ max-width: 400px; }}
  .empty {{ text-align: center; padding: 40px; color: #666; }}
  .footer {{ margin-top: 24px; font-size: 0.75rem; color: #555; text-align: center; }}
</style>
</head>
<body>

<h1>Quora Bot Dashboard</h1>

<div class="stats">
  <div class="stat"><div class="stat-label">Total</div><div class="stat-value" style="color:#fff">{total}</div></div>
  <div class="stat"><div class="stat-label">Pending</div><div class="stat-value" style="color:#ffc107">{pending}</div></div>
  <div class="stat"><div class="stat-label">Answered</div><div class="stat-value" style="color:#6ea8fe">{answered}</div></div>
  <div class="stat"><div class="stat-label">Posted</div><div class="stat-value" style="color:#75d99a">{posted}</div></div>
  <div class="stat"><div class="stat-label">Failed</div><div class="stat-value" style="color:#ff6b6b">{failed}</div></div>
</div>

<div class="filters">
  <label>Status:</label>
  <select id="statusFilter" onchange="filterTable()">
    <option value="all">All</option>
    <option value="pending">Pending</option>
    <option value="answered">Answered</option>
    <option value="posted">Posted</option>
    <option value="failed">Failed</option>
  </select>
  <label>Search:</label>
  <input type="text" id="searchBox" placeholder="Search questions..." oninput="filterTable()">
</div>

<table>
  <thead>
    <tr>
      <th>#</th>
      <th>Status</th>
      <th>Question</th>
      <th>Question Link</th>
      <th>Answer Link</th>
      <th>Account</th>
      <th>Posted At</th>
    </tr>
  </thead>
  <tbody id="tableBody"></tbody>
</table>

<div class="footer">Generated from database. Re-run <code>python3 generate_html.py</code> to update.</div>

<script>
const DATA = {json.dumps(data)};

function filterTable() {{
  const status = document.getElementById('statusFilter').value;
  const search = document.getElementById('searchBox').value.toLowerCase();
  const tbody = document.getElementById('tableBody');
  tbody.innerHTML = '';

  const filtered = DATA.filter(d => {{
    if (status !== 'all' && d.status !== status) return false;
    if (search && !d.title.toLowerCase().includes(search)) return false;
    return true;
  }});

  if (filtered.length === 0) {{
    tbody.innerHTML = '<tr><td colspan="7" class="empty">No entries found.</td></tr>';
    return;
  }}

  filtered.forEach(d => {{
    const badgeClass = 'badge-' + d.status;
    const qLink = d.question_url ? '<a href="' + d.question_url + '" target="_blank">Open</a>' : '-';
    const aLink = d.answer_url ? '<a href="' + d.answer_url + '" target="_blank">Open</a>' : '-';
    tbody.innerHTML += '<tr>' +
      '<td>' + d.id + '</td>' +
      '<td><span class="badge ' + badgeClass + '">' + d.status + '</span></td>' +
      '<td class="title-cell">' + d.title.substring(0, 80) + '</td>' +
      '<td>' + qLink + '</td>' +
      '<td>' + aLink + '</td>' +
      '<td>' + (d.account || '-') + '</td>' +
      '<td>' + (d.posted_at || '-') + '</td>' +
      '</tr>';
  }});
}}

filterTable();
</script>
</body>
</html>"""

with open("dashboard.html", "w") as f:
    f.write(html)

print(f"Generated dashboard.html with {total} entries.")
print("Upload dashboard.html to Netlify (drag & drop).")
