FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 APP_MODE=demo
ARG REQUIREMENTS=requirements.txt
COPY requirements*.txt ./
RUN python -m pip install --no-cache-dir -r "$REQUIREMENTS" && useradd --create-home appuser
COPY --chown=appuser:appuser . .
USER appuser
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health',timeout=3)"
CMD ["python","-m","streamlit","run","ui/app.py","--server.address=0.0.0.0","--server.port=8501","--server.headless=true"]
