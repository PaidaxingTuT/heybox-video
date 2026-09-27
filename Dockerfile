FROM mcr.microsoft.com/playwright/python:v1.60.0-noble

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt \
    && python -m playwright install chromium

COPY backend /app/backend
COPY frontend /app/frontend

WORKDIR /app/backend

ENV PYTHONUNBUFFERED=1
ENV HEYBOX_HOST=0.0.0.0
ENV HEYBOX_PORT=9003
ENV HEYBOX_BROWSER_BACKEND=playwright
ENV HEYBOX_HEADLESS=true

EXPOSE 9003

CMD ["python", "main.py"]
