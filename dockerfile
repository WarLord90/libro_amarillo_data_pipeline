# ---------- BASE ----------
FROM python:3.12-slim

# ---------- CONFIGURACIÓN ----------
# Establecer directorio de trabajo
WORKDIR /app

# Copiar los archivos de requerimientos
COPY requirements.txt .

# Instalar dependencias
RUN pip install --no-cache-dir -r requirements.txt

# Copiar todo el proyecto al contenedor
COPY . .

# Crear carpetas necesarias (por si no existen)
RUN mkdir -p data outputs

# Variables de entorno (por seguridad)
ENV PYTHONUNBUFFERED=1

# ---------- COMANDO DE EJECUCIÓN ----------
# Cambia main.py si tu archivo principal tiene otro nombre
CMD ["python", "main.py"]
