#!/bin/sh
# Script para executar o processamento de normas
export $(xargs -0 < /proc/1/environ)
cd /app

# Log do início da execução
echo "[$(date)] [APG_CONECTA] Iniciando execução..." >> /var/log/cron_ativo.log

# Executa o script e captura o tempo
START_TIME=$(date +%s)
PYTHONPATH=/app python3 -m src.scripts.agp_conecta_indice_completo
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

# Log do fim da execução
echo "[$(date)] [APG_CONECTA] script: $DURATION segundos." >> /var/log/cron_ativo.log
echo "[$(date)] [APG_CONECTA] Rodou o script completo" >> /var/log/cron_ativo.log
