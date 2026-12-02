FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /workspace/backend

COPY backend/requirements.lock.txt ./

RUN python -m pip install --no-cache-dir -r requirements.lock.txt \
    && python -m pip check

COPY backend/ ./
COPY shared/ /workspace/shared/

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
