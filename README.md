# MLflow dashboard for Grafana

A Grafana dashboard for an MLflow 3 tracking server: requests, errors, latency, and the GenAI traces that it receives.

It only uses the Prometheus metrics that MLflow already has. No extra exporter.

![MLflow dashboard in Grafana, with a one-minute database failure](images/dashboard.png)

*Real screenshot of the demo. The demo activity is fake, and I broke the database on purpose for one minute.*

I looked for an MLflow dashboard in the Grafana catalog and found none, so I made one x)

## What it answers

- Is my MLflow server up, and which version is it?
- Do my teams get errors? 4xx (wrong id, missing right) or 5xx (server, database)?
- Is it slow? p50, p95 and p99.
- Do the traces of my LLM apps and agents arrive? How many spans, how big, and are some of them lost?

## Try it in 5 minutes

You need Docker.

```bash
git clone https://github.com/Sitraka17/mlflow-grafana-dashboard.git
cd mlflow-grafana-dashboard
docker compose -f demo/compose.yml up --build
```

Then open http://localhost:3000/d/mlflow-server. MLflow is on http://localhost:5000.

The demo has no password. Keep it on your computer.

## Use it on your server

1. Install the exporter next to MLflow and start the server with a folder for the metrics:

   ```bash
   pip install prometheus-flask-exporter
   mlflow server --expose-prometheus ./metrics
   ```

2. Add the server to `prometheus.yml`:

   ```yaml
   scrape_configs:
     - job_name: mlflow
       static_configs:
         - targets: ["your-mlflow-host:5000"]
   ```

   If MLflow answers 403 to Prometheus, add the host name to `--allowed-hosts`.

3. In Grafana: Dashboards, New, Import, then upload [mlflow-dashboard.json](mlflow-dashboard.json).

## Tested with

| Grafana | MLflow |
|---|---|
| 11.6.8 | 3.19.0 |
| 13.4.1 | 3.19.0 |
| 13.4.1 | 3.17.0 |

Prometheus 3.5.0. For each line, [the test](.github/workflows/test.yml) starts the real servers, runs every query of the dashboard, sends 50 wrong requests and checks that 50 are counted, breaks the database, then stops MLflow.

## Good to know

- **The trace panels need MLflow 3.17 or newer**, with the default server. They stay empty with `--gunicorn-opts`, because gunicorn does not serve `/v1/traces`.
- **No latency per endpoint.** MLflow does not give the endpoint in its metrics, only the method and the status.
- **Artifact files are not in the HTTP panels** with the default server. Neither is `/v1/traces`, which has its own panels.
- **Latency percentiles are estimates**, made from histogram buckets.
- **It watches the server, not your models.** For drift or model quality, you need another tool.

## Feedback

If a panel is wrong or empty on your server, open an issue with your MLflow version. Feedback welcome :)

Made by [Sitraka FORLER](https://sitraka.lu), observability and machine learning engineer in Luxembourg. Personal project, MIT licence. Not affiliated with MLflow or Grafana Labs.
