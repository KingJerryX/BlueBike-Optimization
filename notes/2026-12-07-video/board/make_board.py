"""Options board for Jerry's slides 5 and 6 (deck style pinned: white, Arial, red titles, maroon, MIT footer).
Writes board.html next to this file from shell.html (desidex board shell)."""
from pathlib import Path

HERE = Path(__file__).parent
# Porter Square Station (19 docks), weekday stochastic curve at 3 a.m., official run (data/model_inputs.pkl)
PORTER = [17.86, 17.01, 16.22, 15.49, 14.83, 14.24, 13.72, 13.29, 12.94, 12.68, 12.52, 12.45, 12.49, 12.63,
          12.88, 13.25, 13.75, 14.36, 15.09, 15.94]


def curve(w=420, h=230, zones=False, labels=True, axis=True):
    l, r, t, b = 34, 10, 14, 34
    x = lambda s: l + (w - l - r) * s / 19
    y = lambda v: t + (h - t - b) * (18.5 - v) / (18.5 - 12)
    pts = " ".join(f"{x(s):.1f},{y(v):.1f}" for s, v in enumerate(PORTER))
    g = []
    if zones:
        g.append(f'<rect x="{x(0)}" y="{t}" width="{x(6)-x(0):.1f}" height="{h-t-b}" fill="#F8E8EA"/>')
        g.append(f'<rect x="{x(16):.1f}" y="{t}" width="{x(19)-x(16):.1f}" height="{h-t-b}" fill="#EFEFEF"/>')
    if axis:
        g.append(f'<line x1="{l}" y1="{h-b}" x2="{w-r}" y2="{h-b}" stroke="#BFBFBF"/>')
        for s in (0, 5, 10, 15, 19):
            g.append(f'<text x="{x(s):.1f}" y="{h-b+14}" font-size="10" fill="#666" text-anchor="middle">{s}</text>')
        for v in (12, 14, 16, 18):
            g.append(f'<text x="{l-6}" y="{y(v)+3:.1f}" font-size="10" fill="#666" text-anchor="end">{v}</text>')
        g.append(f'<text x="{(l+w-r)/2}" y="{h-4}" font-size="10.5" fill="#666" text-anchor="middle">bikes at 3 a.m.</text>')
    g.append(f'<polyline points="{pts}" fill="none" stroke="#7A7A7A" stroke-width="2.4"/>')
    g.append(f'<circle cx="{x(11):.1f}" cy="{y(12.45):.1f}" r="5.5" fill="#A31F34"/>')
    if labels:
        g.append(f'<text x="{x(11):.1f}" y="{y(12.45)+20:.1f}" font-size="11" fill="#A31F34" text-anchor="middle" font-weight="700">fewest: 11 bikes</text>')
        g.append(f'<text x="{x(0.4):.1f}" y="{y(18.1):.1f}" font-size="11" fill="#222">too few: rentals fail</text>')
        g.append(f'<text x="{x(18.8):.1f}" y="{y(18.1):.1f}" font-size="11" fill="#222" text-anchor="end">too many: returns fail</text>')
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;display:block">{"".join(g)}</svg>'


def chain(w=520, h=120):
    xs = [40, 120, 200, 300, 380, 460]
    names = ["0", "1", "2", "…", "18", "19"]
    g = []
    for i in range(5):
        if names[i] == "…" or names[i + 1] == "…":
            continue
        a, c = xs[i] + 22, xs[i + 1] - 22
        g.append(f'<path d="M{a},48 Q{(a+c)/2},30 {c},48" fill="none" stroke="#A31F34" stroke-width="1.6" marker-end="url(#ar)"/>')
        g.append(f'<path d="M{c},72 Q{(a+c)/2},90 {a},72" fill="none" stroke="#7A7A7A" stroke-width="1.6" marker-end="url(#ag)"/>')
    for xx, n in zip(xs, names):
        if n == "…":
            g.append(f'<text x="{xx}" y="66" font-size="22" fill="#666" text-anchor="middle">…</text>')
        else:
            fill = "#F8E8EA" if n in ("0", "19") else "#F3F3F3"
            g.append(f'<circle cx="{xx}" cy="60" r="21" fill="{fill}"/><text x="{xx}" y="66" font-size="16" font-weight="700" fill="#222" text-anchor="middle">{n}</text>')
    g.append('<text x="160" y="20" font-size="11" fill="#A31F34" text-anchor="middle">drop-off: +1 bike</text>')
    g.append('<text x="160" y="112" font-size="11" fill="#555" text-anchor="middle">pickup: −1 bike</text>')
    defs = ('<defs><marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0L10,5L0,10z" fill="#A31F34"/></marker>'
            '<marker id="ag" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0L10,5L0,10z" fill="#7A7A7A"/></marker></defs>')
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;display:block">{defs}{"".join(g)}</svg>'


BASE = """<template id="base"><style>
:root{--red:#FF1423;--maroon:#A31F34;--ink:#222;--dim:#666;--card:#F3F3F3;--pink:#F8E8EA;--rule:#DDDDDD}
body{margin:0;background:#d6d6d6;font-family:Arial,Helvetica,sans-serif;color:var(--ink);display:flex;gap:1.6vw;align-items:center;justify-content:center;min-height:100vh;padding:0 1.4vw;box-sizing:border-box}
*{box-sizing:border-box}
.slide{position:relative;flex:1;aspect-ratio:16/9;background:#fff;container-type:inline-size;overflow:hidden}
.in{position:absolute;inset:0;padding:3.6cqw 4.4cqw 6cqw}
h2{margin:0;color:var(--red);font-size:2.6cqw;font-weight:700;line-height:1.2}
.ul{width:12cqw;height:.16cqw;background:#F4A3AA;margin-top:1.6cqw}
p,li{font-size:1.75cqw;line-height:1.4;margin:0}
b{font-weight:700}
.foot{position:absolute;left:4.4cqw;right:4.4cqw;bottom:2.4cqw;font-size:.95cqw;display:flex;justify-content:space-between;align-items:baseline}
.foot span:last-child{color:#999}
.cap{font-size:1.25cqw;color:var(--dim)}
.m{color:var(--maroon)}
</style></template>
"""

F5 = '<div class="foot"><span>Massachusetts Institute of Technology</span><span>Source: rebalance.py (birth-death chain, Van Loan 1978); Porter Square, weekday curve</span></div>'
F6 = '<div class="foot"><span>Massachusetts Institute of Technology</span><span>Source: rebalance.py simulate</span></div>'
T5 = "Failure curves: what each bike is worth"
T6 = "The simulator: every plan faces the same 103,445 real riders"
STEPS = [("Set levels", "every station's bikes at 3 a.m."), ("Replay trips", "103,445 trips, Oct 18 to 31, in time order"),
         ("No bike", "failed rental; the trip is cancelled"), ("No free dock", "failed return; ride to the nearest free dock"),
         ("Score", "failures per day")]
HAND = ('<p><b>Laura:</b> starting levels, scored by failures per day.</p>'
        '<p><b>Sarah:</b> truck plans, replayed in half-hour steps and scored by bikes off target.</p>')


def slides(s5, s6, css=""):
    return (f"<style>{css}</style><div class='slide'><div class='in'>{s5}</div>{F5}</div>"
            f"<div class='slide'><div class='in'>{s6}</div>{F6}</div>")


OPTS = []
def opt(name, note, s5, s6, css=""):
    OPTS.append(f'<template class="opt" data-name="{name}" data-note="{note}">{slides(s5, s6, css)}</template>')


# 1 Trimmed: today's layout, cut to what the script says
cards = "".join(f'<div class="c{" pk" if i in (2, 3) else ""}"><div class="h">{i+1}&nbsp; {a}</div><div>{b}</div></div>'
                for i, (a, b) in enumerate(STEPS))
opt("Trimmed", "Today's layout with only what you say out loud. The safe pick; least change before recording.",
    f'<h2>{T5}</h2><div class="two"><div class="txt"><p><b>F(s):</b> expected failed rentals + returns for the day, if the station starts with s bikes.</p>'
    '<p><b>Each hour:</b> a birth-death chain, solved exactly.</p><p><b>Across days:</b> one curve per training day, averaged.</p></div>'
    f'<div><div class="cap">Porter Square (19 docks), weekdays</div>{curve()}</div></div>',
    f'<h2>{T6}</h2><div class="cards">{cards}</div><div class="hand">{HAND}</div>',
    ".two{display:grid;grid-template-columns:1fr 1.05fr;gap:4cqw;margin-top:4cqw;align-items:center}.txt p{margin-bottom:1.8cqw}"
    ".cards{display:grid;grid-template-columns:repeat(5,1fr);gap:1.4cqw;margin-top:4cqw}.c{background:var(--card);border-radius:1.2cqw;padding:1.6cqw;min-height:13cqw;font-size:1.55cqw;line-height:1.35}"
    ".c.pk{background:var(--pink)}.c .h{color:var(--maroon);font-weight:700;font-size:1.75cqw;margin-bottom:1cqw}.hand{margin-top:4cqw}.hand p{margin-bottom:1cqw}")

# 2 One curve: the chart is the slide
tl = "".join(f'<div class="st"><div class="dot"></div><div class="h">{a}</div><div class="d">{b}</div></div>' for a, b in STEPS)
opt("One curve", "Slide 5 is the chart, with zones shaded. Slide 6 is a timeline. Very few words; you carry the explanation.",
    f'<h2>{T5}</h2><p class="sub">Expected failed rentals + returns for the day, by bikes at 3 a.m.</p><div class="big">{curve(560, 250, zones=True)}</div>',
    f'<h2>{T6}</h2><div class="tl">{tl}</div><div class="hand">{HAND}</div>',
    ".sub{color:var(--dim);margin-top:1cqw}.big{width:62cqw;margin:2.5cqw auto 0}"
    ".tl{display:grid;grid-template-columns:repeat(5,1fr);margin-top:6cqw;position:relative}.tl:before{content:'';position:absolute;left:10%;right:10%;top:1cqw;height:.25cqw;background:#D9D9D9}"
    ".st{text-align:center;padding:0 1cqw;position:relative}.dot{width:2.2cqw;height:2.2cqw;border-radius:50%;background:var(--maroon);margin:0 auto 1.4cqw}"
    ".st .h{font-weight:700;font-size:1.8cqw;margin-bottom:.6cqw}.st .d{font-size:1.5cqw;color:var(--dim);line-height:1.35}.hand{margin-top:6cqw;border-top:.12cqw solid var(--rule);padding-top:2cqw}.hand p{margin-bottom:.8cqw}")

# 3 The chain: show the model, no data chart
opt("The chain", "Slide 5 draws the birth-death chain instead of a station's curve. Explains the method; no station to argue about.",
    f'<h2>{T5}</h2><div class="dia">{chain()}</div><div class="three"><p><b>Each hour</b><br>riders arrive at random; we solve the chain exactly.</p>'
    '<p><b>Ends of the chain</b><br>a pickup at 0 or a drop-off at 19 is a failure.</p><p><b>F(s)</b><br>expected failures for the day from s bikes, averaged over training days.</p></div>',
    '<h2>' + T6 + '</h2><div class="rules"><div class="r"><div class="k">No bike</div><div>failed rental; the trip is cancelled</div></div>'
    '<div class="r"><div class="k">No free dock</div><div>failed return; the rider rides to the nearest free dock</div></div></div>'
    '<p class="lead">Set each station at 3 a.m., replay 103,445 trips from Oct 18 to 31 in time order, count failures per day.</p><div class="hand">' + HAND + '</div>',
    ".dia{width:62cqw;margin:2.5cqw auto 0}.three{display:grid;grid-template-columns:repeat(3,1fr);gap:3cqw;margin-top:2.5cqw}.three p{font-size:1.6cqw}"
    ".rules{display:grid;grid-template-columns:1fr 1fr;gap:2cqw;margin-top:4cqw}.r{background:var(--pink);border-radius:1.2cqw;padding:2cqw}.r .k{font-weight:700;color:var(--maroon);font-size:2.2cqw;margin-bottom:.8cqw}.r div:last-child{font-size:1.7cqw}"
    ".lead{margin-top:3cqw}.hand{margin-top:2.5cqw}.hand p{font-size:1.55cqw;color:var(--dim)}")

# 4 Recipe: three panels, input to output
pan = lambda items: "".join(f'<div class="pn"><div class="n">{i+1}</div><div class="h">{a}</div><div class="v">{v}</div><div class="d">{d}</div></div>' + ('<div class="ar">→</div>' if i < len(items) - 1 else '') for i, (a, v, d) in enumerate(items))
opt("Recipe", "Both slides read left to right as input, method, output. Matches the Approach slide's step logic.",
    f'<h2>{T5}</h2><div class="row">' + pan([("Hourly counts", '<div class="bigt">per hour</div>', "pickups and drop-offs, per station, per training day"),
                                          ("Birth-death chain", chain(520, 120), "each hour solved exactly"),
                                          ("Failure curve", curve(420, 230, labels=False), "averaged over training days")]) + '</div>',
    f'<h2>{T6}</h2><div class="row">' + pan([("Set levels", '<div class="bigt">3 a.m.</div>', "every station's bikes"),
                                          ("Replay", '<div class="bigt">103,445</div>', "trips, Oct 18 to 31, in time order"),
                                          ("Score", '<div class="bigt">per day</div>', "no bike = failed rental; no dock = failed return")]) + f'</div><div class="hand">{HAND}</div>',
    ".row{display:flex;align-items:stretch;gap:1.2cqw;margin-top:4cqw}.pn{flex:1;background:var(--card);border-radius:1.2cqw;padding:1.8cqw;display:flex;flex-direction:column}"
    ".ar{align-self:center;font-size:3cqw;color:#BBB}.n{color:var(--maroon);font-weight:700;font-size:2.4cqw}.pn .h{font-weight:700;font-size:1.8cqw;margin:.4cqw 0 1cqw}"
    ".v{flex:1;display:flex;align-items:center}.bigt{font-size:3.6cqw;font-weight:700;color:var(--maroon)}.d{font-size:1.4cqw;color:var(--dim);margin-top:1cqw}.hand{margin-top:3cqw}.hand p{margin-bottom:.8cqw}")

# 5 Headline number
opt("Headline number", "One huge figure per slide: F(s) and 103,445. Bold, very little to read.",
    f'<h2>{T5}</h2><div class="hl"><div><div class="huge">F(s)</div><p>expected failed rentals + returns for the day, if a station starts with s bikes</p>'
    '<p class="sm">Each hour a birth-death chain, solved exactly. One curve per training day, averaged.</p></div><div>' + curve() + '</div></div>',
    f'<h2>{T6}</h2><div class="hl"><div><div class="huge">103,445</div><p>real trips, Oct 18 to 31, replayed in time order from the 3 a.m. levels</p></div>'
    '<div class="rl"><p><b>No bike:</b> failed rental, trip cancelled</p><p><b>No free dock:</b> failed return, rider goes to the nearest free dock</p><p><b>Score:</b> failures per day</p></div></div>'
    f'<div class="hand">{HAND}</div>',
    ".hl{display:grid;grid-template-columns:1fr 1fr;gap:4cqw;margin-top:3cqw;align-items:center}.huge{font-size:9cqw;font-weight:700;color:var(--maroon);line-height:1}"
    ".hl p{margin-top:1.4cqw}.sm{font-size:1.45cqw;color:var(--dim)}.rl p{border-left:.4cqw solid var(--pink);padding-left:1.4cqw;margin-bottom:1.6cqw}.hand{margin-top:2.5cqw;border-top:.12cqw solid var(--rule);padding-top:1.6cqw}.hand p{font-size:1.5cqw;margin-bottom:.5cqw}")

# 6 Maroon band
opt("Maroon band", "A maroon left band like the section slides, white right side. The boldest; it changes the slide frame.",
    '<div class="band"><h2>Failure curves</h2><p>What each bike is worth at each station</p></div><div class="rt"><p><b>F(s):</b> expected failed rentals + returns for the day from s bikes.</p>'
    '<p>Each hour a birth-death chain, solved exactly; one curve per training day, averaged.</p>' + curve(420, 210) + '</div>',
    '<div class="band"><h2>The simulator</h2><p>Every plan faces the same 103,445 real riders</p></div><div class="rt"><ol>' + "".join(f"<li><b>{a}:</b> {b}</li>" for a, b in STEPS) + f'</ol><div class="hand">{HAND}</div></div>',
    ".in{padding:0}.band{position:absolute;left:0;top:0;bottom:0;width:32cqw;background:#74001A;color:#fff;padding:4cqw 3cqw}.band h2{color:#fff;font-size:3.4cqw}.band p{color:#FF8A94;font-size:2cqw;margin-top:1.2cqw;font-weight:700}"
    ".rt{position:absolute;left:36cqw;right:4cqw;top:4cqw}.rt p{margin-bottom:1.2cqw;font-size:1.65cqw}ol{margin:0;padding-left:2.4cqw}ol li{margin-bottom:1.1cqw;font-size:1.65cqw}ol li::marker{color:var(--maroon);font-weight:700}"
    ".hand{margin-top:2cqw}.hand p{font-size:1.45cqw;color:var(--dim)}.foot{left:36cqw}.foot span:first-child{display:none}")

# 7 Ledger: rules instead of cards
led = lambda rows: "".join(f'<div class="lr"><div class="k">{a}</div><div>{b}</div></div>' for a, b in rows)
opt("Ledger", "No grey cards: thin rules and a two-column list. Calm and editorial; looks different from the teammates' cards.",
    f'<h2>{T5}</h2><div class="ul"></div><div class="two"><div>' + led([("What it is", "expected failed rentals + returns for the day, from s bikes"), ("How", "each hour a birth-death chain, solved exactly"), ("Across days", "one curve per training day, averaged")]) + f'</div><div>{curve()}</div></div>',
    f'<h2>{T6}</h2><div class="ul"></div>' + led(STEPS) + f'<div class="hand">{HAND}</div>',
    ".two{display:grid;grid-template-columns:1fr 1fr;gap:4cqw;align-items:center}.lr{display:grid;grid-template-columns:16cqw 1fr;gap:2cqw;border-bottom:.12cqw solid var(--rule);padding:1.3cqw 0;font-size:1.7cqw}"
    ".lr .k{font-weight:700;color:var(--maroon)}.ul{margin-bottom:1.6cqw}.hand{margin-top:2.4cqw}.hand p{font-size:1.5cqw;margin-bottom:.5cqw}")

# 8 Claim titles
opt("Claim titles", "Titles say the point (Laura and Sarah's style). Chart with zones; cards as today. Rewrites both titles.",
    '<h2>Too few bikes or too many: both fail riders</h2><div class="two"><div class="txt"><p>A failure curve gives the expected failed rentals + returns for the day, for every starting count s.</p>'
    '<p class="sm">Each hour a birth-death chain, solved exactly. One curve per training day, averaged.</p></div><div>' + curve(420, 230, zones=True) + '</div></div>',
    f'<h2>Every plan faces the same 103,445 real riders</h2><div class="cards">{cards}</div><div class="hand">{HAND}</div>',
    ".two{display:grid;grid-template-columns:1fr 1.1fr;gap:4cqw;margin-top:4cqw;align-items:center}.txt p{margin-bottom:1.6cqw}.sm{font-size:1.5cqw;color:var(--dim)}"
    ".cards{display:grid;grid-template-columns:repeat(5,1fr);gap:1.4cqw;margin-top:4cqw}.c{background:var(--card);border-radius:1.2cqw;padding:1.6cqw;min-height:13cqw;font-size:1.55cqw;line-height:1.35}"
    ".c.pk{background:var(--pink)}.c .h{color:var(--maroon);font-weight:700;font-size:1.75cqw;margin-bottom:1cqw}.hand{margin-top:4cqw}.hand p{margin-bottom:1cqw}")

# 9 Handoff: slide 6 ends on two teammate cards
opt("Handoff", "Slide 6 ends on two cards, one per teammate, making the transition visual. Slide 5 as in Trimmed.",
    f'<h2>{T5}</h2><div class="two"><div>{curve()}</div><div class="txt"><p><b>F(s):</b> expected failed rentals + returns for the day, from s bikes.</p>'
    '<p><b>Each hour:</b> a birth-death chain, solved exactly.</p><p><b>Across days:</b> one curve per training day, averaged.</p></div></div>',
    f'<h2>{T6}</h2><p class="flow">Set levels at 3 a.m. <span>→</span> replay 103,445 trips, Oct 18 to 31 <span>→</span> no bike or no dock is a failure <span>→</span> failures per day</p>'
    '<div class="tm"><div class="t"><div class="who">Laura</div><div class="what">Starting levels</div><div>scored on this replay: failures per day</div></div>'
    '<div class="t"><div class="who">Sarah</div><div class="what">Truck routes</div><div>replayed in half-hour steps: bikes off target</div></div></div>',
    ".two{display:grid;grid-template-columns:1.05fr 1fr;gap:4cqw;margin-top:4cqw;align-items:center}.txt p{margin-bottom:1.8cqw}"
    ".flow{margin-top:4cqw;font-size:1.8cqw}.flow span{color:var(--maroon);font-weight:700;padding:0 .6cqw}.tm{display:grid;grid-template-columns:1fr 1fr;gap:2.4cqw;margin-top:5cqw}"
    ".t{border:.15cqw solid var(--pink);border-left:.8cqw solid var(--maroon);border-radius:1cqw;padding:2cqw;font-size:1.6cqw;color:var(--dim)}.who{font-size:1.4cqw;color:var(--maroon);font-weight:700}.what{font-size:2.4cqw;font-weight:700;color:var(--ink);margin:.4cqw 0 .8cqw}")

# 10 Approach echo: big maroon numerals like slide 2
num = lambda items, pink=(): "".join(f'<div class="c{" pk" if i in pink else ""}"><div class="n">{i+1}</div><div class="h">{a}</div><div>{b}</div></div>' for i, (a, b) in enumerate(items))
opt("Approach echo", "Big maroon numerals and centred cards, the same pattern as slide 2. Ties the section together.",
    f'<h2>{T5}</h2><div class="ul"></div><div class="row3">' + num([("Count", "hourly pickups and drop-offs"), ("Chain", "each hour solved exactly"), ("Average", "one curve per training day")]) + f'</div><div class="ch">{curve(560, 200, labels=True, axis=True)}</div>',
    f'<h2>{T6}</h2><div class="ul"></div><div class="row5">' + num(STEPS, pink=(2, 3)) + f'</div><div class="hand">{HAND}</div>',
    ".row3,.row5{display:grid;gap:1.4cqw;margin:2.6cqw auto 0;text-align:center}.row3{grid-template-columns:repeat(3,1fr);width:60cqw}.row5{grid-template-columns:repeat(5,1fr)}"
    ".c{background:var(--card);border-radius:1.4cqw;padding:1.4cqw;font-size:1.5cqw;line-height:1.35}.c.pk{background:var(--pink)}.n{font-size:3.4cqw;font-weight:700;color:var(--maroon)}.c .h{font-weight:700;font-size:1.75cqw;margin:.4cqw 0 .6cqw}"
    ".ch{width:52cqw;margin:1.6cqw auto 0}.hand{margin-top:3.4cqw;text-align:center}.hand p{margin-bottom:.6cqw;font-size:1.6cqw}")

shell = (HERE / "shell.html").read_text(encoding="utf-8")
head, _ = shell.split("<!-- Replace everything below", 1)
head = head.replace("minmax(min(100%, 420px), 1fr)", "minmax(min(100%, 640px), 1fr)").replace("aspect-ratio: 1280 / 800", "aspect-ratio: 1280 / 400").replace("height: 800px", "height: 400px").replace("<title>Options board</title>", "<title>Slides 5 and 6: options</title>")
(HERE / "board.html").write_text(head + BASE + "\n".join(OPTS) + "\n</body>\n</html>\n", encoding="utf-8")
print(len(OPTS), "options")
