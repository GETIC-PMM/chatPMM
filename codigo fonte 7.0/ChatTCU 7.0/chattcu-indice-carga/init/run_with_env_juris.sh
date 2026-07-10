#!/bin/sh
# Script para executar o processamento de jurisprudência
export $(xargs -0 < /proc/1/environ)
cd /app

# Log do início da execução
echo "[$(date)] [JURIS] Iniciando execução..." >> /var/log/cron_ativo.log

# Executa o script e captura o tempo
START_TIME=$(date +%s)
PYTHONPATH=/app python3 -m src.scripts.jurisprudencia_indice_completo
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

# Log do fim da execução
echo "[$(date)] [JURIS] script: $DURATION segundos." >> /var/log/cron_ativo.log
echo "[$(date)] [JURIS] Rodou o script completo" >> /var/log/cron_ativo.log
