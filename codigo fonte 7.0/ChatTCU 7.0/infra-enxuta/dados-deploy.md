# Dados do deploy — ChatTCU infra-enxuta (Prefeitura de Mossoró)

> Referência dos recursos criados. NÃO comitar este arquivo em repositório público.
> As CHAVES (keys/secrets) não ficam aqui — pegue-as com os comandos ao final,
> depois que o deploy terminar.

## Identidade / contexto

| Item | Valor |
|---|---|
| Subscription ID | `1b07e401-59ae-4e11-a0bb-70c47493de98` |
| Tenant ID | `be5b0aff-9b95-4525-a0c4-efb01e59e9dd` |
| Domínio do tenant | `prefeiturademossoro.com.br` |
| Resource Group | `rg-chattcu` |
| Região | `eastus` |
| Meu Object ID (lê o Key Vault) | `6f718ea6-8f60-466c-ab36-f4e482b850e2` |
| Sufixo dos recursos | `dlnd5pjqqtoey` |

## Recursos criados

| Recurso | Nome | Endpoint / referência |
|---|---|---|
| Key Vault | `kv-chattcu-dlnd5p` | `https://kv-chattcu-dlnd5p.vault.azure.net/` |
| Azure OpenAI | `chattcu-openai-dlnd5pjqqtoey` | `https://chattcu-openai-dlnd5pjqqtoey.openai.azure.com/` |
| AI Search | `srch-chattcu-dlnd5pjqqtoey` | `https://srch-chattcu-dlnd5pjqqtoey.search.windows.net` |
| Cosmos (MongoDB) | `cosmos-chattcu-dlnd5pjqqtoey` | `cosmos-chattcu-dlnd5pjqqtoey.mongo.cosmos.azure.com:10255` |
| Storage Account | `stchattcudlnd5pjq` | container de blobs: `documentos` |
| Redis | `redis-chattcu-dlnd5pjqqtoey` | `redis-chattcu-dlnd5pjqqtoey.redis.cache.windows.net:6380` (TLS) |
| Application Insights | `appi-chattcu` | — |
| Log Analytics | `log-chattcu` | — |

## Deployments de modelo (Azure OpenAI)

| Deployment | Modelo | Versão | SKU |
|---|---|---|---|
| `gpt-5-mini` | gpt-5-mini | 2025-08-07 | GlobalStandard (quota 500) |
| `text-embedding-3-large` | text-embedding-3-large | 1 | Standard (quota 350) |

> Obs: `gpt-4o` está descontinuado em eastus e `gpt-5.1` estava com quota 0.
> Usamos `gpt-5-mini` (GlobalStandard) e embeddings `text-embedding-3-large` (Standard).
> O `deployment_name` configurado no Cosmos (agentes) deve casar com `gpt-5-mini`.

## Service Principal do backend (lê o Key Vault dentro do k3s)

App Registration `chattcu-backend-sp`, com role **Key Vault Secrets User** em `kv-chattcu-dlnd5p`.

| Campo | Valor |
|---|---|
| AZURE_CLIENT_ID (appId) | `ecf1c399-142e-48a9-adcb-cf99b029adc7` |
| AZURE_CLIENT_SECRET (password) | `RBm8Q~VT4PdEO_5k~n2T5N8wJNQcfpgNddPjIcYk` |
| AZURE_TENANT_ID (tenant) | `be5b0aff-9b95-4525-a0c4-efb01e59e9dd` |

Comando para criar o secret no cluster (Fase B):
```bash
kubectl -n openai-azure create secret generic chattcu-azure-sp \
  --from-literal=AZURE_CLIENT_ID="ecf1c399-142e-48a9-adcb-cf99b029adc7" \
  --from-literal=AZURE_CLIENT_SECRET="RBm8Q~VT4PdEO_5k~n2T5N8wJNQcfpgNddPjIcYk" \
  --from-literal=AZURE_TENANT_ID="be5b0aff-9b95-4525-a0c4-efb01e59e9dd"
```

## Variáveis para o BACKEND (`.env.local` do OpenAI-Azure-Service)

```
AZURE_KEYVAULT_URL=https://kv-chattcu-dlnd5p.vault.azure.net/
TENANT_ID=be5b0aff-9b95-4525-a0c4-efb01e59e9dd
CHATTCU_BACK_CLIENT_ID=<client id do App chattcu-api>
CHATTCU_BACK_CLIENT_SECRET=<secret do App chattcu-api>
```
(o resto dos segredos o backend lê sozinho do Key Vault)

## Variáveis para a CARGA (`.env.local` do chattcu-indice-carga)

```
PROFILE=local
TEST_MODE=False
ENDPOINT=https://chattcu-openai-dlnd5pjqqtoey.openai.azure.com/
SEARCHSERVICE_DEV=srch-chattcu-dlnd5pjqqtoey
AZURE_COSMOS_CONNECT_STR=<pegar do Key Vault - ver abaixo>
API_VERSION=2023-12-01-preview
```

## App Registrations (Entra ID) — já criados por você

| App | Client ID |
|---|---|
| chattcu-browser (front) | `f53db3dd-e263-4730-a25c-3f61d1963638` |
| chattcu-api (back) | `227d78e7-d8ae-4dc5-82bb-65e66b7e46ff` |

Back endpoint (front aponta pra cá): `https://api.chattcu.mossoro.rn.gov.br`
Secret do chattcu-api: gerar em Entra ID > App registrations > chattcu-api > Certificates & secrets.

---

## Como pegar as CHAVES depois do deploy

```bash
# String de conexão do Cosmos (para a carga)
az keyvault secret show --vault-name kv-chattcu-dlnd5p \
  --name AZURE-COSMOS-CONNECT-STR --query value -o tsv

# Chave do Azure OpenAI
az keyvault secret show --vault-name kv-chattcu-dlnd5p \
  --name APIM-OPENAI-API-KEY --query value -o tsv

# Chave do AI Search
az keyvault secret show --vault-name kv-chattcu-dlnd5p \
  --name AZURE-SEARCH-DOCS-KEY --query value -o tsv

# Listar todos os segredos disponíveis
az keyvault secret list --vault-name kv-chattcu-dlnd5p --query "[].name" -o table
```
