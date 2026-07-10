## 📌 Módulo: Assistente Virtual Realtime Áudio TCU

Demonstrar a interação com a **OpenAI (Azure)** utilizando o modelo **gpt4o-Realtime-x** para comunicação por voz. A aplicação inclui:

- Transcrição de áudio em tempo real.
- Integração com ferramentas acessadas pelo modelo, índice Cognitive Search.
- Implementação de **interrupção de fala** via:
  - Botão de cancelar.
  - Detecção natural de fala.
  obs.: (ambos sem perda da sessão atual)

## 🛠️ Arquitetura e Funcionamento

O módulo de áudio é composto por uma **primeira conexão** WebSocket entre o **cliente (SPA React)** e o **backend (atual)**. O backend atua como proxy para um **segunda conexão** websocket com o modelo **gpt4o-Realtime-Preview**, hospedado na Azure, gerenciando eventos bidirecionais entre:
1. **[Frontend (React/TS)](https://git.tcu.gov.br/nucleo-ia/openai-azure-service-playground).**
2. **Backend (Python).**
3. **Modelo da OpenAI.**

### 🖼️ Diagrama Geral

![Visão geral de funcionamento](./assets/diagrama-geral.png)

---

### 🔄 Diagramas de Sequência

#### **1. Fluxo Conversação Voz - com cancelamento de Resposta do modelo por Botão:**

![Diagrama de sequência 1](./assets/diagrama-sequencia-botao-cancelar.png)

#### **2. Fluxo Conversação Voz - com cancelamento de Resposta do modelo por Fala do ator:**

![Diagrama de sequência 2](./assets/diagrama-sequencia-fala-cancelar.png)

---

## ⚙️ Principais recursos deste módulo de áudio:

As principais classes e componentes incluem:
- **OpenAIRealTimeClient:** Gerencia a comunicação com o modelo.
- **ConfigRealtime:** Configurações da sessão.
- **VoiceToolExecutor:** Executa as ações baseadas em comandos de voz.
    Obs.: possibilidade de consumir índices do cognitive search.
