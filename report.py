"""Builds a results chart from the simulator without modifying the demo page."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from hydraai import *

rows = weather(); res = summary(rows)
caps = [0.10, 0.20, 0.30, 0.40, 0.80]
curve = [summary(rows, c)["HydraAI: routing + control"] for c in caps]
names = ["Baseline", "Cooling control", "Routing", "HydraAI (both)"]
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
x = range(4)
ax[0].bar([i-.2 for i in x], [v["weighted_saved_pct"] for v in res.values()], .4, label="scarcity-weighted water")
ax[0].bar([i+.2 for i in x], [v["total_saved_pct"] for v in res.values()], .4, label="total water (incl. power)")
ax[0].set_xticks(list(x), names, rotation=20); ax[0].set_ylabel("% saved vs baseline"); ax[0].legend()
ax[0].set_title("Simulated water saved")
ax[1].plot([c["extra_kwh_per_kwh"] for c in curve], [c["weighted_saved_pct"] for c in curve], "o-")
ax[1].set_xlabel("extra kWh per kWh of IT load"); ax[1].set_ylabel("% weighted water saved")
ax[1].set_title("Water vs energy trade-off")
plt.tight_layout(); plt.savefig("results.png", dpi=160)

for c, v in zip(caps, curve):
    print(c, {k: round(a, 3) for k, a in v.items()})
