# 📋 GUIA COMPLETO - Monitoramento de Cron Jobs ChatTCU

## 🎯 RESUMO DO SETUP
✅ **Setup de cron jobs implementado e funcionando com sucesso!**

### Status Atual:
- ✅ Serviço cron ativo no container Docker
- ✅ Job de teste executando a cada minuto
- ✅ Scripts de produção configurados e testados
- ✅ Logs funcionando corretamente
- ✅ Scripts de monitoramento criados

---

## 🕐 CRONOGRAMA DE EXECUÇÕES

### Jobs de Teste:
- **Sinal de vida**: A cada minuto (confirma que cron está ativo)
- **Normas (teste)**: Todo dia às 16:25
- **Jurisprudência (teste)**: Todo dia às 16:40

### Jobs de Produção:
- **Quinta-feira**:
  - 22:00 - Script de Normas
  - 23:00 - Script de Jurisprudência
- **Sexta-feira**:
  - 08:00 - Script de Normas
  - 08:30 - Script de Jurisprudência

### Manutenção:
- **Limpeza de logs**: 1º dia de Jan/Abr/Jul/Out às 00:00

---

## 🔧 COMANDOS DE MONITORAMENTO

### 1. Monitoramento Completo:
```bash
# Execute dentro do container ou copie o script para o host
docker exec chattcu-indice-carga bash /app/init/monitor_cron.sh
```

### 2. Verificar Status Rápido:
```bash
# Status do serviço cron
docker exec chattcu-indice-carga service cron status

# Últimas atividades (5 linhas)
docker exec chattcu-indice-carga tail -5 /var/log/cron_ativo.log
```

### 3. Acompanhar em Tempo Real:
```bash
# No host (fora do container)
./watch_cron.sh

# Ou diretamente:
docker exec chattcu-indice-carga tail -f /var/log/cron_ativo.log
```

### 4. Verificar Cron Jobs Ativos:
```bash
docker exec chattcu-indice-carga crontab -l
```

---

## 📝 ARQUIVOS DE LOG

### Principais Logs:
- `/var/log/cron_ativo.log` - Log principal com atividades e execuções
- `/var/log/syslog` - Logs do sistema (quando disponível)

### Formato dos Logs:
```
Cron ativo: Fri Jun  6 16:55:02 UTC 2025
[2025-06-06 16:46:47] [NORMAS] Iniciando execução...
[2025-06-06 16:46:47] [NORMAS] script: 100.71 segundos.
[2025-06-06 16:46:47] [NORMAS] Rodou o script completo
```

---

## 🛠️ SCRIPTS DISPONÍVEIS

### No Container (`/app/init/`):
- `monitor_cron.sh` - Monitoramento completo
- `run_with_env_normas.sh` - Execução de normas
- `run_with_env_juris.sh` - Execução de jurisprudência

### No Host:
- `watch_cron.sh` - Acompanhamento em tempo real

---

## 🚨 TROUBLESHOOTING

### Se o cron não estiver funcionando:
```bash
# Verificar se o serviço está rodando
docker exec chattcu-indice-carga service cron status

# Reiniciar se necessário
docker exec chattcu-indice-carga service cron restart

# Verificar se o crontab está instalado
docker exec chattcu-indice-carga crontab -l
```

### Se não houver logs:
```bash
# Verificar se o arquivo de log existe
docker exec chattcu-indice-carga ls -la /var/log/cron_ativo.log

# Verificar permissões
docker exec chattcu-indice-carga ls -la /var/log/
```

### Teste Manual:
```bash
# Testar script de normas manualmente
docker exec chattcu-indice-carga /app/init/run_with_env_normas.sh

# Testar script de jurisprudência manualmente
docker exec chattcu-indice-carga /app/init/run_with_env_juris.sh
```

---

## 📊 MÉTRICAS DE SUCESSO

### ✅ Indicadores Positivos:
- Logs sendo atualizados a cada minuto
- Scripts executando nos horários programados
- Tempo de execução sendo registrado
- Sem erros nos logs do cron

### ⚠️ Sinais de Alerta:
- Logs pararam de ser atualizados
- Scripts falhando ou travando
- Tempos de execução muito longos
- Erros no status do serviço cron

---

## 💡 PRÓXIMOS PASSOS

1. **Monitorar** as execuções de teste às 16:25 e 16:40
2. **Verificar** as execuções de produção na quinta e sexta
3. **Analisar** os tempos de execução para otimização
4. **Considerar** alertas automáticos por email/webhook
5. **Avaliar** a necessidade de logs mais detalhados

---

## 📞 COMANDOS ÚTEIS DE EMERGÊNCIA

```bash
# Para o container
docker stop chattcu-indice-carga

# Inicia o container
docker start chattcu-indice-carga

# Rebuild completo se necessário
docker-compose down && docker-compose build && docker-compose up -d

# Backup dos logs
docker cp chattcu-indice-carga:/var/log/cron_ativo.log ./backup_cron_$(date +%Y%m%d).log
```

---

**🎉 SETUP CONCLUÍDO COM SUCESSO!**

Data de implementação: 6 de Junho de 2025
Tempo total de execução validado: ~100 segundos (script normas)
Status: ✅ OPERACIONAL
