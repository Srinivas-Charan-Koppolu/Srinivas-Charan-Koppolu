"""Builds the profile graphics from your public contribution calendar. No dependencies."""
import datetime as dt, os, re, urllib.request

USER = os.environ.get("GH_USER", "Srinivas-Charan-Koppolu")
BG, FG, MUTED, ACC, HOT = "#0d1117", "#e6edf3", "#8b949e", "#00d9ff", "#ff4d6d"
LV = ["#1b222c", "#0b4a63", "#0a7a99", "#08adcf", "#4ee8ff"]
W = 900

def fetch(query="", minimum=300):
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions{query}",
                                 headers={"User-Agent": "profile-card"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    tips = dict(re.findall(r'<tool-tip[^>]*\sfor="([^"]+)"[^>]*>\s*([^<]*)</tool-tip>', html))
    days = []
    for tag in re.findall(r"<td[^>]*data-date[^>]*>", html):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        n = re.match(r"([\d,]+)", tips.get(a["id"], ""))
        days.append((dt.date.fromisoformat(a["data-date"]),
                     int(n[1].replace(",", "")) if n else 0, int(a["data-level"])))
    if len(days) < minimum:  # fail loudly rather than publish an empty graph
        raise SystemExit("Could not read the contribution calendar")
    return sorted(days)

def save(name, h, body, label):
    with open(f"assets/{name}.svg", "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" role="img" aria-label="{label}">'
                f'<style>text{{font-family:Segoe UI,Helvetica,Arial,sans-serif}}</style>'
                f'<rect width="{W}" height="{h}" rx="14" fill="{BG}"/>{body}</svg>')

def text(x, y, s, size=14, fill=FG, anchor="start", weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'

def cells(days):
    first = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)
    for d, n, lv in days:
        col, row = divmod((d - first).days, 7)
        yield col, row, d, n, lv

def hunt(grid):
    """Eat all level-4 squares, then 3, 2, 1, always heading to the nearest one."""
    pos, route, eaten = (0, 0), [(0, 0)], {}
    for level in (4, 3, 2, 1):
        food = {(c, r) for c, r, _, _, lv in grid if lv == level}
        while food:
            goal = min(food, key=lambda f: (abs(f[0] - pos[0]) + abs(f[1] - pos[1]), f))
            while pos != goal:
                c, r = pos
                if c != goal[0]:
                    c += 1 if goal[0] > c else -1
                else:
                    r += 1 if goal[1] > r else -1
                pos = (c, r)
                route.append(pos)
            food.remove(goal)
            eaten[goal] = len(route) - 1
    return route, eaten

def streak():
    days = []
    for year in range(2015, dt.date.today().year + 1):
        days += fetch(f"?from={year}-01-01&to={year}-12-31", 0)
    days = sorted(d for d in days if d[0] <= dt.date.today())
    start = next(i for i, d in enumerate(days) if d[1])
    days = days[start:]
    best, run = (0, None, None), []
    for d, n, _ in days:
        run = run + [d] if n else []
        if len(run) > best[0]:
            best = (len(run), run[0], run[-1])
    cur = []
    for d, n, _ in reversed(days if days[-1][1] else days[:-1]):
        if not n:
            break
        cur.append(d)
    fmt = lambda d: f"{d:%b} {d.day}, {d.year}"
    span = lambda a, b: f"{fmt(a)} - {fmt(b)}"
    cols = [(150, f"{sum(n for _, n, _ in days):,}", "Total contributions", f"{fmt(days[0][0])} - present"),
            (750, str(best[0]), "Longest streak", span(best[1], best[2]))]
    body = "".join(text(x, 85, v, 38, ACC, "middle", 700) + text(x, 125, k, 17, FG, "middle") +
                   text(x, 158, sub, 13, MUTED, "middle") for x, v, k, sub in cols)
    body += '<path d="M300,30 V170 M600,30 V170" stroke="#30506e"/>'
    body += f'<circle cx="450" cy="80" r="50" fill="none" stroke="{ACC}" stroke-width="6"/>'
    body += f'<circle cx="450" cy="30" r="16" fill="{BG}"/>'
    body += f'<path d="M450,14 C462,26 463,32 460,38 C456,46 444,46 440,38 C437,31 442,27 445,24 C446,30 449,31 450,30 C453,26 451,20 450,14Z" fill="{HOT}"/>'
    body += text(450, 93, str(len(cur)), 36, HOT, "middle", 700)
    body += text(450, 158, "Current streak", 17, HOT, "middle", 700)
    body += text(450, 181, span(cur[-1], cur[0]) if cur else "Ready to start a new one", 13, MUTED, "middle")
    save("streak", 200, body, "GitHub streak")

def heatmap(days, snake=False):
    step, x0, y0 = 16, 26, 58
    grid = list(cells(days))
    cols = max(c for c, *_ in grid) + 1
    total = sum(n for _, n, _ in days)
    body = text(x0, 32, "Contribution snake" if snake else f"{total:,} contributions in the last year", 17, weight=600)
    route, eaten = hunt(grid) if snake else ([], {})
    dur = round(max(len(route), 1) * 0.08, 2)
    month = grid[0][2].month
    for c, r, d, n, lv in grid:
        x, y = x0 + c * step, y0 + r * step
        if not snake and r == 0 and d.month != month:
            month = d.month
            body += text(x, 50, d.strftime("%b"), 11, MUTED)
        anim = ""
        if snake and lv:
            t = max(0.001, eaten[(c, r)] / len(route))
            anim = (f'<animate attributeName="fill" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" '
                    f'values="{LV[lv]};{LV[0]}" keyTimes="0;{t:.4f}"/>')
        body += f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{LV[lv]}">{anim}</rect>'
    if snake:
        path = "M" + " L".join(f"{x0 + c * step},{y0 + r * step}" for c, r in route)
        each = dur / len(route)
        for i in range(7, -1, -1):
            body += (f'<rect width="12" height="12" rx="4" fill="{HOT}" opacity="{1 - i * 0.09:.2f}">'
                     f'<animateMotion dur="{dur}s" repeatCount="indefinite" begin="-{dur - i * each:.3f}s" path="{path}"/></rect>')
    save("snake" if snake else "heatmap", 190, body, "Contribution snake" if snake else "Contribution heat map")

def stats(days):
    counts = [n for _, n, _ in days]
    longest = run = 0
    for n in counts:
        run = run + 1 if n else 0
        longest = max(longest, run)
    items = [(f"{sum(counts):,}", "contributions"), (str(sum(map(bool, counts))), "active days"),
             (str(max(counts)), "most in one day"), (str(longest), "day longest streak")]
    body = "".join(text(112 + i * 225, 62, v, 36, HOT if i == 2 else ACC, "middle", 700) +
                   text(112 + i * 225, 90, k, 14, MUTED, "middle") for i, (v, k) in enumerate(items))
    body += text(450, 118, f"Last 12 months · updated {days[-1][0]:%d %b %Y}", 12, MUTED, "middle")
    save("stats", 132, body, "Contribution statistics")

def activity(days):
    weeks = {}
    for c, _, _, n, _ in cells(days):
        weeks[c] = weeks.get(c, 0) + n
    vals = [weeks[k] for k in sorted(weeks)]
    top = max(vals) or 1
    pts = [(30 + i * 840 / (len(vals) - 1), 190 - v / top * 130) for i, v in enumerate(vals)]
    line = " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    body = (text(30, 32, "Weekly activity", 17, weight=600) + text(870, 32, f"best week: {top}", 13, MUTED, "end") +
            f'<path d="M30,190 L{line} L870,190Z" fill="{ACC}" opacity=".15"/>'
            f'<path d="M{line}" fill="none" stroke="{ACC}" stroke-width="2.5" stroke-linejoin="round"/>')
    save("activity", 210, body, "Weekly contribution activity")

def banner():
    body = ('<style>.r{opacity:0;animation:s 12s infinite}@keyframes s{0%,22%{opacity:1}25%,100%{opacity:0}}'
            '.f{opacity:1}@media (prefers-reduced-motion:reduce){.r{animation:none}}</style>')
    body += text(450, 78, "Koppolu Srinivas Charan", 42, FG, "middle", 700)
    for i, s in enumerate(["Software engineer and full stack developer", "Java, Spring Boot and Kafka",
                           "Python, Flask and React", "Building AI-powered applications"]):
        body += f'<g class="r{" f" if i == 0 else ""}" style="animation-delay:{i * 3}s">{text(450, 118, s, 20, ACC, "middle")}</g>'
    body += '<line x1="130" y1="180" x2="770" y2="180" stroke="#30506e" stroke-width="2"/>'
    body += f'<circle r="7" fill="{HOT}"><animateMotion dur="4s" repeatCount="indefinite" path="M130,180 H770"/></circle>'
    for i, n in enumerate(["Client", "API", "Kafka", "Service", "Database"]):
        x = 130 + i * 160
        body += f'<rect x="{x - 56}" y="161" width="112" height="38" rx="9" fill="#132a40" stroke="#4d7ea8"/>' + text(x, 185, n, 14, FG, "middle")
    save("banner", 230, body, "Koppolu Srinivas Charan, software engineer and full stack developer")

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    data = fetch()
    banner(); streak(); heatmap(data); heatmap(data, snake=True); activity(data)
