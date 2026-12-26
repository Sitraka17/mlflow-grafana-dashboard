ARG MLFLOW=3.19.0
FROM python:3.12-slim
ARG MLFLOW
RUN pip install --no-cache-dir "mlflow==${MLFLOW}" prometheus-flask-exporter==0.23.2
WORKDIR /mlflow
COPY traffic.py /traffic.py
EXPOSE 5000
CMD ["mlflow", "server", "--host", "0.0.0.0", "--port", "5000", "--backend-store-uri", "sqlite:////mlflow/mlflow.db", "--artifacts-destination", "/mlflow/artifacts", "--allowed-hosts", "*", "--expose-prometheus", "/mlflow/metrics"]
