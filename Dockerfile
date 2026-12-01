FROM apache/airflow:2.10.5

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

USER airflow
RUN mkdir -p /opt/airflow/db \
    && pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" selenium pandas
