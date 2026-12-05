FROM python:3.13.18-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=60 -r requirements.txt
COPY . .
ENV PYTHONPATH=src
CMD ["sh", "-c", "python -m pytest -q && python -m voiceaudit.cli && python -m voiceaudit.evaluate"]
