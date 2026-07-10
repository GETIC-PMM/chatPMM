export const Environments = {
    urlCheckHealth: '/api/health/check',
    urlLogin: '/api/auth/v1/link-login',
    urlLogout: '/api/v1/auth/logout',
    urlUserInfo: '/api/v1/auth/info',

    urlChat: '/api/v1/chats',
    urlChatV2: '/api/v2/chats',

    urlChatStop: '/api/v1/chats/stop',
    urlListarModelsChats: 'api/v2/modelos/',

    email: 'LSesinSer@tcucloud.mail.onmicrosoft.com',

    urlAutenticacaoJwtPorTkn: '/api/v1/auth/autenticacao-jwt-por-tkn',
    urlAutenticacaoJwtPorAzure: '/api/v1/auth/autenticacao-jwt-por-azure',
    urlLinkLogin: '/api/v1/auth/link-login',
    urlReautenticacaoJwt: '/api/v1/auth/reautenticacao-jwt-tkn',

    urlFile: '/api/v1/storage/files',
    urlListFilesById: '/api/v1/storage/list-files-by-ids',
    urlFolder: '/api/v1/storage/folders',
    urlDownload: '/api/v1/storage/download',
    urlMoveFile: '/api/v1/storage/move',

    urlShareDestinatarios: '/api/v1/share/destinatarios',
    urlShareChat: '/api/v1/share/chat',
    urlSharedSent: '/api/v1/share/list/sent',
    urlSharedReceived: '/api/v1/share/list/received',
    urlSharedBySharing: '/api/v1/share/sharing',

    urlListBasesConhecimentos: '/api/v2/bases',
    urlAgent: '/api/v1/agent',
    urlStore: '/api/v1/store',

    urlCommandComponentConfig: '/api/v1/vote/command/',

    urlWebsocketRealtimeAudio: '/api/v1/chats/ws-realtime-audio',

    urlListThemeUser: '/api/v1/preferencias/tema',
    urlSaveThemeUser: '/api/v1/preferencias/tema',
    urlUserPreferences: '/api/v1/preferencias',

    urlPrompts: '/api/v1/prompts/',

    urlCentralAjuda: '/api/v1/central-ajuda',
    urlMinhasSolicitacoes: '/api/v1/central-ajuda',
    urlTodasSolicitacoes: '/api/v1/central-ajuda/todas',
    urlExportarSolicitacoes: '/api/v1/central-ajuda/exportar',
    urlTodosComentarios: '/api/v2/avaliacao/todos',
    urlEstatisticasSolicitacoes: '/api/v1/central-ajuda/estatisticas',
    urlGraficoMensalSolicitacoes: '/api/v1/central-ajuda/graficos/mensal',
    urlSolicitacoesRecentes: '/api/v1/central-ajuda/recentes',
    urlBulkUpdateSolicitacoes: '/api/v1/central-ajuda/bulk-update',
    urlCentralAjudaImagens: (solicitacaoId: string) => `/api/v1/central-ajuda/${solicitacaoId}/imagens`,
    urlCentralAjudaDownloadImagem: (imagemId: string) => `/api/v1/central-ajuda/imagem/${imagemId}`,
    urlCentralAjudaDownloadAnexos: (solicitacaoId: string) => `/api/v1/central-ajuda/${solicitacaoId}/download-anexos`,

    urlHistorico: 'api/v1/historico',

    urlAvaliacao: '/api/v2/avaliacao',
    urlAvaliacoesTodos: '/api/v2/avaliacao/todos',
    urlAvaliacoesGraficosMensal: '/api/v2/avaliacao/graficos/mensal',
    urlAvaliacoesGraficosBarra: '/api/v2/avaliacao/graficos/barra',
    urlAvaliacoesAtualizarMassa: '/api/v2/avaliacao/atualizar-massa',
    urlExportarComentarios: '/api/v2/avaliacao/exportar',

    urlBuscarImagemB64Agp: '/api/v1/imagens/buscar-imagem-b64-agp',
    urlBuscarImagens: '/api/v1/imagens'
}
