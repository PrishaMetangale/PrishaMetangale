"""Draw an animated streak card from real GitHub contributions.

Runs daily in a GitHub Action (see .github/workflows/streak.yml):
    python scripts/streak.py --user prishametangale --style matchstick --out assets/streak.svg
Needs GITHUB_TOKEN in the environment (the Action provides it). Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import urllib.request

NAVY, BLUE, PALE, INK, SOFT = "#0B2545", "#1F6FEB", "#CFE2FF", "#FFFFFF", "#8FB3E8"
FONT = "'Segoe UI',Helvetica,Arial,sans-serif"


# ---------- data
def fetch_days(user: str, token: str) -> list[tuple[dt.date, int]]:
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
               weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    weeks = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def stats(days: list[tuple[dt.date, int]]) -> dict:
    counts = [c for _, c in days]
    cur = 0
    i = len(counts) - 1
    if counts and counts[-1] == 0:   # today not committed yet: the streak is still alive from yesterday
        i -= 1
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    best = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        best = max(best, run)
    return {"current": cur, "longest": best, "total": sum(counts), "last14": counts[-14:]}


# ---------- shared frame
def frame(inner: str, s: dict, title: str, extra_css: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="240" viewBox="0 0 900 240">
<style>
 .big{{font:700 54px {FONT};fill:{INK}}} .lab{{font:600 12px {FONT};fill:{SOFT};letter-spacing:1.5px}}
 .num{{font:700 22px {FONT};fill:{INK}}} .ttl{{font:600 15px {FONT};fill:{PALE}}}
 {extra_css}
</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{NAVY}"/><stop offset="1" stop-color="#123E7C"/></linearGradient></defs>
<rect width="900" height="240" rx="18" fill="url(#bg)"/>
{inner}
<g transform="translate(560,62)">
  <text class="ttl" x="0" y="0">{title}</text>
  <text class="big" x="0" y="66">{s['current']}</text>
  <text class="lab" x="{8 + 32 * len(str(s['current']))}" y="64">DAY STREAK</text>
  <text class="num" x="0" y="122">{s['longest']}</text><text class="lab" x="0" y="142">LONGEST</text>
  <text class="num" x="140" y="122">{s['total']:,}</text><text class="lab" x="140" y="142">THIS YEAR</text>
</g>
</svg>"""


# ---------- red rocket: climbs one notch per streak day (30 days = orbit)
def rocket(s: dict) -> str:
    h = min(s["current"], 30) / 30
    y = 190 - h * 140
    stars = "".join(f'<circle cx="{x}" cy="{yy}" r="{r}" fill="#fff" class="tw" style="animation-delay:{d}s"/>'
                    for x, yy, r, d in [(60, 40, 1.5, 0), (130, 80, 1, .7), (420, 50, 1.6, 1.2), (480, 120, 1, .3),
                                        (90, 150, 1.2, 1.6), (380, 170, 1, .9), (250, 30, 1.3, .5), (470, 200, 1, 1.9)])
    ticks = "".join(f'<line x1="300" x2="{312 if k % 2 == 0 else 306}" y1="{190 - k * 140 / 6:.0f}" y2="{190 - k * 140 / 6:.0f}" stroke="{SOFT}" stroke-width="1.5"/>'
                    f'<text x="318" y="{194 - k * 140 / 6:.0f}" font-size="10" fill="{SOFT}" font-family="Arial">{k * 5}d</text>' for k in range(7))
    inner = f"""{stars}
<line x1="300" y1="50" x2="300" y2="190" stroke="{SOFT}" stroke-width="1.5" stroke-dasharray="2 4"/>{ticks}
<text x="318" y="40" font-size="10" fill="{PALE}" font-family="Arial" font-weight="700">ORBIT</text>
<g transform="translate(200,{y:.0f})"><g class="bob">
  <path class="fl" d="M-9 34 Q0 70 9 34 Z" fill="#FFB703"/><path class="fl2" d="M-5 34 Q0 56 5 34 Z" fill="#fff3b0"/>
  <path d="M-14 22 L-26 38 L-12 34 Z" fill="#B5121B"/><path d="M14 22 L26 38 L12 34 Z" fill="#B5121B"/>
  <path d="M0 -40 C18 -22 16 10 13 34 L-13 34 C-16 10 -18 -22 0 -40 Z" fill="#E5383B"/>
  <path d="M0 -40 C7 -33 10 -26 11 -20 L-11 -20 C-10 -26 -7 -33 0 -40 Z" fill="#B5121B"/>
  <circle cx="0" cy="-4" r="7" fill="#EAF2FF" stroke="#B5121B" stroke-width="3"/>
</g></g>"""
    css = """.tw{animation:tw 2.4s ease-in-out infinite}@keyframes tw{50%{opacity:.15}}
 .bob{animation:bob 1.6s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-4px)}}
 .fl{animation:fl .18s ease-in-out infinite alternate;transform-origin:0 34px}.fl2{animation:fl .14s ease-in-out infinite alternate;transform-origin:0 34px}
 @keyframes fl{from{transform:scaleY(.75)}to{transform:scaleY(1.15)}}"""
    return frame(inner, s, "🚀  Streak altitude", css)


# ---------- silver disco ball: one sparkling tile per streak day
def disco(s: dict) -> str:
    cx, cy, r = 250, 128, 78
    rnd = random.Random(7)
    tiles, lit = [], min(s["current"], 60)
    cells = []
    for row in range(-7, 8):
        yy = cy + row * 10.5
        half = math.sqrt(max(r * r - (yy - cy) ** 2, 0))
        n = int(half * 2 / 10.5)
        for k in range(n):
            xx = cx - half + 5 + k * 10.5
            cells.append((xx, yy))
    order = list(range(len(cells)))
    rnd.shuffle(order)
    lit_set = set(order[:lit])
    for i, (xx, yy) in enumerate(cells):
        shade = 175 + int(60 * (1 - abs(xx - cx + 25) / r))
        shade = max(120, min(shade, 235))
        base = f"rgb({shade},{shade},{shade + 8 if shade < 247 else 255})"
        if i in lit_set:
            tiles.append(f'<rect x="{xx - 4.6:.1f}" y="{yy - 4.6:.1f}" width="9.2" height="9.2" rx="1" fill="#fff" class="sp" style="animation-delay:{rnd.random() * 2:.2f}s"/>')
        else:
            tiles.append(f'<rect x="{xx - 4.6:.1f}" y="{yy - 4.6:.1f}" width="9.2" height="9.2" rx="1" fill="{base}"/>')
    beams = "".join(f'<polygon points="{cx},{cy} {cx + 300 * math.cos(a):.0f},{cy + 300 * math.sin(a):.0f} {cx + 300 * math.cos(a + .06):.0f},{cy + 300 * math.sin(a + .06):.0f}" fill="#9EC5FF" opacity=".10"/>'
                    for a in [i * 2 * math.pi / 9 for i in range(9)])
    inner = f"""<clipPath id="card"><rect width="900" height="240" rx="18"/></clipPath>
<g clip-path="url(#card)"><g class="spin" style="transform-origin:{cx}px {cy}px">{beams}</g></g>
<line x1="{cx}" y1="0" x2="{cx}" y2="{cy - r}" stroke="{SOFT}" stroke-width="2"/>
<clipPath id="ball"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
<circle cx="{cx}" cy="{cy}" r="{r + 2}" fill="#5f6b7a"/>
<g clip-path="url(#ball)">{''.join(tiles)}<ellipse cx="{cx - 28}" cy="{cy - 30}" rx="30" ry="20" fill="#fff" opacity=".35"/></g>
<text x="{cx}" y="228" text-anchor="middle" font-size="11" fill="{SOFT}" font-family="Arial">one sparkling tile per streak day</text>"""
    css = """.sp{animation:sp 1.8s ease-in-out infinite}@keyframes sp{0%,100%{fill:#ffffff}50%{fill:#8EC5FF}}
 .spin{animation:spin 24s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}"""
    return frame(inner, s, "🪩  Streak disco", css)


# ---------- matchsticks: last 14 days, lit = committed
def matchstick(s: dict) -> str:
    parts = []
    days = s["last14"]
    for i, c in enumerate(days):
        x = 48 + i * 33
        lit = c > 0
        today = i == len(days) - 1
        parts.append(f'<rect x="{x - 3}" y="96" width="6" height="96" rx="2" fill="#E9C46A"/>')
        parts.append(f'<ellipse cx="{x}" cy="92" rx="6.5" ry="9" fill="{"#C0392B" if not lit else "#3b2a22"}"/>')
        if lit:
            d = (i * 0.13) % 1
            parts.append(f'<g class="fl" style="animation-delay:{d:.2f}s;transform-origin:{x}px 86px">'
                         f'<path d="M{x} 50 C{x + 12} 66 {x + 9} 84 {x} 88 C{x - 9} 84 {x - 12} 66 {x} 50 Z" fill="#FF8C1A"/>'
                         f'<path d="M{x} 64 C{x + 6} 72 {x + 5} 83 {x} 86 C{x - 5} 83 {x - 6} 72 {x} 64 Z" fill="#FFE08A"/></g>')
        if today:
            parts.append(f'<text x="{x}" y="212" text-anchor="middle" font-size="10" fill="{PALE}" font-family="Arial" font-weight="700">TODAY</text>')
    inner = "".join(parts) + f'<text x="48" y="212" font-size="10" fill="{SOFT}" font-family="Arial">14 DAYS AGO</text>'
    css = """.fl{animation:fl .5s ease-in-out infinite alternate}@keyframes fl{from{transform:scale(.92) skewX(-3deg)}to{transform:scale(1.06) skewX(3deg)}}"""
    return frame(inner, s, "🔥  Keep the matches lit", css)


STYLES = {"rocket": rocket, "disco": disco, "matchstick": matchstick}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="PrishaMetangale")
    ap.add_argument("--style", choices=STYLES, default="matchstick")
    ap.add_argument("--out", default="assets/streak.svg")
    ap.add_argument("--sample", action="store_true", help="use made-up days, for previews only")
    a = ap.parse_args()
    if a.sample:
        today = dt.date.today()
        pattern = [1, 0, 2, 3, 0, 1, 4, 2, 1, 3, 2, 1, 5, 2]
        days = [(today - dt.timedelta(days=13 - i), c) for i, c in enumerate(pattern)]
        days = [(today - dt.timedelta(days=400), 0)] * 0 + days
        s = stats(days)
        s.update(longest=21, total=248)
    else:
        s = stats(fetch_days(a.user, os.environ["GITHUB_TOKEN"]))
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(STYLES[a.style](s))


if __name__ == "__main__":
    main()
