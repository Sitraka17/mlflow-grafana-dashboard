"""Runs every query of the dashboard in a real Grafana, and compares the counters with requests we sent."""
import json
import math
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

G, P, M = "http://localhost:3000", "http://localhost:9090", "http://localhost:5000"
MODE = sys.argv[1]
D = json.load(open("mlflow-dashboard.json"))


def call(url, data=None):
    r = urllib.request.Request(url, json.dumps(data).encode() if data is not None else None, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=30))


def status(url, data=None):
    try:
        r = urllib.request.Request(url, data)
        return urllib.request.urlopen(r, timeout=20).status
    except urllib.error.HTTPError as e:
        return e.code


def prom(q):
    r = call(P + "/api/v1/query?" + urllib.parse.urlencode({"query": q}))["data"]["result"]
    return float(r[0]["value"][1]) if r else 0.0


def panels():
    bad = 0
    for p in D["panels"]:
        for t in p.get("targets", []):
            e = t["expr"].replace("$job", ".*").replace("$instance", ".*").replace("$__range", "10m")
            q = {"refId": "A", "datasource": {"uid": "prometheus"}, "expr": e, "instant": t["instant"], "range": t["range"], "legendFormat": t["legendFormat"], "intervalMs": 5000, "maxDataPoints": 200}
            errors_panel = p["title"] == "Trace errors"
            f = call(G + "/api/ds/query", {"from": "now-4m", "to": "now", "queries": [q]})["results"]["A"]
            v = [x for fr in f.get("frames", []) for c in fr["data"]["values"][1:] for x in c if x is not None and not math.isnan(x)]
            names = [c["name"] for fr in f.get("frames", []) for c in fr["schema"]["fields"][1:]]
            ok = bool(v) and not f.get("error")
            if errors_panel:
                real = prom("sum(mlflow_trace_ingestion_server_errors_total)")
                print("trace errors: server says", real, "| dashboard says", v[-1])
                ok = ok and v[-1] == real and real >= 4
            bad += not ok
            print("ok  " if ok else "BAD ", p["title"], "|", t["legendFormat"], "| series", len(names), "| last", round(v[-1], 4) if v else None, f.get("error", ""))
    return bad


if MODE == "normal":
    a = prom('sum(mlflow_http_request_total{status="404"})')
    subprocess.run(["docker", "compose", "-f", "demo/compose.yml", "stop", "-t", "3", "traffic"], check=True)
    time.sleep(12)
    a, s = prom('sum(mlflow_http_request_total{status="404"})'), prom("sum(mlflow_http_request_total)")
    assert all(status(M + "/api/2.0/mlflow/runs/get?run_id=wrong") == 404 for _ in range(50))
    time.sleep(12)
    b, s2 = prom('sum(mlflow_http_request_total{status="404"})'), prom("sum(mlflow_http_request_total)")
    print("404 sent 50, counted", b - a, "| all requests", s2 - s)
    assert b - a == 50 and s2 - s == 50
    subprocess.run(["docker", "compose", "-f", "demo/compose.yml", "start", "traffic"], check=True)
if MODE == "broken":
    assert prom('sum(mlflow_http_request_total{status=~"5.."})') > 0, "no 5xx seen"
    assert prom("sum(mlflow_trace_ingestion_server_errors_total)") > 0, "no trace error seen"
    assert panels() == 0
if MODE == "down":
    for _ in range(12):
        if prom('min(up{job="mlflow"})') == 0:
            break
        time.sleep(5)
    assert prom('min(up{job="mlflow"})') == 0
print("ALL OK", MODE)
