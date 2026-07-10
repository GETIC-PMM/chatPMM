#!/bin/bash
set -e

# Inicia o cron em background
cron &

# Aguarda um pouco para garantir que o cron iniciou
sleep 2

# Inicia o uvicorn
echo "Iniciando uvicorn..."
exec uvicorn src.app:app --host 0.0.0.0 --port 8400