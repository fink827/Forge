FROM python:3.12-slim
# `import cadquery` loads OCP and all of VTK (including its OpenGL/UI rendering modules), which
# link X11/GL client libraries even though FORGE never opens a window. This is the set
# CadQuery's own container images install.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 libegl1 libglu1-mesa libglib2.0-0 libx11-6 libxext6 libxrender1 libxcursor1 \
        libxft2 libxinerama1 libxfixes3 libxi6 libsm6 libice6 libfontconfig1 libfreetype6 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY forge ./forge
# Fail the image build (not the first request) if a shared library is missing, and prove the
# kernel can build and mesh a part.
RUN FORGE_DB=/tmp/smoke.db python -c "import forge.api; from forge.engine import build_design; \
from forge.spec import default_spec; b = build_design(default_spec('wheel')); \
print('smoke ok', round(b['analysis']['totals']['volume_mm3'], 1))" && rm -f /tmp/smoke.db
ENV FORGE_DB=/data/forge.db PYTHONUNBUFFERED=1
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=25s --start-period=40s CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=20).status==200 else 1)"
CMD ["python", "-m", "uvicorn", "forge.api:app", "--host", "0.0.0.0", "--port", "8000"]
