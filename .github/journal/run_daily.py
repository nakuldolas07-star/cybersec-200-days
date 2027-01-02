import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

JOURNAL_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(JOURNAL_DIR, "..", ".."))
STATE_PATH = os.path.join(JOURNAL_DIR, "state.json")
SYLLABUS_PATH = os.path.join(JOURNAL_DIR, "syllabus.json")
ENTRIES_PATH = os.path.join(JOURNAL_DIR, "entries.json")

IST = timezone(timedelta(hours=5, minutes=30))
MAX_DAYS = 200

# Odd dates -> even hours in 12h clock
TARGET_HOURS_ODD = [10, 12, 14, 16, 18, 20]
VALID_HOURS_ODD = [10, 12, 14, 16, 18, 20, 22]

# Even dates -> odd hours in 12h clock
TARGET_HOURS_EVEN = [11, 13, 15, 17, 19]
VALID_HOURS_EVEN = [11, 13, 15, 17, 19, 21]


def daily_target(date_str: str, day_of_month: int) -> tuple[int, int, list[int]]:
    is_odd_date = (day_of_month % 2) == 1
    target_hours = TARGET_HOURS_ODD if is_odd_date else TARGET_HOURS_EVEN
    valid_hours = VALID_HOURS_ODD if is_odd_date else VALID_HOURS_EVEN
    digest = hashlib.sha256(f"cybersec-200-days:{date_str}".encode("utf-8")).digest()
    target_hour = target_hours[digest[0] % len(target_hours)]
    target_minute = 5 + (digest[1] % 31)  # :05 to :35 so queue delays stay inside the parity hour
    return target_hour, target_minute, valid_hours


def update_readme(day: int, date_str: str, title: str, rel_path: str) -> None:
    readme_path = os.path.join(REPO_ROOT, "README.md")
    header = (
        "# Cybersec 200-Day Learning Journal\n\n"
        "Daily student study notes following the roadmap and resources in "
        "[Cybersec404](https://github.com/nakuldolas07-star/Cybersec404).\n\n"
        "## Progress Log\n\n"
        "| Day | Date (IST) | Topic | Notes |\n"
        "| --- | ---------- | ----- | ----- |\n"
    )
    if os.path.exists(readme_path):
        with open(readme_path, "r", encoding="utf-8") as f:
            existing = f.read()
    else:
        existing = ""

    base_text = existing.rstrip() + "\n" if "| Day | Date (IST) | Topic | Notes |" in existing else header
    row = f"| Day {day:03d} | {date_str} | {title} | [{os.path.basename(rel_path)}]({rel_path}) |"
    day_prefix = f"| Day {day:03d} |"
    lines = base_text.splitlines()
    for idx, line in enumerate(lines):
        if line.startswith(day_prefix):
            lines[idx] = row
            break
    else:
        lines.append(row)

    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def post_cybersec404_comment(source_repo: str, issue_number: int, body: str) -> None:
    token = os.environ.get("GH_PAT", "").strip()
    if not token:
        print("[cloud-journal] GH_PAT secret is not set; skipping Cybersec404 issue comment.")
        return

    url = f"https://api.github.com/repos/{source_repo}/issues/{issue_number}/comments"
    req = urllib.request.Request(
        url,
        data=json.dumps({"body": body}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "cybersec-200-days-journal",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[cloud-journal] Posted Cybersec404 comment: {data.get('html_url')}")
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        print(f"[cloud-journal] Warning: Cybersec404 comment failed ({e.code}): {err_body}")


def main() -> int:
    force_run = os.environ.get("FORCE_RUN", "false").lower() == "true"
    now = datetime.now(timezone.utc).astimezone(IST)
    today_str = now.strftime("%Y-%m-%d")

    with open(STATE_PATH, "r", encoding="utf-8") as f:
        state = json.load(f)

    completed_days = int(state.get("completed_days", 0))
    if completed_days >= MAX_DAYS:
        print(f"[cloud-journal] All {MAX_DAYS} days completed. Stopping.")
        return 0

    completed_dates = state.get("completed_dates", {})
    if today_str in completed_dates and not force_run:
        print(f"[cloud-journal] Skipping: {today_str} already completed (Day {completed_dates[today_str]}).")
        return 0

    target_hour, target_minute, valid_hours = daily_target(today_str, now.day)
    parity_ok = now.hour in valid_hours
    time_reached = (now.hour, now.minute) >= (target_hour, target_minute)

    if not force_run and not (parity_ok and time_reached):
        parity_label = "odd date -> even 12h hour" if (now.day % 2 == 1) else "even date -> odd 12h hour"
        print(
            f"[cloud-journal] Gate closed ({parity_label}). Now: {now.strftime('%Y-%m-%d %H:%M')} IST, "
            f"Target: {target_hour:02d}:{target_minute:02d} IST, Valid hours: {valid_hours}."
        )
        return 0

    next_day = completed_days + 1
    with open(SYLLABUS_PATH, "r", encoding="utf-8") as f:
        syllabus = {item["day"]: item for item in json.load(f)}
    with open(ENTRIES_PATH, "r", encoding="utf-8") as f:
        entries = {item["day"]: item for item in json.load(f)}

    topic = syllabus[next_day]
    entry = entries[next_day]
    slug = topic["slug"]
    title = topic["title"]
    rel_path = f"days/day-{next_day:03d}-{slug}.md"

    days_dir = os.path.join(REPO_ROOT, "days")
    os.makedirs(days_dir, exist_ok=True)
    note_text = entry["note"].replace("{{DATE}}", today_str).rstrip() + "\n"
    with open(os.path.join(REPO_ROOT, rel_path), "w", encoding="utf-8") as f:
        f.write(note_text)

    update_readme(next_day, today_str, title, rel_path)

    state["completed_days"] = next_day
    completed_dates[today_str] = next_day
    state["completed_dates"] = completed_dates
    state["last_run_ist"] = now.isoformat()
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

    source_repo = state.get("source_repo", "nakuldolas07-star/Cybersec404")
    issue_number = int(state.get("issue_number", 2))
    post_cybersec404_comment(source_repo, issue_number, entry["comment"])

    print(f"[cloud-journal] Prepared Day {next_day} ({rel_path}) for {today_str} IST.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
