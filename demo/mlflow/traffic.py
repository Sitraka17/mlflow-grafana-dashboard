"""Small fake activity for the demo: training runs, wrong ids and GenAI traces."""
import math
import os
import random
import time

import mlflow
import requests

URL = os.environ.get("MLFLOW_TRACKING_URI", "http://mlflow:5000")
mlflow.set_tracking_uri(URL)


@mlflow.trace(span_type="RETRIEVER")
def search(question):
    time.sleep(random.uniform(0.005, 0.03))
    return ["document " * random.randint(20, 400)]


@mlflow.trace(span_type="LLM")
def answer(question, documents):
    time.sleep(random.uniform(0.02, 0.1))
    return "word " * random.randint(10, 300)


@mlflow.trace(span_type="AGENT")
def agent(question):
    return answer(question, search(question))


def train():
    with mlflow.start_run():
        mlflow.log_params({"depth": random.randint(2, 9), "rate": 0.1})
        for step in range(random.randint(2, 6)):
            mlflow.log_metric("loss", random.random(), step=step)


start = time.time()
while True:
    try:
        mlflow.set_experiment("demo")
        wave = 1 + math.sin((time.time() - start) / 45)  # busy and quiet moments
        for _ in range(1 + int(2 * wave)):
            train()
        for _ in range(1 + int(3 * wave)):
            agent("What is in this document?")
        if random.random() < 0.4:
            requests.get(f"{URL}/api/2.0/mlflow/runs/get", params={"run_id": "wrong"}, timeout=5)
    except Exception as error:  # keep going when the server is stopped
        print("traffic:", error, flush=True)
    time.sleep(1)
