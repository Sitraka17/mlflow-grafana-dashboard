"""Sends 4 valid OTLP requests. Used while the database is broken, so all 4 must fail."""
import os
import time

import requests
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

for _ in range(4):
    m = ExportTraceServiceRequest()
    s = m.resource_spans.add().scope_spans.add().spans.add()
    s.trace_id, s.span_id, s.name = os.urandom(16), os.urandom(8), "test"
    s.start_time_unix_nano = time.time_ns()
    s.end_time_unix_nano = s.start_time_unix_nano + 1000
    r = requests.post("http://mlflow:5000/v1/traces", m.SerializeToString(), headers={"Content-Type": "application/x-protobuf", "x-mlflow-experiment-id": "1"}, timeout=20)
    print("trace while broken:", r.status_code)
