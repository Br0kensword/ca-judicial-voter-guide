FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Output goes to /output, which callers mount to ../site/data
ENTRYPOINT ["python", "pipeline.py"]
CMD []
