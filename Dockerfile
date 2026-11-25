FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home ward
COPY webapp/*.py webapp/*.sql ./
COPY webapp/templates ./templates
COPY webapp/static ./static
USER ward
CMD ["sh","-c","python init_db.py && exec gunicorn --bind 0.0.0.0:8000 --workers 2 app:app"]
