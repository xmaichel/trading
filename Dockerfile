FROM python:3.11-slim

WORKDIR /app

# Dependencias
RUN pip install --no-cache-dir dash==2.18.2 plotly==5.24.1 pandas==2.2.3 gunicorn==22.0.0

# Código
COPY modules/ modules/
COPY data/ data/
COPY app.py wsgi.py ./

# Puerto
EXPOSE 8050

# Con gunicorn para producción
CMD ["gunicorn", "--bind", "0.0.0.0:8050", "--workers", "2", "--timeout", "120", \
     "--access-logfile", "-", "--error-logfile", "-", \
     "wsgi:server"]
