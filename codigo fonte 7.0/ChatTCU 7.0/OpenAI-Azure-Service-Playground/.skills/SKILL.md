# chattcu-front -- Skill Local

> **Precedência máxima** -- este arquivo substitui instruções conflitantes de
> qualquer skill de nivel superior (workspace ou global).

## Propósito

Orientar o agente a modificar corretamente o frontend do ChatTCU. Esta skill
resume a estrutura real do repositório, os pontos de entrada mais importantes
e os comandos de desenvolvimento observados no código atual.

---

## Mapa de Arquivos

| Caminho                                           | Conteúdo                                                           |
| ------------------------------------------------- | ------------------------------------------------------------------ |
| `src/index.tsx`                                   | Entrada da aplicação React                                         |
| `src/App.tsx`                                     | Composicao de providers e roteamento raiz                          |
| `src/infrastructure/routes/CustomRoutes.tsx`      | Definicao de rotas                                                 |
| `src/infrastructure/api/index.ts`                 | Cliente HTTP Axios (toda a comunicacao com o backend)              |
| `src/infrastructure/environments/Environments.ts` | Configuração de endpoints por ambiente                             |
| `src/infrastructure/auth/`                        | Logica de autenticação Azure MSAL                                  |
| `src/pages/chatpage/ChatPage.tsx`                 | Pagina principal de chat                                           |
| `src/pages/agent-page/`                           | Paginas de agentes especializados (TIC, etc.)                      |
| `src/pages/novidades/`                            | Pagina de novidades/features                                       |
| `src/components/`                                 | Componentes reutilizaveis (52+ subdiretorios)                      |
| `src/components/chat-box/`                        | Interface principal de chat                                        |
| `src/components/realtime-audio/`                  | Componentes de audio em tempo real                                 |
| `src/context/`                                    | Providers de contexto global (tema, locale, alertas, agentes)      |
| `src/hooks/`                                      | Custom hooks por dominio funcional (30+ hooks)                     |
| `src/infrastructure/realtime-audio/`              | AudioManager, Recorder e Player                                    |
| `src/shared/`                                     | Types, interfaces, enums e models compartilhados                   |
| `src/themes/`                                     | Definicoes de tema MUI (claro/escuro)                              |
| `src/locales/`                                    | Arquivos de traducao (react-intl)                                  |
| `src/utils/`                                      | Utilitarios gerais                                                 |
| `src/tours/`                                      | Tours guiados (NextStepJS)                                         |
| `k8s/`                                            | Manifestos base e overlays Kustomize (dev/aceite/prod)             |
| `env/`                                            | Variáveis de ambiente por perfil (.env.dev, .env.homol, .env.prod) |
| `nginx/nginx.conf`                                | Configuração Nginx para SPA                                        |

> **Nota**: antes de editar, leia o arquivo real da area afetada para confirmar
> naming, imports e padrões locais.

---

## Stack e Ferramentas

- React 19 + TypeScript 5
- Vite 7 (bundler)
- Material-UI (MUI) v5 (componentes e temas)
- Styled Components v5 + Emotion (CSS-in-JS)
- React Router v7 (roteamento)
- TanStack React Query v4 (cache e fetch de dados)
- Axios (cliente HTTP)
- Azure MSAL (`@azure/msal-browser` + `@azure/msal-react`) para autenticação
- `@microsoft/teams-js` para integracao com Microsoft Teams
- React Intl para internacionalizacao
- Jest + Testing Library para testes
- ESLint (Google style) + Prettier para qualidade de código
- SonarQube para analise estatica
- Docker (Nginx Alpine) + Kubernetes (Kustomize) para deploy

---

## Comandos Observados

```bash
npm ci                    # instalar dependencias
npm run dev               # servidor de desenvolvimento (Vite)
npm run build             # build de producao
npm run lint              # verificar lint (ESLint)
npm run format:check      # verificar formatação (Prettier)
npm run format            # aplicar formatação
npm run test              # rodar testes com lint
npm run test:ci           # testes em modo CI (coverage + sonar reporter)
```

---

## Variáveis de Ambiente Chave

```
REACT_APP_PROFILE=[local|dev|homol|prod]
REACT_APP_BROWSER_CLIENT_ID=<Azure AD client ID>
REACT_APP_BROWSER_OAUTH_SCOPES=<escopos Azure>
REACT_APP_BACK_ENDPOINT=<URL do backend chattcu-back>
```

Arquivos de referência: `.env.development`, `env/.env.dev`, `env/.env.homol`, `env/.env.prod`.

---

## Rotas da Aplicação

| Rota                             | Componente      | Descrição                          |
| -------------------------------- | --------------- | ---------------------------------- |
| `/`                              | `ChatPage`      | Interface principal de chat        |
| `/share`                         | (share view)    | Visualizacao de chat compartilhado |
| `/chat/:chat_id`                 | `ChatPage`      | Chat específico                    |
| `/agent/tic`                     | `AgenteTic`     | Interface do agente TIC            |
| `/agent/tic/sse`                 | `AgenteTicSSE`  | Agente TIC com Server-Sent Events  |
| `/agent/:agent_id`               | (agent page)    | Agente generico                    |
| `/agent/:agent_id/chat/:chat_id` | (agent chat)    | Chat de agente específico          |
| `/novidades`                     | `NovidadesPage` | Pagina de novidades e features     |

---

## Diretrizes de Edicao

### Componentes e Paginas

- Componentes reutilizaveis ficam em `src/components/`; páginas completas em `src/pages/`.
- Antes de criar um novo componente, verifique se ja existe algo similar em `src/components/`.
- Temas MUI ficam em `src/themes/` -- não use estilos inline quando ha equivalente no tema.

### API e Integração com Backend

- Toda comunicacao HTTP passa por `src/infrastructure/api/index.ts`.
- Novos endpoints devem seguir o padrão ja estabelecido nesse arquivo (metodos Axios com token injetado).
- URLs de ambiente sao resolvidas em `src/infrastructure/environments/Environments.ts`.

### Autenticação

- A autenticação Azure MSAL e configurada em `src/browser-auth.ts` e `src/infrastructure/auth/`.
- Tokens sao gerenciados por `src/infrastructure/api/access_token.ts` -- não bypass esse mecanismo.

### Estado Global

- Use os contextos existentes em `src/context/` antes de criar novos providers.
- Estado de servidor (listas, dados de API) deve usar React Query via hooks em `src/hooks/`.

### Internacionalizacao

- Textos visiveis ao usuário devem usar `react-intl` -- adicione as chaves em `src/locales/`.

### Testes

- Priorize testes no mesmo dominio funcional da mudança.
- Mocks de módulos externos ficam em `src/__mocks__/`.
- Suite principal: `npm run test:ci`

---

## Fluxo Recomendado

1. Ler os arquivos reais da area afetada.
2. Implementar a mudança no menor conjunto coerente de módulos.
3. Rodar lint/format e os testes relevantes.
4. So entao preparar commit e PR seguindo as convenções globais.
