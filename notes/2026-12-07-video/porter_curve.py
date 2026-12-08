"""Porter Square weekday failure curve for slide 5 (official run, data/model_inputs.pkl). Writes porter_curve.png."""
import pickle, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import rebalance as rb

inp = pickle.load(open(rb.INPUTS, "rb"))
i = list(inp["stations"].short_name).index("M32029")  # Porter Square Station
c = inp["curves"]["weekday", "stochastic"][i][0]
best = int(c.argmin())
MAROON, GREY, INK, DIM = "#A31F34", "#7A7A7A", "#222222", "#555555"
plt.rcParams.update({"font.family": "Arial", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#BFBFBF", "xtick.color": DIM, "ytick.color": DIM})
fig, ax = plt.subplots(figsize=(4.8, 3.0), dpi=220)
ax.plot(range(len(c)), c, color=GREY, lw=2.2)
ax.plot(best, c[best], "o", color=MAROON, ms=8)
ax.annotate(f"fewest failures: {best} bikes", (best, c[best]), (best, c[best] + 1.5), ha="center", fontsize=9.5,
            color=MAROON, fontweight="bold", arrowprops=dict(arrowstyle="-", color=MAROON, lw=.8))
ax.text(0.3, c[0] + 0.25, "too few bikes:\nrentals fail", fontsize=9, color=INK, va="bottom")
ax.text(len(c) - 1.3, c[-1] + 0.25, "too many bikes:\nreturns fail", fontsize=9, color=INK, va="bottom", ha="right")
ax.set_xlabel("bikes at the station at 3 a.m.", fontsize=9.5, color=DIM)
ax.set_ylabel("expected failed rentals +\nreturns that day", fontsize=9.5, color=DIM)
ax.set_title("Porter Square (19 docks), average weekday", fontsize=10, color=INK, loc="left")
ax.set_xticks([0, 5, 10, 15, 19]); ax.tick_params(labelsize=8.5)
ax.set_ylim(c.min() - 1, c.max() + 2); ax.grid(axis="y", color="#EEEEEE")
fig.tight_layout(); fig.savefig(Path(__file__).with_name("porter_curve.png")); plt.close(fig)
print(best, round(c[0], 1), round(c[best], 1), round(c[-1], 1))
