"""Local demo server for HydraAI's static dashboard and Python simulation APIs."""
import argparse
import json
import math
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from hydraai import SITES, STRATEGIES, summary, weather

ROOT = Path(__file__).resolve().parent
ALLOWED_FILES = {"/", "/index.html", "/results.json", "/forecast_results.json"}
VALID_HOURS = {24, 168, 720, 8760}
VALID_ENERGY_CAPS = {0.1, 0.2, 0.3, 0.6, 9.0}


@lru_cache(maxsize=32)
def run_simulation(hours, seed, energy_cap):
    rows = weather(seed)[:hours]
    outcomes = summary(rows, energy_cap=energy_cap)
    return {
        "source": "hydraai.py",
        "hours": hours,
        "seed": seed,
        "energy_cap_kwh_per_kwh_it": energy_cap,
        "synthetic": True,
        "strategies": [
            {"name": name, **outcomes[name]} for name in STRATEGIES
        ],
    }


def _one_value(query, key, default):
    values = query.get(key, [str(default)])
    if len(values) != 1:
        raise ValueError(f"{key} must be specified once")
    return values[0]


def parse_simulation_query(query):
    try:
        hours = int(_one_value(query, "hours", 8760))
        seed = int(_one_value(query, "seed", 1))
        energy_cap = float(_one_value(query, "energy_cap", 0.2))
    except ValueError as exc:
        raise ValueError("hours, seed, and energy_cap must be valid numbers") from exc
    if hours not in VALID_HOURS:
        raise ValueError(f"hours must be one of {sorted(VALID_HOURS)}")
    if not 1 <= seed <= 365:
        raise ValueError("seed must be between 1 and 365")
    if not math.isfinite(energy_cap) or energy_cap not in VALID_ENERGY_CAPS:
        raise ValueError(f"energy_cap must be one of {sorted(VALID_ENERGY_CAPS)}")
    return hours, seed, energy_cap


def parse_forecast_query(query):
    try:
        seed = int(_one_value(query, "seed", 7))
        hour = int(_one_value(query, "hour", 4700))
        steps = int(_one_value(query, "steps", 6))
        energy_cap = float(_one_value(query, "energy_cap", 0.2))
    except ValueError as exc:
        raise ValueError("seed, hour, steps, and energy_cap must be valid numbers") from exc
    if not 1 <= seed <= 365:
        raise ValueError("seed must be between 1 and 365")
    if not 24 <= hour < 8759:
        raise ValueError("hour must be between 24 and 8758")
    if not 1 <= steps <= 24 or hour + steps >= 8760:
        raise ValueError("steps must be between 1 and 24 and fit in the synthetic year")
    if not math.isfinite(energy_cap) or energy_cap not in VALID_ENERGY_CAPS:
        raise ValueError(f"energy_cap must be one of {sorted(VALID_ENERGY_CAPS)}")
    site = _one_value(query, "site", "hot-dry")
    if site not in SITES:
        raise ValueError(f"site must be one of {list(SITES)}")
    return seed, hour, steps, site, energy_cap


class DemoHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def _send_json(self, status, payload):
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        request = urlsplit(self.path)
        if request.path == "/api/health":
            self._send_json(200, {"status": "ready", "engine": "hydraai.py"})
            return
        if request.path == "/api/simulate":
            try:
                params = parse_simulation_query(parse_qs(request.query, strict_parsing=True))
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
                return
            self._send_json(200, run_simulation(*params))
            return
        if request.path == "/api/forecast":
            self._serve_forecast(request.query)
            return
        if request.path not in ALLOWED_FILES:
            self._send_json(404, {"error": "Not found"})
            return
        self.path = "/index.html" if request.path == "/" else request.path
        super().do_GET()

    def _serve_forecast(self, raw_query):
        try:
            query = parse_qs(raw_query, strict_parsing=True)
            seed, hour, steps, site, energy_cap = parse_forecast_query(query)
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return
        try:
            from forecast import evaluate, forecast_preview
        except ModuleNotFoundError as exc:
            if exc.name != "numpy":
                raise
            self._send_json(503, {"error": "Install NumPy to run the forecast model."})
            return
        preview = forecast_preview(seed=seed, hour=hour, steps=steps, energy_cap=energy_cap)
        metrics = evaluate()[site]
        self._send_json(
            200,
            {
                **preview,
                "site": site,
                "metrics": metrics,
                "source": "forecast.py",
                "synthetic": True,
            },
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", default="127.0.0.1", help="interface to listen on")
    parser.add_argument("--port", type=int, default=8000, help="HTTP port")
    args = parser.parse_args()
    with ThreadingHTTPServer((args.bind, args.port), DemoHandler) as server:
        print(f"HydraAI demo ready at http://{args.bind}:{args.port}/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopping HydraAI demo server.")


if __name__ == "__main__":
    main()
