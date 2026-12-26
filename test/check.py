"""Runs every query of the dashboard in a real Grafana, and compares the counters with requests we sent."""
import json
import math
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

G, P, M = "http://localhost:3000", "http://localhost:9090", "http://localhost:5001"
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


def values(title, legend=None, start="now-4m"):
    """All the values that one panel receives from Grafana."""
    out = []
    for p in D["panels"]:
        for t in p.get("targets", []):
            if p["title"] != title or legend not in (None, t["legendFormat"]):
                continue
            q = {"refId": "A", "datasource": {"uid": "prometheus"}, "instant": t["instant"], "range": t["range"], "legendFormat": t["legendFormat"], "intervalMs": 5000, "maxDataPoints": 200}
            q["expr"] = t["expr"].replace("$job", ".*").replace("$instance", ".*").replace("$__range", "10m")
            f = call(G + "/api/ds/query", {"from": start, "to": "now", "queries": [q]})["results"]["A"]
            assert not f.get("error"), f["error"]
            out += [x for fr in f.get("frames", []) for c in fr["data"]["values"][1:] for x in c if x is not None and not math.isnan(x)]
    return out


def panels():
    bad = 0
    for p in D["panels"]:
        for t in p.get("targets", []):
            v = values(p["title"], t["legendFormat"])
            bad += not v
            print("ok  " if v else "BAD ", p["title"], "|", t["legendFormat"], "| last", round(v[-1], 4) if v else None)
    return bad


def trace_errors():
    real, shown = prom("sum(last_over_time(mlflow_trace_ingestion_server_errors_total[10m]))"), values("Trace errors")
    print("trace errors: server", real, "| dashboard", shown)
    assert real >= 4 and shown == [real]


if MODE == "normal":
    assert prom('up{job="other"}') == 0 and values("Server") == [1], "a dead target of another job changes the Server panel"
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
    trace_errors()
if MODE == "down":
    for _ in range(12):
        if prom('min(up{job="mlflow"})') == 0:
            break
        time.sleep(5)
    assert prom('min(up{job="mlflow"})') == 0 and values("Server") == [0]
    trace_errors()
    time.sleep(30)
    print("while down: requests", values("Requests"), "| server errors", values("Server errors"))
    assert values("Requests") == [] and values("Server errors") == []
if MODE == "restarted":
    peak = max(values("Errors by method and status", start="now-50s"))
    print("old 404 counter", prom('sum(mlflow_http_request_total{status="404"})'), "| highest error rate after the restart", peak)
    assert values("Server") == [1] and peak < 3
print("ALL OK", MODE)
