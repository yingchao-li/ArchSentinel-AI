FROM python:3.13-slim
WORKDIR /workspace
COPY apps/api /workspace/apps/api
COPY demo /workspace/demo
COPY benchmarks /workspace/benchmarks
RUN pip install --no-cache-dir /workspace/apps/api
WORKDIR /workspace/apps/api
EXPOSE 8000
CMD ["uvicorn", "archsentinel.main:app", "--host", "0.0.0.0", "--port", "8000"]

