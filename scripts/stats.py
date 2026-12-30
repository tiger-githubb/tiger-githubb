"""Draws the profile activity card (light and dark) from the GitHub API."""
import datetime as dt
import json
import os
import subprocess

LOGIN = os.environ.get("PROFILE_LOGIN", "tiger-githubb")
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def fetch():
    out = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"login={LOGIN}"],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def streaks(counts):
    longest = run = 0
    for n in counts:
        run = run + 1 if n else 0
        longest = max(longest, run)
    # Today may still be empty: the streak only breaks once the day is over.
    past = counts[:-1] if counts and not counts[-1] else counts
    current = 0
    for n in reversed(past):
        if not n:
            break
        current += 1
    return current, longest


def days(n):
    return f"{n} day" if n == 1 else f"{n} days"


def draw(weeks, stats, ink, muted, line, bar):
    width, height, base, top = 840, 232, 200, 104
    label = ", ".join(f"{b}: {a}" for a, b in stats)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
         f'viewBox="0 0 {width} {height}" role="img" aria-label="{label}" font-family="{FONT}">']
    for x, (value, name) in zip((0, 260, 460, 680), stats):
        s.append(f'<text x="{x}" y="38" font-size="34" font-weight="600" letter-spacing="-1" fill="{ink}">{value}</text>'
                 f'<text x="{x}" y="62" font-size="13" fill="{muted}">{name}</text>')
    totals = [sum(d["contributionCount"] for d in w) for w in weeks]
    peak, step = max(totals), width / len(totals)
    bw, last_month, last_x = step - 5, None, -99
    for i, n in enumerate(totals):
        x = i * step
        h = max(2, n / max(peak, 1) * (base - top))
        r = min(3, h / 2)
        s.append(f'<path fill="{bar}" d="M{x:.1f} {base}v{-(h - r):.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}h{bw - 2 * r:.1f}'
                 f'q{r:.1f} 0 {r:.1f} {r:.1f}v{h - r:.1f}z"/>')
        if n == peak and peak and i == totals.index(peak):
            cx = min(max(x + bw / 2, 40), width - 40)
            s.append(f'<text x="{cx:.1f}" y="{top - 8}" font-size="12" text-anchor="middle" fill="{muted}">{n} in a week</text>')
        day = dt.date.fromisoformat(weeks[i][0]["date"])
        if day.month != last_month and i and x - last_x > 45 and x < width - 24:
            s.append(f'<text x="{x:.1f}" y="222" font-size="12" fill="{muted}">{day:%b}</text>')
            last_x = x
        last_month = day.month
    s.append(f'<path d="M0 {base + .5}H{width}" stroke="{line}"/></svg>\n')
    return "".join(s)


def main():
    cal = fetch()
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    counts = [d["contributionCount"] for w in weeks for d in w]
    current, longest = streaks(counts)
    stats = [(f'{cal["totalContributions"]:,}', "contributions in the last year"),
             (days(current), "current streak"),
             (days(longest), "best streak in a year"),
             (str(sum(n > 0 for n in counts)), "active days")]
    os.makedirs("assets", exist_ok=True)
    for mode, colors in {"light": ("#1f2328", "#59636e", "#d1d9e0", "#e8541a"),
                         "dark": ("#f0f6fc", "#9198a1", "#3d444d", "#f2652b")}.items():
        with open(f"assets/stats-{mode}.svg", "w") as f:
            f.write(draw(weeks, stats, *colors))
    print(stats, "last days:", counts[-10:])


if __name__ == "__main__":
    main()
