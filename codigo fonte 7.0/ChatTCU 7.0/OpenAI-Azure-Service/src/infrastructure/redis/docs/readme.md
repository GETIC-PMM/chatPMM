# Redis Stack Local - Chat Stop
## Visão Geral
O **RedisClient** atua como listener do canal `CHAT_STOP_CHANNEL`, recebendo mensagens de cancelamento de tasks de chat via pub/sub.

## Comando Docker

```bash
docker run -d \
    --name redis-stack-local \
    -p 6379:6379 \
    -p 8001:8001 \
    redis/redis-stack:latest
```

## Configuração Local

Certifique-se de que as credenciais estão comentadas em `redis_chattcu.py`:

```python
redis_url = "localhost"
redis_password = ""
redis_port = int(6379)
```

## Acesso ao Redis Insight

Interface web integrada no Redis Stack:

```
http://localhost:8001/redis-stack/browser
```

## Fluxo de Funcionamento

```
Client
    ↓
POST /abortChatcorrelation_uuid (correlacao_chamada_id)
    ↓
Backend Python (publica no canal CHAT_STOP_CHANNEL)
    ↓
RedisClient (listener em thread separada)
    ↓
ChatStop.cancela_task() (cancela tasks registradas)
```

## Verificação

No Redis Insight, verifique:
- **Keys**: Sem persistência (apenas pub/sub)
- **Channels**: `CHAT_STOP_CHANNEL` ativo durante execução
- **Monitor**: Visualize mensagens em tempo real

**Obs.:** Redis Stack já inclui RedisInsight integrado na porta 8001.

## Diagrama

![Diagrama](./assets/diagrama-redis-chatsop.png)
