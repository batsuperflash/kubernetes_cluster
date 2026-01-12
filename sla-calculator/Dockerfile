FROM --platform=linux/amd64 python:3.9-alpine

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY sla_calculator.py .

EXPOSE 8080

CMD ["python", "sla_calculator.py"]