# Deploy do backend ChatTCU no k3s da Prefeitura de Mossoró

Fluxo: build da imagem no Mac → `docker save` → importar no containerd do worker →
aplicar os manifestos. Sem registry (mesmo esquema que você usa no front).

Dentro do cluster, o backend NÃO usa `az login`: ele lê os segredos do Key Vault
via um **Service Principal** (Fase A). A config de auth/env vai em Secrets (Fase B).

---

## Fase A — Service Principal para o Key Vault (roda 1x, no Mac com az)

```bash
SUB=1b07e401-59ae-4e11-a0bb-70c47493de98
KV_ID="/subscriptions/$SUB/resourceGroups/rg-chattcu/providers/Microsoft.KeyVault/vaults/kv-chattcu-dlnd5p"

# 1. Criar o SP e já dar a role de leitura de segredos no Key Vault
az ad sp create-for-rbac \
  --name chattcu-backend-sp \
  --role "Key Vault Secrets User" \
  --scopes "$KV_ID"
```

A saída tem 3 valores — GUARDE:
```json
{
  "appId":    "<AZURE_CLIENT_ID>",
  "password": "<AZURE_CLIENT_SECRET>",
  "tenant":   "be5b0aff-9b95-4525-a0c4-efb01e59e9dd"
}
```

> Se der erro de permissão ao criar o SP, quem administra o Entra ID da
> Prefeitura precisa te conceder o direito de criar App Registrations, ou criar
> o SP por você e te passar appId/password/tenant.

---

## Fase B — Criar os Secrets no cluster

```bash
kubectl create namespace openai-azure   # se ainda não existir

# 1) Config + auth do backend, a partir do .env.local que já preenchemos
#    (o .env.local está na RAIZ do projeto OpenAI-Azure-Service)
kubectl -n openai-azure create secret generic chattcu-backend-env \
  --from-env-file="../.env.local"

# 2) Credenciais do Service Principal (valores da Fase A)
kubectl -n openai-azure create secret generic chattcu-azure-sp \
  --from-literal=AZURE_CLIENT_ID="<AZURE_CLIENT_ID>" \
  --from-literal=AZURE_CLIENT_SECRET="<AZURE_CLIENT_SECRET>" \
  --from-literal=AZURE_TENANT_ID="be5b0aff-9b95-4525-a0c4-efb01e59e9dd"
```

> O Deployment faz `envFrom` desses dois Secrets. Assim o `.env.local` NUNCA
> entra na imagem — os valores vivem só no cluster.

---

## Fase C — Build da imagem (no Mac, na raiz do OpenAI-Azure-Service)

```bash
cd "/Users/fernandoaraujo/Documents/projeto/chatTCU/codigo fonte 7.0/ChatTCU 7.0/OpenAI-Azure-Service"

docker build -f Dockerfile.mossoro -t chattcu-backend:1.0.0 .
docker save chattcu-backend:1.0.0 -o chattcu-backend-1.0.0.tar
```

Transfira o `.tar` para o worker (o mesmo jeito que você faz com o front) e importe
no containerd do k3s, NO WORKER:

```bash
# no servidor/worker:
sudo k3s ctr images import chattcu-backend-1.0.0.tar
sudo k3s ctr images ls | grep chattcu-backend   # confirmar
```

> A imagem é referenciada como `docker.io/library/chattcu-backend:1.0.0` com
> `imagePullPolicy: Never` (usa a local, não busca em registry).

---

## Fase D — Aplicar os manifestos

```bash
kubectl apply -f k8s-mossoro/deployment.yaml
kubectl apply -f k8s-mossoro/service.yaml
kubectl apply -f k8s-mossoro/ingress.yaml

# Acompanhar
kubectl -n openai-azure get pods -w
kubectl -n openai-azure logs -f deploy/chattcu-backend
```

Saúde: `https://api.chattcu.mossoro.rn.gov.br/api/health/check`

---

## Ajustes que provavelmente você fará

- **Ingress**: edite `ingress.yaml` para usar o MESMO controller/TLS do front
  (k3s padrão é Traefik). O front chama `https://api.chattcu.mossoro.rn.gov.br`.
- **Imagem grande**: o LibreOffice deixa a imagem ~1.5 GB. Se não precisar exportar
  .docx, remova o bloco do LibreOffice no `Dockerfile.mossoro` (fica bem menor).
- **Redis de mensageria**: o backend referencia `redis-chattcu-svc`. Se algum
  recurso reclamar de conexão Redis no boot, a gente sobe um Redis simples no
  cluster (ou aponta pro Redis do Azure que já criamos).

## Erros comuns

- `CreateContainerError / ImagePullBackOff`: a imagem não foi importada no worker
  certo, ou a tag no `deployment.yaml` não bate. Confira `k3s ctr images ls`.
- `ValidationError / Field required` nos logs: falta uma variável — adicione no
  `.env.local` e recrie o secret (`kubectl delete secret chattcu-backend-env ...`
  e crie de novo), depois `kubectl rollout restart deploy/chattcu-backend`.
- `403` ao ler o Key Vault: o SP não tem a role, ou o Key Vault está com rede
  bloqueada (o nosso está `Enabled`, então é role — refaça a Fase A).
