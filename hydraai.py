"""HydraAI simulator: water-aware request routing + cooling control.
All site data are SYNTHETIC and parameters are ASSUMPTIONS. Not measurements."""
import csv, json, math, random

WET_L = 2.15                      # on-site litres per kWh IT, wet cooling (Rystad estimate of dry-cooling saving)
DRY_LO, DRY_HI = 0.30, 0.74       # extra kWh per kWh IT for dry cooling (same source)
# name: mean C, seasonal swing, daily swing, water scarcity weight, grid water L/kWh (assumed), delay ms
SITES = {"hot-dry":   (17, 13, 7, 4.0, 2.0, 20),
         "temperate": (12,  9, 5, 2.0, 2.0, 60),
         "cool":      ( 7,  8, 4, 1.0, 2.0, 90)}
LOAD_KWH, CAP_KWH, MAX_DELAY = 1000.0, 600.0, 120

def weather(seed=1):
    r = random.Random(seed); rows = []
    for h in range(8760):
        row = {"hour": h}
        for n, (m, s, d, *_) in SITES.items():
            row[n] = round(m - s*math.cos(2*math.pi*(h/24-15)/365)
                           - d*math.cos(2*math.pi*((h % 24)-3)/24) + r.gauss(0, 1.5), 1)
        rows.append(row)
    return rows

def mode_cost(mode, t, p):
    """on-site litres and extra kWh, per kWh of IT load"""
    dry = DRY_LO + (DRY_HI-DRY_LO)*min(max((t-15)/25, 0), 1)
    share = {"wet": 0.0, "hybrid": 0.5, "dry": 1.0}[mode]
    return p["wet_l"]*(1-share), dry*share*p["dry_factor"]

def allowed(t):
    if t <= 24: return ("wet", "hybrid", "dry")
    if t <= 34: return ("wet", "hybrid")     # dry cooling alone cannot hold temperature
    return ("wet",)

def best_mode(t, scarcity, grid_l, p, energy_cap):
    """lowest scarcity-weighted water, counting water used to make the extra electricity"""
    def score(m):
        water, kwh = mode_cost(m, t, p)
        return water*scarcity + kwh*grid_l
    ok = [m for m in allowed(t) if mode_cost(m, t, p)[1] <= energy_cap] or ["wet"]
    return min(ok, key=score)

def run(rows, route, control, p=None, energy_cap=9.0):
    p = p or {"wet_l": WET_L, "dry_factor": 1.0, "grid_factor": 1.0}
    tot = {"onsite_l": 0.0, "total_l": 0.0, "weighted_l": 0.0, "extra_kwh": 0.0}
    for row in rows:
        opts = {}
        for n, (*_, sc, gl, delay) in SITES.items():
            gl *= p["grid_factor"]
            m = best_mode(row[n], sc, gl, p, energy_cap) if control else "wet"
            water, kwh = mode_cost(m, row[n], p)
            opts[n] = (water*sc + kwh*gl, delay, water, kwh, sc, gl)
        order = sorted((n for n in opts if opts[n][1] <= MAX_DELAY),
                       key=(lambda n: opts[n][0]) if route else (lambda n: opts[n][1]))
        left = LOAD_KWH
        for n in order:
            load = min(left, CAP_KWH); left -= load
            score, _, water, kwh, sc, gl = opts[n]
            tot["onsite_l"] += load*water
            tot["total_l"] += load*(water + kwh*gl)
            tot["weighted_l"] += load*score
            tot["extra_kwh"] += load*kwh
        assert left < 1e-9, "not enough capacity"
    return tot

STRATEGIES = {"Baseline: always wet, nearest site": (False, False),
              "Cooling control only": (False, True),
              "Routing only": (True, False),
              "HydraAI: routing + control": (True, True)}

def summary(rows, energy_cap=9.0, p=None):
    res = {k: run(rows, r, c, p, energy_cap) for k, (r, c) in STRATEGIES.items()}
    base = res["Baseline: always wet, nearest site"]
    it = LOAD_KWH*len(rows)
    return {k: {"onsite_saved_pct": 100*(1-v["onsite_l"]/base["onsite_l"]),
                "total_saved_pct": 100*(1-v["total_l"]/base["total_l"]),
                "weighted_saved_pct": 100*(1-v["weighted_l"]/base["weighted_l"]),
                "extra_kwh_per_kwh": v["extra_kwh"]/it} for k, v in res.items()}

def uncertainty(rows, n=60, seed=2):
    r = random.Random(seed); out = []
    for _ in range(n):
        p = {"wet_l": WET_L*r.uniform(.7, 1.3), "dry_factor": r.uniform(.7, 1.3),
             "grid_factor": r.uniform(.5, 2.0)}
        out.append(summary(rows, p=p)["HydraAI: routing + control"]["weighted_saved_pct"])
    out.sort()
    return out[int(.05*n)], out[int(.95*n)-1]

if __name__ == "__main__":
    rows = weather()
    with open("synthetic_weather.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    res = {"no_energy_limit": summary(rows), "energy_limit_0.10": summary(rows, 0.10),
           "uncertainty_weighted_saved_pct_90": uncertainty(rows)}
    json.dump(res, open("results.json", "w"), indent=1)
    for key in ("no_energy_limit", "energy_limit_0.10"):
        print(key)
        for k, v in res[key].items():
            print("  %-36s onsite %5.1f%% total %5.1f%% weighted %5.1f%% extra %.3f" % ((k,)+tuple(v.values())))
    print("90% range", res["uncertainty_weighted_saved_pct_90"])
