FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1

WORKDIR /app

COPY ML_Backend/requirements.txt /app/ML_Backend/requirements.txt
RUN pip install --upgrade pip && \
    pip install -r /app/ML_Backend/requirements.txt

COPY ML_Backend/app.py ML_Backend/features.py ML_Backend/ai_diagnostics.py ML_Backend/science_catalog.py ML_Backend/pdf_report.py ML_Backend/cv_advanced.py ML_Backend/research_assistant.py /app/ML_Backend/
COPY ML_Backend/models/ /app/ML_Backend/models/
COPY Frontend/ /app/Frontend/
COPY Animations/ /app/Animations/
COPY Blender_Models/*.blend /app/Blender_Models/
COPY Blender_Models/Animations/*.blend /app/Blender_Models/Animations/

RUN mkdir -p /app/ML_Backend/uploads

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; p = os.environ.get('PORT', '5000'); urllib.request.urlopen(f'http://127.0.0.1:{p}/health', timeout=3)" || exit 1

CMD ["sh", "-c", "gunicorn --chdir ML_Backend --bind 0.0.0.0:${PORT:-5000} --workers ${WEB_CONCURRENCY:-1} --threads ${GUNICORN_THREADS:-2} --timeout 120 app:app"]
