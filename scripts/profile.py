"""Builds the profile graphics from your public contribution calendar. No dependencies."""
import datetime as dt, os, re, urllib.request

USER = os.environ.get("GH_USER", "Srinivas-Charan-Koppolu")
BG, FG, MUTED, ACC, HOT = "#0d1117", "#e6edf3", "#8b949e", "#00d9ff", "#ff4d6d"
LV = ["#1b222c", "#0b4a63", "#0a7a99", "#08adcf", "#4ee8ff"]
W = 900

def fetch():
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                 headers={"User-Agent": "profile-card"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    tips = dict(re.findall(r'<tool-tip[^>]*\sfor="([^"]+)"[^>]*>\s*([^<]*)</tool-tip>', html))
    days = []
    for tag in re.findall(r"<td[^>]*data-date[^>]*>", html):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        n = re.match(r"([\d,]+)", tips.get(a["id"], ""))
        days.append((dt.date.fromisoformat(a["data-date"]),
                     int(n[1].replace(",", "")) if n else 0, int(a["data-level"])))
    if len(days) < 300:  # fail loudly rather than publish an empty graph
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

def heatmap(days, snake=False):
    step, x0, y0 = 16, 26, 58
    grid = list(cells(days))
    cols = max(c for c, *_ in grid) + 1
    total = sum(n for _, n, _ in days)
    body = text(x0, 32, "Contribution snake" if snake else f"{total:,} contributions in the last year", 17, weight=600)
    order = [(c, r) for c in range(cols) for r in (range(7) if c % 2 == 0 else range(6, -1, -1))]
    index = {p: i for i, p in enumerate(order)}
    dur = 45
    month = grid[0][2].month
    for c, r, d, n, lv in grid:
        x, y = x0 + c * step, y0 + r * step
        if not snake and r == 0 and d.month != month:
            month = d.month
            body += text(x, 50, d.strftime("%b"), 11, MUTED)
        anim = ""
        if snake and lv:
            t = max(0.001, index[(c, r)] / len(order))
            anim = (f'<animate attributeName="fill" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" '
                    f'values="{LV[lv]};{LV[0]}" keyTimes="0;{t:.4f}"/>')
        body += f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{LV[lv]}">{anim}</rect>'
    if snake:
        path = "M" + " L".join(f"{x0 + c * step},{y0 + r * step}" for c, r in order)
        each = dur / len(order)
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
    banner(); stats(data); heatmap(data); heatmap(data, snake=True); activity(data)
