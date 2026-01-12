FROM --platform=linux/amd64 python:3.9-alpine

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY prober.py .

EXPOSE 9081

CMD ["python", "prober.py"]