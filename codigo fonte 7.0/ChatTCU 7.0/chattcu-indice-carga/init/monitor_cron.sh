#!/bin/bash
# Script para monitorar a execução dos cron jobs do ChatTCU

echo "=== MONITORAMENTO DE CRON JOBS - $(date) ==="
echo ""

# Verifica se o serviço cron está rodando
echo "🔧 Status do serviço cron:"
service cron status
echo ""

# Mostra as últimas atividades do cron
echo "⏰ Últimas atividades do cron (últimas 10 linhas):"
if [ -f /var/log/cron_ativo.log ]; then
    tail -10 /var/log/cron_ativo.log
    echo ""
    echo "📊 Total de execuções hoje:"
    TODAY=$(date +%Y-%m-%d)
    grep "$TODAY" /var/log/cron_ativo.log | wc -l || echo "0"
else
    echo "❌ Log de atividade não encontrado"
fi
echo ""

# Lista os cron jobs ativos
echo "📅 Cron jobs configurados:"
crontab -l | grep -v "^#" | grep -v "^$" || echo "Nenhum cron job ativo encontrado"
echo ""

# Mostra próximas execuções (aproximadas)
echo "⏭️ Próximas execuções programadas para hoje:"
CURRENT_HOUR=$(date +%H)
CURRENT_MIN=$(date +%M)
echo "   - Teste (a cada minuto): próxima em $(( 60 - $(date +%S) )) segundos"
if [ $CURRENT_HOUR -lt 16 ] || ([ $CURRENT_HOUR -eq 16 ] && [ $CURRENT_MIN -lt 25 ]); then
    echo "   - Normas (teste): hoje às 16:25"
fi
if [ $CURRENT_HOUR -lt 16 ] || ([ $CURRENT_HOUR -eq 16 ] && [ $CURRENT_MIN -lt 40 ]); then
    echo "   - Jurisprudência (teste): hoje às 16:40"
fi
echo ""

# Verifica logs de execução dos scripts principais
echo "📝 Verificando logs de execução dos scripts:"

# Procura por logs recentes nos últimos arquivos de log do sistema
echo "   - Logs recentes de execução de scripts:"
if [ -f /var/log/syslog ]; then
    grep -i "normas\|juris" /var/log/syslog 2>/dev/null | tail -3 || echo "     Nenhum log recente encontrado no syslog"
else
    echo "     Syslog não disponível"
fi

# Verifica se há logs específicos de execução
if [ -f /var/log/normas_execution.log ]; then
    echo "   - Script Normas (últimas 3 linhas):"
    tail -3 /var/log/normas_execution.log | sed 's/^/     /'
fi

if [ -f /var/log/juris_execution.log ]; then
    echo "   - Script Jurisprudência (últimas 3 linhas):"
    tail -3 /var/log/juris_execution.log | sed 's/^/     /'
fi

# Verifica processos relacionados ao Python em execução
echo ""
echo "🐍 Processos Python ativos:"
ps aux | grep python | grep -v grep | wc -l | xargs echo "   Processos Python em execução:"

echo ""
echo "💾 Uso do disco (diretórios importantes):"
du -sh /var/log/ 2>/dev/null | sed 's/^/   /'
du -sh /app/ 2>/dev/null | sed 's/^/   /'

echo ""
echo "=== FIM DO MONITORAMENTO ==="
