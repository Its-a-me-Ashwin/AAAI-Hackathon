FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY backend/archive.json backend/archive.py backend/gpt.py backend/deck.py ./backend/
COPY utils/ucb.py ./utils/
COPY static ./static/
COPY templates ./templates/
USER 10001
EXPOSE 5000
CMD ["sh", "-c", "exec gunicorn --no-control-socket --bind 0.0.0.0:${PORT:-5000} --workers 2 --threads 4 app:app"]
