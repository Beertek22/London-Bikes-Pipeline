FROM kestra/kestra:latest

USER root

RUN apt-get update && apt-get install -y python3 python3-pip python3-venv && \
    python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip && \
    /opt/venv/bin/pip install \
        google-cloud-storage \
        google-cloud-bigquery \
        pandas \
        pyarrow \
        requests \
        loguru \
        dbt-bigquery==1.8.0

ENV PATH="/opt/venv/bin:$PATH"

USER kestra