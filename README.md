# HydraAI: water-aware AI serving and cooling control

HydraAI is a competition demo for an AI-powered control layer that coordinates
cooling mode and workload routing using water scarcity, temperature, energy,
and latency constraints.

**Status: simulation prototype.** All site data are synthetic and all impact
figures in the dashboard are **SIMULATED RESULTS**, not measurements from a
live data center. Cloud, ModelArts, and hardware connections shown in the
architecture are future integration stages.

## Project structure

- `index.html` — responsive, dependency-free interactive dashboard.
- `hydraai.py` — synthetic weather, cooling, routing, and water-use simulator.
- `forecast.py` — synthetic temperature forecasting experiment.
- `demo_server.py` — local standard-library web server and API for live
  simulation runs and model forecasts.
- `report.py` — simulator comparison chart generator (`results.png`).
- `test_hydraai.py`, `test_demo_server.py` — simulator and demo API checks.
- `results.json`, `forecast_results.json` — generated simulation and forecast
  outputs consumed or referenced by the demo.

## Run the interactive demo locally

Install NumPy for the forecasting model, then run:

```sh
python3 -m pip install numpy
python3 forecast.py
python3 demo_server.py
```

Open <http://localhost:8000/>. The controls run the existing Python cooling
and routing simulator, compare all four strategies, and generate recursive
next-hour temperature predictions using the model in `forecast.py`. Adjust
the synthetic time window, weather seed, site, forecast hour, and energy cap.
All outputs are simulated; no physical cooling equipment is controlled.

To serve the page without the Python APIs, the static fallback still works:

```sh
python3 -m http.server 8000
```

In static mode, the demo can show saved annual results and the precomputed
forecast preview, but custom simulation runs and new forecasts require
`demo_server.py`. No frontend build, package installation, or framework is
required.

To serve on port 80 (for example, in the requested demo setup):

```sh
sudo python3 -m http.server 80
```

## Run and test the Python simulations

The core simulator and its test use only the Python standard library. Install
these optional packages for the chart and forecast scripts:

```sh
python3 -m pip install matplotlib numpy
```

Then run:

```sh
python3 hydraai.py       # creates synthetic_weather.csv and results.json
python3 test_hydraai.py
python3 test_demo_server.py
python3 forecast.py      # creates forecast metrics and a saved preview (NumPy)
python3 report.py        # creates results.png; does not replace index.html
```

`hydraai.py` and `forecast.py` operate on synthetic weather. Running them
regenerates their respective output files. `report.py` creates the annual
comparison chart; the interactive dashboard remains a separate static page.
The demo server exposes read-only JSON endpoints at `/api/health`,
`/api/simulate`, and `/api/forecast`.

## Deploy on Huawei Cloud ECS

1. Create a Linux ECS instance and allow inbound TCP port 80 in its security
   group. Restrict SSH access to trusted addresses.
2. Copy the demo files to the instance. The dashboard needs `index.html` and
   `forecast_results.json`; include the Python sources and other JSON/CSV
   outputs if you also want to run the simulations there.
3. SSH to ECS, change to the demo directory, install NumPy for forecasting,
   then start the app server:

   ```sh
   cd /srv/hydraai
   python3 -m pip install numpy
   python3 forecast.py
   sudo python3 demo_server.py --bind 0.0.0.0 --port 80
   ```

4. Open `http://<ECS-public-IP>/`. For a persistent or public production
   deployment, put a properly configured web server and HTTPS in front of
   this competition demo rather than leaving Python's development server
   exposed.

Check ECS costs and release resources when the demonstration is complete.

## Simulation assumptions

- Wet cooling uses 2.15 L/kWh; dry cooling adds 0.30–0.74 kWh/kWh.
- Hybrid cooling is modeled as half wet and half dry.
- Dry cooling is allowed up to 24 °C; hybrid up to 34 °C.
- Site scarcity weights are 4 / 2 / 1; electricity uses an assumed 2 L/kWh
  water intensity at each site.
- Simulated demand is 1,000 kWh per hour; each site can serve 600 kWh.
- The dashboard's illustrative CO₂e estimate uses an assumed grid intensity
  of 0.4 kg CO₂e/kWh and is explicitly not a measured emissions result.

## Future work

Huawei Cloud decision-service deployment, ModelArts forecast deployment,
IoT-device telemetry, an ESP32/OpenHarmony cooling test rig, and validation
with real operational data and safety controls.
# HydraAI
