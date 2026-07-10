# ATUALIZAÇÃO AUTOMÁTICA DE ÍNDICE DE NORMAS E JURISPRUDÊNCIA
[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.0-green?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Azure](https://img.shields.io/badge/Azure-Cloud-blue?logo=microsoft-azure)](https://azure.microsoft.com/)
[![Container Apps](https://img.shields.io/badge/Azure%20Container%20Apps-Deployed-blue?logo=microsoft-azure)](https://portal.azure.com/)
[![Docker](https://img.shields.io/badge/Docker-Container-blue?logo=docker)](https://www.docker.com/)
[![Pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://pre-commit.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Sumário
- [Sobre o Projeto](#sobre-o-projeto)
- [Fluxo da Solução](#fluxo-da-solução)
- [Links Importantes](#links-importantes)
- [Configuração do Ambiente](#configuração-do-ambiente)
  - [Arquivo .env](#arquivo-env)
  - [Virtualenv](#virtualenv)
  - [Instalação de Dependências](#instalação-de-dependências)
  - [Pre-commit](#pre-commit)
  - [Rodar aplicação local](#rodar-aplicação-local)
  - [Commit e Deploy](#commit-e-deploy-da-aplicação)
- [Execução e Deploy](#execução-e-deploy)
- [Documentação](#documentação)
- [Licença](#licença)

---

## Sobre o Projeto

Este projeto realiza a **atualização automática do índice de normas e jurisprudência** utilizando recursos avançados de processamento de dados e integração com serviços Azure. O objetivo é automatizar todo o fluxo de ingestão, processamento, indexação e vetorização de documentos normativos, facilitando a busca e análise inteligente dessas informações.

A arquitetura modular do projeto garante fácil manutenção, testes e escalabilidade, com cada etapa implementada em módulos específicos. O deploy é automatizado via CI/CD no GitHub Actions, com execução em ambiente seguro e escalável no Azure Container Apps.

---

## Fluxo da Solução

O fluxo principal do projeto segue as etapas:

1. **Carregamento de Variáveis e Configurações:** Inicializa variáveis fixas e configurações necessárias, incluindo autenticação e clientes Azure.
2. **Download e Filtro de Dados:** Realiza a coleta e filtragem dos documentos que serão indexados.
3. **Criação/Deleção de Índices:** Cria ou atualiza índices no Azure Cognitive Search, tanto tradicionais quanto vetoriais.
4. **Processamento de Dados:** Executa limpeza, divisão em trechos e preparação dos dados para indexação.
5. **Indexação em Lotes:** Insere os documentos processados nos índices criados.
6. **Vetorização (opcional):** Gera embeddings para os trechos e realiza a indexação vetorial, potencializando buscas semânticas.
7. **Atualização no Cosmos DB:** Atualiza a data de atualização dos agentes no banco Cosmos DB.

O fluxo detalhado de execução, exemplos e troubleshooting estão disponíveis em [`/documentacao/exec.md`](documentacao/exec.md).

---

## Links Importantes

- [Container Azure - Desenvolvimento](https://portal.azure.com/#@tcu.gov.br/resource/subscriptions/c43a1fd1-4604-4581-933f-750188c2632b/resourceGroups/rg-chattcu-dev/providers/Microsoft.App/containerapps/chatcu-indice-cargas/containerapp)
- [Container Azure - Produção](https://portal.azure.com/?feature.msaljs=true#@tcu.gov.br/resource/subscriptions/824673c6-1bdd-4103-9f5b-dc6889d23172/resourceGroups/rg-chattcu/providers/Microsoft.App/containerApps/chattcu-indice-cargas/)
- Vaults:
  - [Vault ChatTCU - Desenvolvimento](https://kv-chattcu-dev.vault.azure.net)
  - [Vault ChatTCU - Produção](https://kv-chattcu-prod.vault.azure.net)

---

## Configuração do Ambiente

### Arquivo .env

Renomeie o arquivo `.env.local.sample` para `.env.local` e configure as variáveis conforme necessário. Exemplo das variáveis disponíveis:

```
# Variáveis obrigatórias para funcionamento local
# TEST_MODE: Define se o modo de teste está ativado. Default: False
TEST_MODE=True
# PROFILE: Define o perfil de execução (ex: local, dev, production). Default: production
PROFILE=local
# AZURE_COSMOS_CONNECT_STR: String de conexão do Cosmos DB (obrigatória para acesso ao banco)
AZURE_COSMOS_CONNECT_STR=

# Variáveis opcionais (usadas se definidas, senão valores default do código)
# API_VERSION: Versão da API usada. Default: 2023-12-01-preview
API_VERSION=
# ENDPOINT: Endpoint do serviço OpenAI. Default: https://openai-tcu-dev-eastus-001.openai.azure.com/
ENDPOINT=
# URL_NORMAS: URL para download das normas. Default: https://sites.tcu.gov.br/dados-abertos/normas/arquivos/norma.csv
URL_NORMAS=
# URL_JURISPRUDENCIA: URL para download da jurisprudência. Default: https://sites.tcu.gov.br/dados-abertos/jurisprudencia/arquivos/jurisprudencia-selecionada/jurisprudencia-selecionada.csv
URL_JURISPRUDENCIA=
# SEARCHSERVICE_DEV: Nome do serviço de busca para dev. Default: srch-chattcu-dev
SEARCHSERVICE_DEV=
# SEARCHSERVICE_PROD: Nome do serviço de busca para produção. Default: srch-chattcu-eastus-002
SEARCHSERVICE_PROD=
```

> Consulte `.env.local.sample` para exemplos e explicações detalhadas de cada variável.

#### Variáveis nos Vaults Azure

As seguintes variáveis sensíveis são buscadas automaticamente no Azure Key Vault, conforme o ambiente:

- `APPLICATIONINSIGHTS-CONNECTION-STRING`: Connection string do Application Insights (telemetria)
- `AZURE-COSMOS-CONNECT-STR`: String de conexão do Cosmos DB (usada em produção/dev caso não esteja no .env)

Os vaults utilizados são:
- [Vault ChatTCU - Desenvolvimento](https://kv-chattcu-dev.vault.azure.net)
- [Vault ChatTCU - Produção](https://kv-chattcu-prod.vault.azure.net)

A configuração e busca dessas variáveis é automática via código, conforme o ambiente definido em `PROFILE`.

### Virtualenv

É altamente recomendado o uso de `virtualenv` para criar um ambiente isolado para a aplicação, evitando conflitos de dependências.

```bash
python -m venv venv
```

Ative o ambiente virtual:

- **Windows:**
  ```bash
  .\venv\Scripts\activate
  ```
- **Linux/macOS:**
  ```bash
  source venv/bin/activate
  ```

### Instalação de Dependências

- **Produção:**
  ```bash
  pip install -r requirements.txt
  ```
- **Desenvolvimento:**
  ```bash
  pip install -r requirements_test.txt
  ```

### Comandos Make

O projeto inclui um `Makefile` com comandos úteis para merge entre branches:

```bash
# Ver comandos disponíveis
make help

# 🔄 Merge seguro entre branches (RECOMENDADO)
make merge              # Script interativo com PROTEÇÃO GARANTIDA
```

#### 🛡️ Proteção Automática de Arquivos

O comando `make merge` **GARANTE** que o arquivo `.github/workflows/azure-container-apps.yml` seja **SEMPRE PRESERVADO** durante merges:

- **main → dev**: Mantém versão do dev (configuração de desenvolvimento)
- **dev → main**: Mantém versão da main (configuração de produção)

#### Como usar o merge automático:

1. **Execute o comando:**
   ```bash
   make merge
   ```

2. **Escolha a direção:**
   - `1` - main → dev (desenvolvimento): Atualiza dev com mudanças da main
   - `2` - dev → main (produção): Deploy das mudanças do dev para main  
   - `3` - Cancelar

3. **Confirmação automática:** 
   - Para dev → main: Requer confirmação extra por segurança (é produção!)
   - Arquivos protegidos são automaticamente preservados

#### Arquivos sempre protegidos:
- `.github/workflows/azure-container-apps.yml` - Configurações específicas de cada ambiente

> **🎯 Dica:** Use `make merge` para merges seguros entre branches com proteção automática de arquivos de configuração!

### Pre-commit

Instale e configure o pre-commit para garantir qualidade de código:

```bash
pre-commit install
```

Para rodar manualmente:

```bash
pre-commit run --all-files
```

O pre-commit executa:
- Black (formatação)
- isort (organização de imports)
- pytest (testes automáticos)

---

### Rodar aplicação local

Como a aplicação faz uso de recursos Azure, é necessário estar na rede do TCU (externos por VPN).

#### Execução Nativa

##### Login Azure

Faça login na Azure para acessar recursos protegidos:

```bash
az login
```

##### Execução

Na pasta do projeto, execute:

```bash
uvicorn src.app:app --host 0.0.0.0 --port 8400

python -m src.scripts.normas_indice_completo

python -m src.scripts.jurisprudencia_indice_completo

python -m src.scripts.perfis_indice_completo
```

#### Execução via Docker

Você pode executar a aplicação usando diferentes Dockerfiles dependendo do ambiente:

##### Dockerfile (Produção)
- **PROFILE**: `production`
- **Cron**: Scripts executam às sextas-feiras (22h para normas, 23h para jurisprudência)
- **Uso**: Ambiente de produção

```bash
# Build
docker build -t chattcu-indice-prod .

# Run
docker run -p 8400:8400 chattcu-indice-prod
```

##### Dockerfile.dev (Desenvolvimento)
- **PROFILE**: `dev`
- **Cron**: Scripts executam diariamente (22:33 para normas, 22:34 para jurisprudência) + sextas-feiras
- **Uso**: Ambiente de desenvolvimento/testes

```bash
# Build
docker build -f Dockerfile.dev -t chattcu-indice-dev .

# Run
docker run -p 8400:8400 chattcu-indice-dev
```

##### Dockerfile.dev.local (Local)
- **PROFILE**: `local`
- **Cron**: Apenas execução das sextas-feiras
- **Azure CLI**: Incluído para autenticação local
- **Uso**: Desenvolvimento local com autenticação Azure

Para criar o `Dockerfile.dev.local`, você precisa de um arquivo que inclua o Azure CLI para autenticação local:

```dockerfile
FROM python:3.12.1-slim

WORKDIR /app/

# Copia o conteúdo do projeto para dentro do container
COPY . /app/

# Instala apenas as dependências necessárias incluindo Azure CLI
RUN apt-get update && apt-get install -y \
    cron \
    curl \
    nano \
    ca-certificates \
    apt-transport-https \
    lsb-release \
    gnupg \
    && curl -sL https://aka.ms/InstallAzureCLIDeb | bash \
    && rm -rf /var/lib/apt/lists/*

# Instala as dependências Python do projeto
COPY ./requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Configuração de ambiente
ENV PROFILE=local

# Permissão de execução para scripts
RUN chmod +x /app/src/scripts/*.py
RUN chmod +x /app/init/*.sh

# Adiciona cronjobs para execução semanal
RUN { crontab -l 2>/dev/null; \
    echo "0 22 * * 5 bash /app/init/run_with_env_normas.sh >> /proc/1/fd/1 2>> /proc/1/fd/2"; \
    echo "0 23 * * 5 bash /app/init/run_with_env_juris.sh >> /proc/1/fd/1 2>> /proc/1/fd/2"; \
} | crontab -

# Expondo a porta 8400
EXPOSE 8400

CMD ["/app/init/entrypoint.sh"]
```

```bash
# Build
docker build -f Dockerfile.dev.local -t chattcu-indice-local .

# Run (necessário montar .env.local para configurações locais)
docker run -p 8400:8400 -v $(pwd)/.env.local:/app/.env.local chattcu-indice-local

# Para executar com login interativo do Azure
docker run -it -p 8400:8400 -v $(pwd)/.env.local:/app/.env.local chattcu-indice-local bash
# Dentro do container, execute: az login
```

#### Configuração de Cron

Os cronjobs são configurados automaticamente durante o build do Docker via Dockerfile, conforme o ambiente:

- **Dockerfile (Produção)**: Execução semanal às sextas-feiras
- **Dockerfile.dev (Desenvolvimento)**: Execução diária para testes + semanal
- **Dockerfile.dev.local (Local)**: Execução semanal apenas

Para verificar e gerenciar o cron no container:

```bash
# Entrar no container
docker exec -it <container_id> /bin/bash

# Verificar crontab configurado
crontab -l

# Verificar logs do cron (se configurado)
tail -f /var/log/cron_ativo.log

# Reiniciar cron se necessário
service cron restart

# Verificar status do cron
service cron status
```

---

### Commit e Deploy da Aplicação

- **Commit:** Executa o pre-commit para validação.
- **Push:** Dispara o pipeline CI/CD via GitHub Actions, realizando o deploy automático em produção.

#### Deploy em Ambiente Azure  de Desenvolvimento

```bash
# Entrar na branch dev
git checkout dev

# Atualizar a branch dev com o remoto
git pull origin dev

# (Faça suas alterações normalmente nos outros arquivos do projeto)

# Adicionar e commitar suas alterações
git add .
git commit -m "Suas alterações"

# Fazer push na dev
git push origin dev

```

#### Deploy em Ambiente Azure de Produção

```bash
# Trocar para a branch main
git checkout main

# Atualizar a branch main com o remoto
git pull origin main

# (Se quiser levar alterações da dev para main)
git merge dev

# Resolver eventuais conflitos (exceto no workflow, que será ignorado pelo merge=ours)

# Adicionar e commitar se necessário
git add .
git commit -m "Merge dev into main"

# Fazer push na main
git push origin main

```


### Tempo de execução dos Scripts

- **Normas:** 
  - local: 459.06 segundos (=~ 8 min)
  - produção (dev): 520.08 segundos (=~ 9 min) / Memória: 1.3 Gib
- **Jurisprudência:**
  - local: 1119.92 segundos (=~ 19 min)
  - produção (dev): 1029.80 segundos (=~ 17 min) / Memória: 736 Mib

---

## Execução e Deploy

O deploy é automatizado via CI/CD no GitHub Actions, realizando o deploy automático em produção no Azure Container Apps. Para detalhes de deploy, consulte a seção de [Deploy em Ambiente Azure](#deploy-em-ambiente-azure) e o arquivo [`/documentacao/exec.md`](documentacao/exec.md).

---

## Documentação

- Documentação detalhada do fluxo, exemplos de execução e troubleshooting estão disponíveis em [`/documentacao/exec.md`](documentacao/exec.md).

---

## Licença

Este projeto está licenciado sob a Licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.