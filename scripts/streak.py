"""Draws assets/streak.svg from GitHub's own contribution data."""
import json
import os
import urllib.request
from datetime import date, datetime, timezone

USER = "symNistaken"
LEVELS = {
    "NONE": "#1f2937",
    "FIRST_QUARTILE": "#4c3d87",
    "SECOND_QUARTILE": "#6d57c0",
    "THIRD_QUARTILE": "#8f78e8",
    "FOURTH_QUARTILE": "#c4b5fd",
}


def query(text):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": text}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    return result["data"]["user"]


def calendar(arguments=""):
    data = query(
        f'{{user(login:"{USER}"){{contributionsCollection{arguments}{{contributionCalendar{{'
        "weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"
    )
    return data["contributionsCollection"]["contributionCalendar"]["weeks"]


def streaks(counts):
    """counts: one number per day, oldest first, ending today."""
    longest = run = 0
    for count in counts:
        run = run + 1 if count else 0
        longest = max(longest, run)
    # A day without contributions yet does not end the streak.
    if counts and not counts[-1]:
        run = 0
        for count in reversed(counts[:-1]):
            if not count:
                break
            run += 1
    return run, longest


def draw(weeks, total, current, longest):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="190" viewBox="0 0 760 190" role="img" '
        f'aria-label="{total} contributions, current streak {current} days, longest streak {longest} days">',
        '<rect width="760" height="190" rx="12" fill="#111827"/>',
        '<g font-family="Arial, sans-serif" text-anchor="middle">',
    ]
    stats = [(140, f"{total:,}", "Total contributions"), (380, current, "Current streak (days)"), (620, longest, "Longest streak (days)")]
    for x, value, label in stats:
        parts.append(f'<text x="{x}" y="38" font-size="24" font-weight="700" fill="#c4b5fd">{value}</text>')
        parts.append(f'<text x="{x}" y="59" font-size="14" fill="#9ca3af">{label}</text>')
    parts.append("</g>")
    left = (760 - len(weeks) * 13 + 3) / 2
    for column, week in enumerate(weeks):
        for day in week["contributionDays"]:
            x, y = left + column * 13, 82 + day["weekday"] * 13
            parts.append(f'<rect x="{x:g}" y="{y}" width="10" height="10" rx="2" fill="{LEVELS[day["contributionLevel"]]}"/>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    first_year = int(query(f'{{user(login:"{USER}"){{createdAt}}}}')["createdAt"][:4])
    today = datetime.now(timezone.utc).date()
    days = {}
    for year in range(first_year, today.year + 1):
        for week in calendar(f'(from:"{year}-01-01T00:00:00Z",to:"{year}-12-31T23:59:59Z")'):
            for day in week["contributionDays"]:
                if date.fromisoformat(day["date"]) <= today:
                    days[day["date"]] = day["contributionCount"]
    counts = [days[key] for key in sorted(days)]
    with open("assets/streak.svg", "w", encoding="utf-8", newline="\n") as file:
        file.write(draw(calendar(), sum(counts), *streaks(counts)))


if __name__ == "__main__":
    main()
