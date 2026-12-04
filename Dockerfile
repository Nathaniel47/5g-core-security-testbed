# Demo only (replays saved results). The lab itself is not run from this image.
FROM python:3.11-slim
WORKDIR /app
COPY dashboard/requirements.txt dashboard/requirements.txt
RUN pip install --no-cache-dir -r dashboard/requirements.txt
COPY dashboard dashboard
COPY .streamlit .streamlit
COPY data/dataset.parquet data/dataset.parquet
COPY results results
EXPOSE 8501
CMD ["streamlit", "run", "dashboard/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
