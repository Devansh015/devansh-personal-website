"""Apply one due portfolio update, build it, and publish its completion atomically."""

import argparse
from datetime import date, datetime, time, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
STATE_PATH = Path(".github/portfolio-updates/state.json")
RESUME_PATH = Path(".github/portfolio-updates/resume.pdf")
WORKFLOW = "portfolio-updates.yml"
MESSAGES = {
    1: "content: update student standing to fourth year",
    2: "content: update current role to Cloud and DevOps Engineer Intern at TD",
    3: "content: replace resume PDF and fix all resume links",
    4: "cleanup: remove Interstellar Easter egg and unused assets",
}


def command(*args, cwd=ROOT, capture=False):
    result = subprocess.run(args, cwd=cwd, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else None


def load_state(root):
    state = json.loads((root / STATE_PATH).read_text())
    if state["schema_version"] != 1 or state["timezone"] != "America/Toronto":
        raise ValueError("Unexpected schedule configuration")
    if not isinstance(state["scheduled_hour"], int) or not 0 <= state["scheduled_hour"] <= 23:
        raise ValueError("The scheduled hour must be between 0 and 23")
    records = state["completed"]
    if [r["day"] for r in records] != list(range(1, len(records) + 1)) or len(records) > 4:
        raise ValueError("Completion records must contain consecutive days 1 through 4")
    dates = [date.fromisoformat(r["eastern_date"]) for r in records]
    if dates != sorted(set(dates)):
        raise ValueError("Completion dates must be distinct and increasing")
    return state


def due_day(state, now):
    """Never catch up multiple tasks in a day, including after a failed run."""
    if now.tzinfo is None:
        raise ValueError("The schedule requires a timezone-aware clock")
    local = now.astimezone(ZoneInfo(state["timezone"]))
    completed = state["completed"]
    if len(completed) == 4:
        return None
    day = len(completed) + 1
    earliest = date.fromisoformat(state["first_date"]) + timedelta(days=day - 1)
    # Compare the full due instant. A run delayed past midnight must not be
    # discarded just because it is before noon on its eventual execution date.
    earliest_at = datetime.combine(earliest, time(state["scheduled_hour"]), tzinfo=local.tzinfo)
    if local < earliest_at:
        return None
    if completed and local.date() <= date.fromisoformat(completed[-1]["eastern_date"]):
        return None
    return day


def source_files(root):
    paths = command("git", "ls-files", cwd=root, capture=True).splitlines()
    extensions = {".tsx", ".ts", ".jsx", ".js", ".mdx", ".html", ".md", ".txt", ".json"}
    return [root / p for p in paths if not p.startswith(".github/")
            and Path(p).suffix in extensions and (root / p).is_file()]


def replace_once(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one {old!r} in {path}")
    path.write_text(text.replace(old, new, 1))


def student_update(root):
    # Match present student bios; preserve the historical third-year blog story.
    pattern = re.compile(r"\bthird([-\u2010\u2011\u2013\u2014\s]+)year(?=[^.!?\n]{0,80}\bstudent\b)", re.I)
    changed = 0
    for path in source_files(root):
        text = path.read_text()
        updated, count = pattern.subn(
            lambda m: ("Fourth" if m[0][0].isupper() else "fourth") + m[1] + "year", text)
        if count:
            path.write_text(updated)
            changed += count
    if not changed:
        raise ValueError("No current third-year student reference found; review before advancing")


def role_update(root):
    page = root / "app/page.tsx"
    replace_once(page, "Currently a Research Assistant at the University of California Merced.",
                 "Currently a Cloud and DevOps Engineer Intern at TD.")
    replace_once(page, 'role: "DevOps Engineer Intern"',
                 'role: "Cloud and DevOps Engineer Intern"')
    replace_once(root / "app/experience/page.tsx", 'position: "DevOps Engineer Intern"',
                 'position: "Cloud and DevOps Engineer Intern"')


def verify_resume(root, state):
    expected = state["resume_sha256"]
    public = root / "public/Devansh_JainResume.pdf"
    if hashlib.sha256(public.read_bytes()).hexdigest() != expected:
        raise ValueError("Published resume does not match the supplied PDF")
    links = []
    for path in source_files(root):
        if path.suffix not in {".tsx", ".ts", ".jsx", ".js", ".mdx", ".html"}:
            continue
        # Include href, download, and data-driven PDF URLs, regardless of quote style.
        links.extend(re.findall(r'''["'`]([^"'`\n]*[Rr]esume[^"'`\n]*\.pdf)["'`]''', path.read_text()))
    if len(links) < 2 or set(links) != {"/Devansh_JainResume.pdf"}:
        raise ValueError(f"Unexpected resume link targets: {links}")
    return links


def resume_update(root, state):
    incoming = root / RESUME_PATH
    if hashlib.sha256(incoming.read_bytes()).hexdigest() != state["resume_sha256"]:
        raise ValueError("Supplied resume checksum mismatch")
    shutil.copyfile(incoming, root / "public/Devansh_JainResume.pdf")
    replace_once(root / "app/experience/page.tsx", 'href="/2025Resume.pdf"',
                 'href="/Devansh_JainResume.pdf"')
    verify_resume(root, state)


def easter_egg_update(root):
    page = root / "app/page.tsx"
    replace_once(page, 'import Interstellar from "./Interstellar"\n', "")
    replace_once(page, "<TypewriterName/><Interstellar />", "<TypewriterName/>")
    css_path = root / "app/globals.css"
    css = css_path.read_text()
    start = css.index("\n.interstellar-overlay {")
    end = css.index("\n@layer base {", start)
    # Fail safely if this region gains unrelated styles before Day 4.
    if hashlib.sha256(css[start:end].encode()).hexdigest() != (
        "66a3ff3d253f34cba06975c8aea4fa82eaeccf52b8fdca0ceed9e8975f9c8f06"
    ):
        raise ValueError("Easter egg styles changed; review before deleting")
    css_path.write_text(css[:start] + css[end:])
    for name in ["app/Interstellar.tsx", "docs/interstellar-assets.md",
                 "public/images/interstellar/gargantua.webp",
                 "public/images/interstellar/endurance.webp"]:
        (root / name).unlink()
    for path in (root / "app").rglob("*"):
        if path.is_file() and path.suffix in {".tsx", ".ts", ".css", ".js", ".jsx"}:
            if re.search(r"interstellar|endurance|gargantua", path.read_text(), re.I):
                raise ValueError(f"Easter egg code remains in {path}")


def apply_day(root, day, state):
    if day == 1:
        student_update(root)
    elif day == 2:
        role_update(root)
    elif day == 3:
        resume_update(root, state)
    elif day == 4:
        easter_egg_update(root)
    else:
        raise ValueError(f"Unknown day: {day}")


def disable_workflow():
    repo = os.environ["GITHUB_REPOSITORY"]
    command("gh", "api", "--method", "PUT", f"repos/{repo}/actions/workflows/{WORKFLOW}/disable")
    print("All four updates are on GitHub. Scheduled workflow disabled.", flush=True)


def run(root=ROOT, clock=None):
    if command("git", "status", "--porcelain", cwd=root, capture=True):
        raise ValueError("Use a clean checkout; existing work will not be changed")
    if command("git", "branch", "--show-current", cwd=root, capture=True) != "main":
        raise ValueError("Scheduled updates must run on main")
    command("git", "pull", "--ff-only", "origin", "main", cwd=root)
    state = load_state(root)
    now = clock() if clock else datetime.now(ZoneInfo(state["timezone"]))
    day = due_day(state, now)
    if len(state["completed"]) == 4:
        disable_workflow()
        return
    if day is None:
        print("No update is due. No website files changed.", flush=True)
        return
    base = command("git", "rev-parse", "HEAD", cwd=root, capture=True)
    command("npm", "ci", "--no-audit", "--no-fund", cwd=root)
    apply_day(root, day, state)
    changed = command("git", "diff", "--name-only", cwd=root, capture=True).splitlines()
    intended_diff = command("git", "diff", "--binary", cwd=root, capture=True)
    if not changed:
        raise ValueError("No website changes to publish")
    command("npm", "run", "build", cwd=root)
    if command("git", "diff", "--binary", cwd=root, capture=True) != intended_diff:
        raise ValueError("The build changed tracked files; review before publishing")
    # Never accidentally publish a second task if a long run crosses midnight.
    finished = clock() if clock else datetime.now(ZoneInfo(state["timezone"]))
    if finished.astimezone(ZoneInfo(state["timezone"])).date() != now.astimezone(ZoneInfo(state["timezone"])).date():
        raise ValueError("The Eastern date changed during the build; retry next day")
    local = now.astimezone(ZoneInfo(state["timezone"]))
    state["completed"].append({
        "day": day, "task": MESSAGES[day], "eastern_date": local.date().isoformat(),
        "validated_at": finished.isoformat(), "base_commit": base,
        "build": "npm run build passed", "files": changed,
        "run_url": os.environ.get("GITHUB_SERVER_URL", "https://github.com") + "/" +
                   os.environ.get("GITHUB_REPOSITORY", "local") + "/actions/runs/" +
                   os.environ.get("GITHUB_RUN_ID", "local"),
    })
    (root / STATE_PATH).write_text(json.dumps(state, indent=2) + "\n")
    # Stage only this task's files and its record; no unrelated generated files.
    command("git", "add", "--", *changed, str(STATE_PATH), cwd=root)
    command("git", "commit", "-m", MESSAGES[day], cwd=root)
    command("git", "push", "origin", "HEAD:main", cwd=root)
    command("git", "fetch", "origin", "main", cwd=root)
    command("git", "merge-base", "--is-ancestor", "HEAD", "origin/main", cwd=root)
    print(f"Day {day} built, committed, pushed, and recorded.", flush=True)
    if day == 4:
        disable_workflow()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "run"])
    args = parser.parse_args()
    if args.action == "status":
        current = load_state(ROOT)
        print(json.dumps({"completed": current["completed"],
                          "first_date": current["first_date"],
                          "scheduled_hour": current["scheduled_hour"],
                          "timezone": current["timezone"],
                          "due_day": due_day(current, datetime.now(ZoneInfo(current["timezone"])))}, indent=2))
    else:
        run()
