# PAUSA da infra Azure — 2026-07-03

Para zerar o custo por hora, foram **APAGADOS** (com backup do que importava):

| Recurso apagado | Custo que gerava | O que foi preservado |
|---|---|---|
| AI Search `srch-chattcu-dlnd5pjqqtoey` | ~US$ 250/mês | Nada a preservar — tinha **zero índices** (carga nunca rodou) |
| Cosmos DB `cosmos-chattcu-dlnd5pjqqtoey` | ~US$ 140/mês (6×400 RU/s) | Dump completo em `backup-cosmos-2026-07-03/` (39 docs, inclui `modelos_llm` com o gpt-5.2-instant → gpt-5-mini) |
| Redis `redis-chattcu-dlnd5pjqqtoey` | ~US$ 16/mês | Nada — só cache |

**MANTIDOS** (custo ~zero parados): Key Vault (todos os segredos), Azure OpenAI
(+ deployments gpt-5-mini e text-embedding-3-large, cobrança só por token),
Storage `stchattcudlnd5pjq` (blobs), Log Analytics + App Insights, App
Registrations no Entra ID e o Service Principal `chattcu-backend-sp`.

O cluster RKE2 (na rede da Prefeitura) **não foi tocado** — o backend vai
crashloopar/errar enquanto o Cosmos não existir. Se quiser silenciar, no master
(172.16.10.156):

```bash
kubectl -n openai-azure scale deploy/chattcu-backend --replicas=0
```

---

## Como RETOMAR (na ordem)

### 1. Recriar Search + Cosmos + Redis (re-rodar o bicep, idempotente)

Os nomes voltam idênticos (sufixo é determinístico) e o bicep **regrava no Key
Vault** as chaves novas de Cosmos/Search/OpenAI automaticamente.

```bash
cd infra-enxuta
az deployment group create \
  --name chattcu-infra \
  --resource-group rg-chattcu \
  --parameters main.bicepparam \
  --parameters backendPrincipalId=$(az ad signed-in-user show --query id -o tsv)
```

### 2. Restaurar o Cosmos ANTES de subir o backend

Restaurar antes evita que as migrations rodem de novo e dupliquem os 33 modelos
(o backup inclui `migration_logs`, que faz o backend pular as migrations).

```bash
export COSMOS_CONN=$(az keyvault secret show --vault-name kv-chattcu-dlnd5p \
  --name AZURE-COSMOS-CONNECT-STR --query value -o tsv)
uv run restore_cosmos.py backup-cosmos-2026-07-03
```

### 3. Atualizar a senha NOVA do Redis no backend

O bicep **não** guarda a chave do Redis no Key Vault — ela fica no `.env.local`
(secret `chattcu-backend-env` do cluster). Pegar a nova:

```bash
az redis list-keys --name redis-chattcu-dlnd5pjqqtoey -g rg-chattcu \
  --query primaryKey -o tsv
```

Atualizar `OpenAI-Azure-Service/.env.local` (variável do Redis), recriar o
secret e reiniciar:

```bash
kubectl -n openai-azure delete secret chattcu-backend-env
kubectl -n openai-azure create secret generic chattcu-backend-env \
  --from-env-file=.env.local
kubectl -n openai-azure scale deploy/chattcu-backend --replicas=1
kubectl -n openai-azure rollout restart deploy/chattcu-backend
```

### 4. Conferir

```bash
curl -s https://api.chattcu.mossoro.rn.gov.br/api/health/check
```

Estado em que paramos (do handoff de 2026-07-03): front no ar, auth ok,
**envio de mensagem em ajuste (rebuild pendente)** e **carga das bases pendente**.
