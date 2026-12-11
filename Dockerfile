FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements.txt

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home --shell /usr/sbin/nologin app
COPY --chown=app:app . .
RUN mkdir -p log pdf png backup \
    && chown -R app:app /app/log /app/pdf /app/png /app/backup

USER app

EXPOSE 8080

CMD ["python", "web/project-bottle.py"]
