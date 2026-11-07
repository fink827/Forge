FROM python:3.12-slim
# OpenCascade (OCP) needs a few X/GL shared libraries even when running headless.
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libxrender1 libxext6 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY forge ./forge
ENV FORGE_DB=/data/forge.db PYTHONUNBUFFERED=1
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=25s --start-period=40s CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=20).status==200 else 1)"
CMD ["python", "-m", "uvicorn", "forge.api:app", "--host", "0.0.0.0", "--port", "8000"]
