# Infra ENXUTA do ChatTCU

Bicep simplificado para subir **só o que o backend precisa** numa subscription
Azure própria, sem as amarras do ambiente do TCU (private endpoints, locks,
policies, VNet privada e APIM foram removidos; acesso público habilitado).

## O que este Bicep cria

| Recurso | Para quê |
|---|---|
| Azure OpenAI + deployments (gpt-4o, embeddings) | LLM e vetorização |
| Azure AI Search | busca / RAG (populado depois pela *carga*) |
| Cosmos DB (MongoDB) | histórico de conversas e agentes |
| Storage Account + container `documentos` | arquivos |
| Redis (Basic C0) | cache / mensageria / auth |
| Key Vault | cofre dos segredos (já preenchido) |
| Log Analytics + Application Insights | telemetria |

Ao final, ele **grava no Key Vault** os segredos com os nomes que o backend lê
(`AZURE-COSMOS-CONNECT-STR`, `AZURE-SEARCH-DOCS-*`, `AZURE-BLOB-STG-*`,
`APIM-OPENAI-API-*`, etc.), então o backend só precisa saber a URL do Key Vault.

---

## Pré-requisitos

- **Azure CLI** instalado e logado: `az login`
- Assinatura selecionada: `az account set --subscription <ID_DA_SUB>`
- Cota de Azure OpenAI liberada na região (verifique em *Quotas* no portal).

> Nunca usou Bicep? Ele é a linguagem de "infra como código" da Azure. Você
> descreve os recursos num arquivo `.bicep` e o comando `az deployment` cria tudo.
> Não precisa instalar nada além do Azure CLI (ele já traz o Bicep embutido).

---

## Passo a passo

### 1. (Recomendado) Validar o arquivo antes

```bash
cd "infra-enxuta"
az bicep build --file main.bicep      # compila e aponta erros de sintaxe
```

### 2. Criar o Resource Group

```bash
az group create --name rg-chattcu --location eastus
```

### 3. Descobrir seu Object ID (para ler os segredos do Key Vault)

```bash
az ad signed-in-user show --query id -o tsv
```

Cole o valor em `main.bicepparam` no campo `backendPrincipalId` (ou passe via
linha de comando, veja abaixo).

### 4. Pré-visualizar o que será criado (dry-run)

```bash
az deployment group what-if \
  --resource-group rg-chattcu \
  --parameters main.bicepparam
```

### 5. Fazer o deploy de verdade

```bash
az deployment group create \
  --name chattcu-infra \
  --resource-group rg-chattcu \
  --parameters main.bicepparam \
  --parameters backendPrincipalId=$(az ad signed-in-user show --query id -o tsv)
```

O deploy leva alguns minutos (OpenAI e Cosmos são os mais lentos). Ao final,
ele imprime as **saídas** (`outputs`) com as URLs.

### 6. Pegar as saídas depois (se precisar)

```bash
az deployment group show \
  --resource-group rg-chattcu \
  --name chattcu-infra \
  --query properties.outputs
```

---

## Ligando o backend a essa infra

No `.env` do backend (`OpenAI-Azure-Service`), com `PROFILE=dev`, o essencial é:

```
PROFILE=dev
AZURE_KEYVAULT_URL=<output AZURE_KEYVAULT_URL>
```

O backend lê o resto dos segredos direto do Key Vault via `DefaultAzureCredential`
(por isso o `backendPrincipalId` precisa ter a role *Key Vault Secrets User*, que
este Bicep concede automaticamente quando você informa o Object ID).

As variáveis de **auth** (que casam com os Apps `chattcu-browser` e `chattcu-api`
que você já criou) você preenche no `.env`:

```
TENANT_ID=<seu tenant>
CHATTCU_BACK_CLIENT_ID=<client id do App chattcu-api>
CHATTCU_BACK_CLIENT_SECRET=<secret do App chattcu-api>
# PYJWT_CONFIGS.jwks_url -> https://login.microsoftonline.com/<TENANT_ID>/discovery/v2.0/keys
# audience -> client id do chattcu-api
# AUTHORIZATED_FRONTENDS -> client id do chattcu-browser
```

---

## Avisos importantes

- **Sem APIM:** o backend foi originalmente feito para falar com o Azure OpenAI
  através de um APIM. Aqui apontamos direto para o Azure OpenAI. As variáveis
  `APIM-OPENAI-API-BASE/KEY` recebem o endpoint/chave diretos. Se o backend usar
  rotas específicas do APIM, pode ser necessário pequeno ajuste no código.
- **Nomes dos deployments:** os agentes/modelos ficam configurados no Cosmos DB.
  Garanta que o `deployment_name` cadastrado lá bata com os nomes criados aqui
  (`gpt-4o`, `text-embedding-3-large`) — ou ajuste um dos dois.
- **Cota do OpenAI:** se o deploy falhar em `openAiDeploys`, é cota. Reduza
  `capacity` no `.bicepparam` ou troque a região.
- **Custo/segurança:** acesso público está habilitado para facilitar o primeiro
  deploy. Para produção, reintroduza rede privada/endpoints.
- **Redis SSL:** `enableNonSslPort: false` (só porta 6380 TLS). Ajuste a
  connection string do backend de acordo.
