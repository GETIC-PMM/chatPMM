# OpenAI Azure Service (ChatTCU)

## Introdução

Este documento serve como um guia para a instalação, configuração e uso de uma aplicação desenvolvida em Python utilizando o framework FastAPI. FastAPI é um framework web moderno e rápido (alta performance) para construir APIs com Python 3.7+ baseado em padrões Python type hints.

## Estrutura do Projeto:

- Dockerfile
- Jenkinsfile
- pyproject.toml
- README.md

## Pré-requisitos

Antes de começar, certifique-se de que você tem o seguinte instalado em seu sistema:

- Python 3.12 ou superior
- [uv](https://docs.astral.sh/uv/)
- Azure CLI
- LibreOffice
- [mise](https://mise.jdx.dev/) (opcional)
- WSL (opcional): É um recurso do Windows que permite executar um ambiente Linux... [Saiba mais](https://learn.microsoft.com/pt-br/windows/wsl/about)
- Se não foi usar o container, se faz necessário instalar no ambiente local (linux/wsl) a seguinte aplicação:
  ```bash
  sudo apt update && sudo apt install poppler-utils
  ```

#### Instalação

Os recursos devem ser instalados na seguinte ordem:

##### WSL:

Para instalar o wsl é necessário executar o comando abaixo:

```
wsl --install -d Ubuntu
```

Confirme a versão do wsl instalado usando o comando:

```
wsl -l -v
```

Caso a versão instalada não seja a versão 2, execute o comando abaixo para alterar:

```
wsl --set-version Ubuntu 2
```

##### mise

Conforme a [documentação oficial](https://mise.jdx.dev/getting-started.html) a instalação é bastante simples, por exemplo:

```sh
curl https://mise.run | sh
```

Após a instalação, configure o hook no shell utilizado. Para bash, adicione ao `.bashrc`:

```sh
eval "$(mise activate bash)"
```

Para zsh, adicione ao `.zshrc`:

```sh
eval "$(mise activate zsh)"
```

O `mise` lê o `.mise.toml` na raiz do projeto e automaticamente:

- Instala e ativa a versão correta do Python
- Cria e ativa o `.venv` via `uv` (configurado via `python.uv_venv_auto`)
- Exporta as variáveis de ambiente necessárias (`PROFILE`, etc.)

##### uv

Conforme a [documentação oficial](https://docs.astral.sh/uv/getting-started/installation/) a instalação é bastante simples, por exemplo:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Configuração do Ambiente

### Virtualenv

É altamente recomendado o uso de `virtualenv` para criar um ambiente isolado para a aplicação. Isso ajuda a evitar conflitos entre as dependências do projeto e as bibliotecas globais do sistema.

> Se estiver utilizando o `mise` conforme acima, o `.venv` será criado e ativado
> automaticamente ao entrar no diretório do projeto. Não é necessário nenhum passo
> adicional de ativação manual.

Caso prefira gerenciar o `virtualenv` manualmente, execute:

```bash
uv venv
source .venv/bin/activate
```

### OBS: VENV para TESTES usando a IDE Intellij

Caso estiver usando o Intellij, ou Pycharm como IDE, e encontre problemas ao tentar rodar seus testes no pytest .
Crie seu virtual environment pela IDE .
Vá em seu projeto -> Project Structure -> SDKs -> Add new SDK -> Add python SDK from disk...
Aparecera VirtualEnv Environment
Nas configurações
use : `seuDominio`/openai-azure-service/venv

### Instalação de Dependências

- Para ambientes de **produção**, execute:

```bash
uv sync
```

- Para ambientes de **desenvolvimento**, você deve incluir as dependências de
  desenvolvimento e instalar os `hooks` do `pre-commit`:

```bash
uv sync
pre-commit install
```

## Tarefas no mise

O projeto usa [mise](https://mise.jdx.dev/) para gerenciar tarefas de
desenvolvimento. As tarefas disponíveis estão definidas no `mise.toml`.

```bash
# Ver todas as tarefas disponíveis
mise tasks

# Executar uma tarefa
mise run <nome_da_tarefa>
```

#### Verificando a instalação

```bash
# Verificar instalação e configuração do mise
mise doctor

# Listar ferramentas instaladas e suas versões
mise list
```

## Configuração de Variáveis de Ambiente

A aplicação espera uma variável de ambiente chamada `PROFILE`, que indica o ambiente no qual a aplicação está sendo executada.

> Se estiver utilizando o `mise` conforme acima, a variável `PROFILE` será
> automaticamente exportada ao entrar no diretório do projeto.

Por exemplo, para um ambiente de desenvolvimento local, você configuraria:

```bash
export PROFILE=local
```

No Windows, use:

```bash
set PROFILE=local
```

No MACOS

No MACOS, os certificados CA nao são encontrados, para corrigir isso, execute:

```bash
uv pip install certifi
export PROFILE=local
export SSL_CERT_FILE=$(python -m certifi)
```

## Certificados CA internos (Langfuse, serviços internos)

Para resolver erros de certificado SSL ao acessar serviços internos como `langfuse.desenvol.rancher.tcu.gov.br`, execute:

```bash
make install-certs
```

Isso gera um bundle combinado (certifi + CA interno do TCU) em `ssl/ca-bundle.crt`. A configuração é **automática** quando `PROFILE=local` — o backend aplica o bundle no startup.

Para aplicar manualmente no shell (scripts avulsos, curl, etc.):

```bash
eval $(python scripts/install_certs.py --export)
```

Funciona em **Windows, WSL, macOS e Linux** sem privilégio de administrador.

## Desativar OpenTelemetry

Caso der problema no openTelemetry, desative a instrumentação do OpenTelemetry para os pacotes `flask`, `django` e `psycopg2` adicionando a seguinte variável de ambiente:

```bash
export OTEL_PYTHON_DISABLED_INSTRUMENTATIONS=flask,django,psycopg2
```

## Azure CLI e Azure Keyvault

Antes de iniciar a aplicação, é necessário fazer login no Azure usando o Azure CLI para acessar o Azure Keyvault. Isso é essencial para garantir que a aplicação possa acessar de forma segura as chaves e segredos armazenados no Keyvault.

Para fazer login, execute:

```bash
az login
```

Siga as instruções na tela para completar o processo de login.

## LibreOffice

O LibreOffice é utilizado para a conversão de documentos DOCX para PDF na ação de upload de arquivos. Ele se faz necessário para que o texto extraído esteja associado a sua respectiva página.

Se a aplicação for rodar a partir de um container Docker é necessário o download do arquivo .deb na pasta **resources**, localizada na raiz do projeto, antes do build da imagem. Caso a aplicação rode diretamente de um sistema o LibreOffice deverá estar devidamente instalado no sistema, seguindo a instalação padrão.

O download pode ser realizado através do endereço: https://tdf.c3sl.ufpr.br/libreoffice/stable/24.2.4/deb/x86_64/LibreOffice_24.2.4_Linux_x86-64_deb.tar.gz

**Deverá ser verificado a versão disponível. No momento a maior versão disponível é a que consta no link acima.**

## Executando a Aplicação

Com todas as configurações feitas, você está pronto para executar a aplicação. FastAPI vem com um servidor de desenvolvimento embutido. Para iniciar sua aplicação, execute:

```bash
fastapi dev src/main.py --port 3030
```

O parâmetro `dev` faz com que o servidor reinicie automaticamente após mudanças no código. Isso é útil durante o desenvolvimento, mas deve ser removido em ambientes de produção.

O parâmetro `--port 3030` define a porta de acesso aos endpoints do servidor. Isso é útil quando há vários serviços rodando no mesmo ambiente.

## Crie um arquivo env.local

Dentro se seu projeto crie um arquivo env.local, e adicione o conteudo
dependendo do perfil que será simulado no ambiente de DEV, use UMA das linhas abaixo no conteudo de seu arquivo:

REACT_APP_SIGA_PROFILE=PERFIL_COMUM
REACT_APP_SIGA_PROFILE=PERFIL_PREVIEW
REACT_APP_SIGA_PROFILE=PERFIL_DEV

## Crie um arquivo package-lock.json com o conteúdo:

{ "name": "openai-azure-service", "lockfileVersion": 3, "requires": true, "packages": {}}

## Conclusão

Parabéns! Você configurou e iniciou sua aplicação FastAPI. Este guia cobriu a configuração básica e a execução da aplicação. Lembre-se de sempre trabalhar dentro de um ambiente virtual para evitar conflitos de dependência e garantir que todas as variáveis de ambiente necessárias estejam configuradas corretamente, especialmente ao trabalhar com serviços em nuvem como o Azure.

Se tiver dúvidas ou encontrar problemas, não hesite em consultar a documentação oficial do FastAPI e do Azure CLI para mais informações e suporte.

---

# Módulos e Documentações:

## Autorização de Aplicativo Cliente no Azure AD para SSO em Abas do Teams

Source: https://learn.microsoft.com/en-us/microsoftteams/platform/tabs/how-to/authentication/tab-sso-register-aad#to-configure-authorized-client-application

## 📘 Endpoint Genérico de Comandos para Componentes de Agentes em Tela (Pattern Commnad)

Utilize para tudo que tange a configuração de compontes de Agentes em tela. Evitando assim criação de N enpoints, e possibilitando a criação de componentes configuráveis genéricos, com gestão dos respectivos estados.

[Leia mais sobre este tópico](./src/infrastructure/lang_graph/command/docs/README.md)

## 📌 Módulo: Assistente Virtual Realtime Áudio TCU

Demonstrar a interação com a **OpenAI (Azure)** utilizando o modelo **gpt4o-Realtime-x** para comunicação por voz. A aplicação inclui:

[Leia mais sobre este tópico](./src/infrastructure/realtimeaudio/docs/README.md)
