from hydraai import *
rows = weather()[:500]
assert abs(summary(rows)["Baseline: always wet, nearest site"]["weighted_saved_pct"]) < 1e-9
assert allowed(40) == ("wet",)
p = {"wet_l": WET_L, "dry_factor": 1, "grid_factor": 1}
assert best_mode(40, 4, 2, p, 9) == "wet"
assert best_mode(10, 4, 2, p, 9) == "dry"
assert best_mode(10, 4, 2, p, 0.0) == "wet"
print("all tests passed")
