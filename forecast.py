"""Synthetic temperature forecast model and next-hour demo predictions."""
import json
from functools import lru_cache

import numpy as np

from hydraai import SITES, best_mode, mode_cost, weather

HOURS_PER_YEAR = 8760


@lru_cache(maxsize=3)
def _temperatures(seed):
    rows = weather(seed)
    return {site: np.array([row[site] for row in rows]) for site in SITES}


def xy(site, seed):
    t = _temperatures(seed)[site]
    i = np.arange(24, len(t))
    hod = 2 * np.pi * (i % 24) / 24
    doy = 2 * np.pi * i / HOURS_PER_YEAR
    X = np.column_stack(
        [
            np.ones(len(i)),
            t[i - 1],
            t[i - 2],
            t[i - 24],
            np.sin(hod),
            np.cos(hod),
            np.sin(doy),
            np.cos(doy),
        ]
    )
    return X, t[i], t[i - 1]


@lru_cache(maxsize=3)
def model_weights(site):
    if site not in SITES:
        raise ValueError(f"Unknown site: {site}")
    X, y, _ = xy(site, 1)
    return np.linalg.lstsq(X, y, rcond=None)[0]


def evaluate():
    results = {}
    for site in SITES:
        weights = model_weights(site)
        X_test, y_test, last = xy(site, 7)
        results[site] = {
            "model_mae_c": round(float(np.mean(abs(X_test @ weights - y_test))), 2),
            "last_value_mae_c": round(float(np.mean(abs(last - y_test))), 2),
        }
    return results


def forecast_preview(seed=7, hour=4700, steps=6, energy_cap=0.6):
    if seed < 1:
        raise ValueError("seed must be positive")
    if not 24 <= hour < HOURS_PER_YEAR - 1:
        raise ValueError(f"hour must be between 24 and {HOURS_PER_YEAR - 2}")
    if not 1 <= steps <= 24 or hour + steps >= HOURS_PER_YEAR:
        raise ValueError("steps must be between 1 and 24 and fit in the synthetic year")
    if not 0 <= energy_cap <= 9:
        raise ValueError("energy_cap must be between 0 and 9")

    temperatures = _temperatures(seed)
    forecasts = {}
    for site in SITES:
        history = temperatures[site][: hour + 1].tolist()
        weights = model_weights(site)
        predicted = []
        for target in range(hour + 1, hour + steps + 1):
            hod = 2 * np.pi * (target % 24) / 24
            doy = 2 * np.pi * target / HOURS_PER_YEAR
            features = np.array(
                [
                    1,
                    history[target - 1],
                    history[target - 2],
                    history[target - 24],
                    np.sin(hod),
                    np.cos(hod),
                    np.sin(doy),
                    np.cos(doy),
                ]
            )
            value = float(features @ weights)
            predicted.append(round(value, 1))
            history.append(value)
        _, _, _, scarcity, grid_water, _ = SITES[site]
        params = {"wet_l": 2.15, "dry_factor": 1.0, "grid_factor": 1.0}
        mode = best_mode(predicted[0], scarcity, grid_water, params, energy_cap)
        water, extra_energy = mode_cost(mode, predicted[0], params)
        forecasts[site] = {
            "current_c": round(float(temperatures[site][hour]), 1),
            "predictions_c": predicted,
            "cooling_mode": mode,
            "water_l_per_kwh_it": water,
            "extra_kwh_per_kwh_it": extra_energy,
        }
    return {
        "seed": seed,
        "hour": hour,
        "steps": steps,
        "energy_cap_kwh_per_kwh_it": energy_cap,
        "sites": forecasts,
    }


def main():
    results = evaluate()
    results["_demo_preview"] = forecast_preview()
    with open("forecast_results.json", "w", encoding="utf-8") as output:
        json.dump(results, output, indent=1)
    print(results)


if __name__ == "__main__":
    main()
