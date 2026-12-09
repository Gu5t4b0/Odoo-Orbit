FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY VERSION *.py ./
COPY web ./web
RUN useradd --system orbit
USER orbit
ENV PYTHONUNBUFFERED=1 ORBIT_HOST=0.0.0.0
EXPOSE 8000
CMD ["python", "server.py"]
