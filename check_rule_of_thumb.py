"""Rerun the one rule-of-thumb experiment and assert it stays near 720 failures/day (25/75 rule; the audit's run gave 725).
    python -E -P check_rule_of_thumb.py [path-to-data-dir-with-model_inputs.pkl]
Writes the experiment CSV to a temp dir, not results/."""
import sys, tempfile
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from pathlib import Path
import rebalance as rb

rb.DATA = Path(sys.argv[1] if len(sys.argv) > 1 else rb.DATA)
rb.INPUTS = rb.DATA / rb.INPUTS.name
rb.RESULTS = Path(tempfile.mkdtemp())
name, _, failures = rb.run_experiment("reset-rule")
per_day = failures / 14
print(f"{name}: {failures} failures in 14 days = {per_day:.1f}/day")
assert 715 <= per_day <= 735, per_day              # 719 on the Sep-Oct archive, 725 on the November logs
assert 1 - 600 / per_day > 0.15                    # optimized (stochastic ~600/day) clearly better
print("ok")
