🧩 1️⃣ Verifica estructura final

Antes de subir, confirma que tu carpeta contiene al menos esto:

proyecto_auditoria_vla/
├── data/
├── outputs/
├── .env              ❌ (NO se sube)
├── .env.example      ✅
├── .gitignore        ✅
├── .dockerignore     ✅
├── Dockerfile        ✅
├── requirements.txt  ✅
├── main.py           ✅
└── README.md         ✅ (puedes crearlo con echo)

🧩 2️⃣ Inicializa el repositorio local

Abre la terminal en la carpeta del proyecto y ejecuta:

echo "# libro_amarillo_data_pipeline" >> README.md
git init
git add .
git commit -m "first commit - auditoría libro amarillo"


💡 Esto incluye todos tus archivos (menos los que están en .gitignore).

🧩 3️⃣ Crea el repositorio en GitHub

Ya lo tienes con este nombre:
👉 WarLord90/libro_amarillo_data_pipeline

Así que ahora simplemente conecta el remoto y sube todo:

git branch -M main
git remote add origin git@github.com:WarLord90/libro_amarillo_data_pipeline.git
git push -u origin main

🧩 4️⃣ Verifica

Abre en tu navegador:
🔗 https://github.com/WarLord90/libro_amarillo_data_pipeline

Y deberías ver todos tus archivos (excepto el .env, claro 😎).

🧠 Extra Jedi Tip

Cuando lo descargues en tu máquina de escritorio, solo deberás ejecutar:

git clone git@github.com:WarLord90/libro_amarillo_data_pipeline.git
cd libro_amarillo_data_pipeline
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt


y crear tu propio .env local copiando el .env.example.

¿Quieres que te deje también un README.md profesional (en formato GitHub), con emojis, instrucciones para ejecutar el script y correrlo con Docker?
Así tu repo queda listo para presumirlo 👨‍💻🚀

Tú dijiste:
dame el readme por favor
ChatGPT Plus

Excelente 🔥 — aquí tienes un README.md profesional, con formato listo para GitHub, badges, emojis, y pasos claros para ejecución tanto local como en Docker 👇

# 📘 Libro Amarillo Data Pipeline

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-yellow?logo=pandas)
![SQL%20Server](https://img.shields.io/badge/SQL%20Server-ODBC-orange?logo=microsoftsqlserver)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker)
![License](https://img.shields.io/badge/License-MIT-green)

---

### 🔍 Overview

**Libro Amarillo Data Pipeline** is a data validation and auditing tool designed to compare Excel records (Libro Amarillo) against SQL Server data.  
It identifies discrepancies, missing records, and generates a clear comparison report in Excel format.

This project is part of an internal data auditing workflow, built with **Python**, **Pandas**, and **pyodbc**, and fully containerized for reproducibility via **Docker**.

---

## ⚙️ Features

- 📊 Reads and normalizes Excel data automatically  
- 🗄️ Connects securely to SQL Server using environment variables (.env)  
- 🔍 Detects “NO IDENTIFICADO” records and validates them against the database  
- 🔗 Merges and compares both datasets side-by-side  
- 💾 Exports results to `outputs/comparativo_lado_a_lado.xlsx`  
- 🐳 Fully Docker-ready (runs anywhere)

---

## 📂 Project Structure



libro_amarillo_data_pipeline/
├── data/
│ └── data.xlsx
├── outputs/
│ └── comparativo_lado_a_lado.xlsx
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── requirements.txt
├── main.py
└── README.md


---

## 🧩 Environment Setup

### 1️⃣ Create your `.env` file
Copy `.env.example` and fill in your actual credentials:

```bash
DB_DRIVER=ODBC Driver 17 for SQL Server
DB_SERVER=10.100.102.7\LUMODBPROD22
DB_NAME=dbLumoSys
DB_USER=your_user
DB_PASS=your_password


⚠️ Never commit your .env file — it’s ignored by .gitignore.

2️⃣ Install dependencies (local setup)
python -m venv venv
venv\Scripts\activate      # On Windows
# source venv/bin/activate # On Linux/Mac
pip install -r requirements.txt

▶️ Run the project
python main.py


The script will:

Load and clean data/data.xlsx

Extract “NO IDENTIFICADO” records

Query SQL Server for matching serials

Generate the comparison Excel file in /outputs

🐳 Run with Docker

Build and run the container:

docker build -t libro_amarillo_data_pipeline .
docker run --rm -v %cd%/outputs:/app/outputs libro_amarillo_data_pipeline


On Linux/Mac:

docker run --rm -v $(pwd)/outputs:/app/outputs libro_amarillo_data_pipeline

🧠 Tech Stack
Tool	Purpose
Python 3.12	Main language
Pandas	Data processing
PyODBC	SQL Server connection
dotenv	Environment variable management
Docker	Containerization
📝 License

This project is licensed under the MIT License — feel free to use and modify it.

💬 Author

Javier Jaimes Ruiz
GitHub: WarLord90

🚀 “Data speaks louder when it’s clean.”


---

¿Quieres que te genere también la versión en español del README (manteniendo el formato, solo traducido)?  
Así puedes poner las dos secciones en el repo (`README.md` en inglés y `README_ES.md` en español).