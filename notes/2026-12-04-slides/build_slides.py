"""Build Jerry's four demand-and-simulation slides (deck style: white, Arial, red titles, maroon numbers).
Numbers come from the official run: guide_numbers_archive.json and results/*.csv. Writes my_part.pptx + chart PNGs."""
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
G = json.loads((ROOT / "notes/2026-12-01-study-guide/guide_numbers_archive.json").read_text())
RED, MAROON, INK, GREY, CARD, PINK = "#FF1423", "#A31F34", "#222222", "#9A9A9A", "#F3F3F3", "#F8E8EA"
rgb = lambda h: RGBColor.from_string(h[1:])
plt.rcParams.update({"font.family": "Arial", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#BFBFBF", "xtick.color": "#555555", "ytick.color": "#555555"})
CLOCK = ["3 a.m.", "6 a.m.", "9 a.m.", "noon", "3 p.m.", "6 p.m.", "9 p.m.", "midnight"]


def per_day(name):
    f = pd.read_csv(ROOT / "results" / f"{name}.csv")
    return (f.failed_rentals + f.failed_returns).mean()


# ---- chart 1: weekday demand by hour
hd = G["hourly_demand"]
fig, ax = plt.subplots(figsize=(5.6, 3.3), dpi=200)
ax.plot(hd["weekday"]["dropoffs"]["mean"], color=MAROON, lw=2.4, label="Weekday drop-offs")
ax.plot(hd["weekday"]["pickups"]["mean"], color=RED, lw=2.4, alpha=.55, label="Weekday pickups")
ax.plot(hd["weekend"]["pickups"]["mean"], color=GREY, lw=1.6, ls="--", label="Weekend pickups")
ax.set_xticks(range(0, 24, 3), CLOCK, fontsize=9); ax.set_ylabel("rides per hour", color="#555555"); ax.grid(axis="y", color="#EEEEEE")
dm, pm = hd["weekday"]["dropoffs"]["mean"][5], hd["weekday"]["pickups"]["mean"][5]
ax.annotate(f"8 a.m.: {dm:.0f} arrive,\n{pm:.0f} leave", (5, dm), (-0.3, 615), fontsize=9.5, color=INK,
            arrowprops=dict(arrowstyle="-", color=GREY, lw=.8))
ax.legend(frameon=False, fontsize=9.5, loc="upper left", bbox_to_anchor=(0, 1.13), ncol=3, handlelength=1.6)
fig.tight_layout(); fig.savefig(OUT / "demand.png"); plt.close(fig)

# ---- chart 2: failure curves at the two example stations
st = G["example_stations"]
fig, axs = plt.subplots(1, 2, figsize=(4.4, 2.2), dpi=200)
for ax, key in zip(axs, ("morning_destination", "morning_origin")):
    e = st[key]; c = e["curve_3am"]["stochastic"]; t = e["target"]["stochastic"]
    ax.plot(range(len(c)), c, color=GREY, lw=1.8); ax.plot(t, c[t], "o", color=MAROON, ms=7)
    ax.annotate(f"target {t}", (t, c[t]), xytext=(0.3 if t < len(c) / 2 else 0.7, 0.8), textcoords="axes fraction",
                fontsize=9, color=MAROON, ha="center", arrowprops=dict(arrowstyle="-", color=MAROON, lw=.7))
    ax.set_title(f"{e['name'].replace(' at Main St', '')} ({e['docks']} docks)", fontsize=9.5, color=INK)
    ax.set_xlabel("bikes at 3 a.m.", fontsize=8.5, color="#555555"); ax.tick_params(labelsize=8)
axs[0].set_ylabel("expected failures", fontsize=8.5, color="#555555")
fig.tight_layout(); fig.savefig(OUT / "curves.png"); plt.close(fig)

# ---- chart 3: baseline results
rows = [("Half full (needs 951 bikes)", "reset-half", GREY), ("Do nothing", "none", GREY),
        ("Rule of thumb", "reset-rule", GREY), ("Typical 6 a.m. levels", "reset-lyft", GREY),
        ("Operator's real 3 a.m. inventory", "reset-actual", "#C98A94"),
        ("Our stochastic targets", "reset-stochastic", MAROON),
        ("Targets + 10 a.m. reset", "reset-stochastic-plus-midday", RED)]
vals = [per_day(n) for _, n, _ in rows]
fig, ax = plt.subplots(figsize=(5.4, 3.3), dpi=200)
y = range(len(rows))[::-1]
ax.barh(list(y), vals, color=[c for *_, c in rows], height=.62)
for yi, v in zip(y, vals):
    ax.text(v + 12, yi, f"{int(v + 0.5):,}", va="center", fontsize=10.5, color=INK, fontweight="bold")
ax.set_yticks(list(y), [r[0] for r in rows], fontsize=10); ax.set_xlim(0, 1180)
ax.set_xlabel("failed rentals + failed returns per day, Oct 18 to 31", fontsize=9, color="#555555")
ax.set_axisbelow(True); ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False); ax.grid(axis="x", color="#EEEEEE")
fig.tight_layout(); fig.savefig(OUT / "results.png"); plt.close(fig)

# ---- slides
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(10), Inches(5.625)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, runs, size=12, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    """runs: str, or list of paragraphs; a paragraph is str or list of (text, size, color, bold)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, m, Inches(0.02))
    for i, para in enumerate([runs] if isinstance(runs, str) else runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        for t, s, c, b in ([(para, size, color, bold)] if isinstance(para, str) else para):
            r = p.add_run(); r.text = t; r.font.name = "Arial"; r.font.size = Pt(s); r.font.bold = b
            r.font.color.rgb = rgb(c)
    return tb


def box(slide, x, y, w, h, fill, line=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.12; s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    if line: s.line.color.rgb = rgb(line); s.line.width = Pt(1)
    else: s.line.fill.background()
    s.shadow.inherit = False
    return s


def new_slide(title, notes, source):
    s = prs.slides.add_slide(BLANK)
    text(s, 0.3, 0.22, 9.4, 0.4, title, 16, RED, True)
    text(s, 0.3, 5.28, 3.2, 0.2, "Massachusetts Institute of Technology", 7.5, "#000000")
    text(s, 3.6, 5.27, 6.1, 0.25, source, 7, "#777777", align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def stat(s, x, y, w, big, small, big_size=22):
    text(s, x, y, w, 0.42, big, big_size, MAROON, True)
    text(s, x, y + 0.40, w, 0.5, small, 10.5)


# Slide 1: demand
s = new_slide(
    "My part: demand. Riders flow one way, and every day is different",
    "My part is demand, the scenarios our models plan for, and the simulator that scores every plan. "
    "We used Bluebikes' public trip files, 379,096 Cambridge trips from September 11 to October 31, "
    "plus a public archive of station snapshots about every 12 minutes. The snapshots give usable docks, "
    "the 830 bikes on the street at 3 a.m., and how often stations sit empty or full. "
    "We train on 37 days and hold out the last 14. Demand is one-way: in the 8 a.m. hour 566 bikes arrive "
    "in Cambridge and 475 leave, and Ames Street gains 90 bikes in one morning at an 18-dock station.",
    "Sources: Bluebikes trip files (bluebikes.com/system-data); station snapshot archive (github.com/MaxHalford/bike-sharing-history); rebalance.py")
s.shapes.add_picture(str(OUT / "demand.png"), Inches(0.25), Inches(0.85), width=Inches(5.6))
box(s, 6.1, 0.85, 1.75, 0.55, CARD); text(s, 6.1, 0.85, 1.75, 0.55, [[("Trip files", 11, INK, True)], [("Sep 11 to Oct 31, 2026", 8.5, "#555555", False)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
box(s, 7.95, 0.85, 1.75, 0.55, PINK); text(s, 7.95, 0.85, 1.75, 0.55, [[("Station snapshots", 11, MAROON, True)], [("about every 12 min", 8.5, "#555555", False)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
stat(s, 6.1, 1.55, 1.8, "379,096", "trips start or end in Cambridge's 101 stations")
stat(s, 7.95, 1.55, 1.8, "830", "bikes at 3 a.m.; 1,969 usable docks")
stat(s, 6.1, 2.6, 1.8, "37 / 14", "days to train (Sep 11 to Oct 17) / held out to test")
stat(s, 7.95, 2.6, 1.8, "+90", "bikes net into Ames St (18 docks), 7 to 10 a.m.")
stat(s, 6.1, 3.65, 3.6, "1.85×", "day-to-day spread in hourly counts versus a Poisson model with the same mean: we plan across real days, not one average day")

# Slide 2: scenarios
s = new_slide(
    "Demand scenarios: plan across real days, not the average day",
    "Demand swings from day to day, almost twice as much as a Poisson model allows. "
    "Each station is a birth-death chain, and we compute exactly how many failures each starting level causes: "
    "the failure curve the optimization minimizes. We built it three ways: the average day, every training day "
    "as its own scenario, and a plus-or-minus 20 percent worst case. Planning across real days wins: "
    "604 failures a day, against 611 and 734.",
    "Source: results/reset-*.csv (official run); failure curves from rebalance.py (birth-death chain, Van Loan 1978)")
text(s, 0.3, 0.75, 5.2, 0.9, [[("Failure curve F", 11, INK, True), ("i", 8, INK, True), ("(s)", 11, INK, True),
     (": expected failed rentals + returns at station i for the rest of the day, if it starts with s bikes. "
      "Hourly pickup and drop-off rates drive a birth-death chain on 0 to C", 11, INK, False), ("i", 8, INK, False),
     (" bikes, solved exactly. The target MIP picks one s per station, 830 bikes in all.", 11, INK, False)]])
cols = [("Scenario set", 1.55), ("What it plans for", 2.25), ("Failures a day", 1.25)]
data = [("Deterministic", "one average day", "611"), ("Stochastic (main)", "each of 37 real training days", "604"),
        ("Robust", "every station ±20% at once", "734")]
x0, y0 = 0.3, 1.85
x = x0
for (h, w) in cols:
    box(s, x, y0, w - 0.05, 0.38, CARD); text(s, x, y0, w - 0.05, 0.38, h, 10.5, INK, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE); x += w
for i, row in enumerate(data):
    x, yy = x0, y0 + 0.45 + i * 0.48
    main = i == 1
    for j, ((h, w), v) in enumerate(zip(cols, row)):
        if main: box(s, x, yy, w - 0.05, 0.42, PINK)
        text(s, x, yy, w - 0.05, 0.42, v, 16 if j == 2 else 11, MAROON if (main or j == 2) else INK, main or j == 2,
             PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE); x += w
text(s, 0.3, 3.75, 5.1, 1.4, [
    [("Why stochastic wins: ", 10.5, INK, True), ("failures rise faster than demand near empty or full, so a busy day costs more than a quiet day saves. Better than deterministic on 10 of 14 test days.", 10.5, INK, False)],
    [("Why robust loses (21% worse): ", 10.5, INK, True), ("real busy days follow a pattern; every station busy at once never happens.", 10.5, INK, False)],
    [("Stockout correction tested: ", 10.5, INK, True), ("scaling up demand hidden by empty or full stations made 4 of 5 models worse (604 → 615), so it is left out.", 10.5, INK, False)]])
s.shapes.add_picture(str(OUT / "curves.png"), Inches(5.55), Inches(0.85), width=Inches(4.2))
text(s, 5.6, 3.05, 4.1, 1.2, [[("Read the curves: ", 10.5, INK, True), ("at Ames St every extra bike adds a failure (morning arrivals fill it), so the target is 0. "
     "At MIT Vassar St each bike saves one, so the target is 50 of 52. Half full would put 9 and 26 bikes there.", 10.5, INK, False)]])

# Slide 3: simulator
s = new_slide(
    "The simulator: every plan faces the same 103,445 real riders",
    "To judge plans we don't trust our own model. The simulator replays all 103,445 held-out trips, "
    "October 18 to 31, in time order. No bike is a failed rental; a full dock is a failed return, and that rider "
    "docks at the nearest free station. Every plan faces exactly the same riders, on days it never saw, "
    "and an independent reimplementation reproduces every count exactly.",
    "Source: rebalance.py simulate (lines 335 to 384); notes/2026-12-01-study-guide/guide_analysis.py")
steps = [("1  Set levels", "at 3 a.m. (and 10 a.m. for midday plans) the plan sets every station's bikes"),
         ("2  Replay trips", "103,445 held-out trips, Oct 18 to 31, in time order, second by second"),
         ("3  Pickup", "no bike = failed rental; the trip is cancelled"),
         ("4  Drop-off", "no free dock = failed return; the bike goes to the nearest free dock"),
         ("5  Score", "failures per day, averaged over the 14 days; bikes carry over overnight")]
w, gap = 1.78, 0.13
for i, (h, b) in enumerate(steps):
    x = 0.3 + i * (w + gap)
    box(s, x, 0.85, w, 1.55, PINK if i in (2, 3) else CARD)
    text(s, x + 0.1, 0.93, w - 0.2, 0.35, h, 11.5, MAROON, True)
    text(s, x + 0.1, 1.3, w - 0.2, 1.05, b, 10)
    if i < 4:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + w - 0.02), Inches(1.52), Inches(0.17), Inches(0.2))
        a.fill.solid(); a.fill.fore_color.rgb = rgb(GREY); a.line.fill.background()
text(s, 0.3, 2.6, 4.5, 0.3, "Why trust it", 13, MAROON, True)
text(s, 0.3, 2.95, 4.5, 2.2, [
    [("No demand model inside. ", 10.5, INK, True), ("Our failure curves overpredict (1,170 vs 774 failures a weekday) but rank stations the same way (rank correlation 0.76). Only replay numbers are results.", 10.5, INK, False)],
    [("Out of sample. ", 10.5, INK, True), ("Plans use only Sep 11 to Oct 17; the test days were never seen.", 10.5, INK, False)],
    [("Checked twice. ", 10.5, INK, True), ("A separate reimplementation matches the official counts for 8 plans, day by day.", 10.5, INK, False)]])
text(s, 5.2, 2.6, 4.5, 0.3, "What it cannot see", 13, MAROON, True)
text(s, 5.2, 2.95, 4.5, 2.2, [
    [("A floor, not a forecast. ", 10.5, INK, True), ("Riders who walked away from an empty station left no trip, so every plan's failures are undercounted.", 10.5, INK, False)],
    [("Real trips favour real inventory. ", 10.5, INK, True), ("The recorded trips were possible with the bikes really there.", 10.5, INK, False)],
    [("Riders who walk on. ", 10.5, INK, True), ("If riders walk up to 500 m to a neighbour, every failure count falls, but the ranking of plans holds.", 10.5, INK, False)]])

# Slide 4: results
none_, half, rule, typ, real, stoch, mid = (per_day(n) for n in ("none", "reset-half", "reset-rule", "reset-lyft",
                                                                  "reset-actual", "reset-stochastic", "reset-stochastic-plus-midday"))
s = new_slide(
    "Baseline results: optimization beats every simple rule; timing beats everything",
    f"Against simple benchmarks: doing nothing gives {none_:,.0f} failures a day, half full is worse at {int(half + 0.5):,}, "
    f"and a dispatcher's rule of thumb gives {rule:,.0f}. Our targets give {stoch:,.0f}, 28 percent fewer than doing nothing "
    f"and better than the rule on all 14 days. To be honest, they only tie the bikes the operator really had at 3 a.m., {real:,.0f}. "
    f"The real lever is timing: a 10 a.m. reset reaches {mid:,.0f} and beats the operator on all 14 days.",
    "Source: results/*.csv, 14-day replay of Oct 18 to 31, 2026 (unlimited trucks at each reset); paired-day counts in notes/2026-12-02-doc-update/doc_numbers.json")
s.shapes.add_picture(str(OUT / "results.png"), Inches(0.2), Inches(0.8), width=Inches(5.5))
stat(s, 5.95, 0.8, 3.8, f"{1 - stoch / none_:.0%} fewer", "failures than doing nothing (604 vs 834), on 14 of 14 days")
stat(s, 5.95, 1.65, 3.8, "14 of 14 days", "our targets beat a dispatcher's rule of thumb (115 fewer a day). Half full is worse than doing nothing")
stat(s, 5.95, 2.6, 3.8, "Tie", "with the operator's real 3 a.m. inventory (604 vs 595; we win 6 of 14 days), and the replay favours it", 20)
stat(s, 5.95, 3.55, 3.8, f"{1 - mid / none_:.0%} fewer", "with a 10 a.m. reset: beats the operator's inventory on 14 of 14 days (105 fewer a day)")

prs.save(OUT / "my_part.pptx")
print("saved", OUT / "my_part.pptx", [round(v, 1) for v in (none_, half, rule, typ, real, stoch, mid)])
