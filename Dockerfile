FROM python:3.12-slim
WORKDIR /app
COPY pipeline.py .
COPY data/ data/
RUN mkdir output && chown -R 10001:10001 /app
USER 10001:10001
ENTRYPOINT ["python", "pipeline.py"]
