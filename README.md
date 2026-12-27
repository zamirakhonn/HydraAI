# HydraAI: water-aware AI serving and cooling control

Status: software simulation. Site data are synthetic; parameters are assumptions.

## Run
    pip install matplotlib
    python3 hydraai.py        # results.json, synthetic_weather.csv
    python3 test_hydraai.py
    pip install numpy && python3 forecast.py   # temperature forecast model
    python3 report.py         # results.png, index.html

## Demo on Huawei Cloud ECS
1. Create a small Linux ECS instance. Allow inbound TCP 80 in its security group.
2. Copy index.html to the server, e.g. `scp index.html root@<public-ip>:/srv/demo/`
3. On the server: `cd /srv/demo && sudo python3 -m http.server 80`
4. Open http://<public-ip>/ and put that URL in the entry form.
Check the price first and release the instance when it is no longer needed.

## Assumptions
- Wet cooling uses 2.15 L/kWh; dry cooling adds 0.30-0.74 kWh/kWh (Rystad Energy figures).
- Hybrid cooling is half of each.
- Dry cooling allowed up to 24 C, hybrid up to 34 C.
- Scarcity weights 4 / 2 / 1; electricity uses 2 L/kWh at every site.
- Load 1000 kWh per hour, 600 kWh capacity per site.

## Not yet built
IoTDA device link, FunctionGraph, ModelArts model, hardware rig, AI assistant.
# HydraAI
