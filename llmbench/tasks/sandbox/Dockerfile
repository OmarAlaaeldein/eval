# Sandbox for tasks that run model-written Python: no network, scientific stack only.
FROM python:3.12-slim
RUN pip install --no-cache-dir numpy==2.2.* scipy==1.15.* matplotlib==3.10.*
ENV MPLBACKEND=Agg
WORKDIR /work
