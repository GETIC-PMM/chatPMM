/**
 * Barrel explícito por necessidade técnica do ambiente de testes.
 *
 * TypeScript compila `export * from './modulo'` como getters não-configuráveis
 * via Object.defineProperty, o que impede jest.spyOn de substituir exports
 * (lança "Cannot redefine property"). Com `export const fn = _modulo.fn`,
 * o compilador gera atribuição simples (`exports.fn = value`), que é
 * configurável por padrão e compatível com jest.spyOn.
 *
 * Impacto: ao adicionar uma função nova em qualquer sub-módulo, incluir
 * a linha correspondente aqui.
 */

import * as _agents from './agents'
import * as _chat from './chat'
import * as _feedback from './feedback'
import * as _files from './files'
import * as _prompts from './prompts'
import * as _sharing from './sharing'
import * as _solicitacoes from './solicitacoes'
import * as _user from './user'
import { createAxiosInstance as _createAxiosInstance } from './http'

// ─── agents ───────────────────────────────────────────────────────────────────
export const listBasesConhecimentos = _agents.listBasesConhecimentos
export const listCategorias = _agents.listCategorias
export const listTotaisAgentesPorTipo = _agents.listTotaisAgentesPorTipo
export const inserirAgente = _agents.inserirAgente
export const deleteAgente = _agents.deleteAgente
export const findAgenteById = _agents.findAgenteById
export const updateAgente = _agents.updateAgente
export const listAgentesPaginado = _agents.listAgentesPaginado
export const sendCommandComponentConfig = _agents.sendCommandComponentConfig
export const buscarImagemB64Agp = _agents.buscarImagemB64Agp
export const fetchImagemCarrosselTamanhoReal = _agents.fetchImagemCarrosselTamanhoReal

// ─── chat ─────────────────────────────────────────────────────────────────────
export const sendMsgChat = _chat.sendMsgChat
export const sendStopChatProcess = _chat.sendStopChatProcess
export const listChats = _chat.listChats
export const listChatsPaginado = _chat.listChatsPaginado
export const listArchive = _chat.listArchive
export const listChatMessages = _chat.listChatMessages
export const listChatMessagesByFeedback = _chat.listChatMessagesByFeedback
export const listAllModels = _chat.listAllModels
export const renameChat = _chat.renameChat
export const apagarChat = _chat.apagarChat
export const apagarTodosChatsRecentes = _chat.apagarTodosChatsRecentes
export const apagarTodosChatsFixados = _chat.apagarTodosChatsFixados
export const desafixarTodosChats = _chat.desafixarTodosChats
export const fixarChat = _chat.fixarChat
export const archiveChatNew = _chat.archiveChatNew
export const UnArchiveDeleteAll = _chat.UnArchiveDeleteAll
export const editarMensagemAssistente = _chat.editarMensagemAssistente
export const enviarFeedback = _chat.enviarFeedback
export const getImageByChatMessageImageId = _chat.getImageByChatMessageImageId

// ─── feedback ─────────────────────────────────────────────────────────────────
export const listarTodosComentarios = _feedback.listarTodosComentarios
export const exportarTodosComentarios = _feedback.exportarTodosComentarios
export const atualizarComentarioApi = _feedback.atualizarComentarioApi
export const buscarHistoricoComentario = _feedback.buscarHistoricoComentario
export const obterContadorAvaliacaoPorReacaoApi = _feedback.obterContadorAvaliacaoPorReacaoApi
export const obterGraficoMensalPorAnoApi = _feedback.obterGraficoMensalPorAnoApi
export const obterGraficoBarraPorAnoApi = _feedback.obterGraficoBarraPorAnoApi

// ─── files ────────────────────────────────────────────────────────────────────
export const uploadFileToAnalysis = _files.uploadFileToAnalysis
export const listFolders = _files.listFolders
export const listFilesByIds = _files.listFilesByIds
export const deleteFolder = _files.deleteFolder
export const createFolder = _files.createFolder
export const editFolder = _files.editFolder
export const downloadFile = _files.downloadFile
export const downloadFolder = _files.downloadFolder
export const editFile = _files.editFile
export const deleteFile = _files.deleteFile
export const moveFile = _files.moveFile
export const process_link_yt = _files.process_link_yt

// ─── prompts ──────────────────────────────────────────────────────────────────
export const criarPrompt = _prompts.criarPrompt
export const listarPrompts = _prompts.listarPrompts
export const buscarPromptPorId = _prompts.buscarPromptPorId
export const atualizarPrompt = _prompts.atualizarPrompt
export const excluirPrompt = _prompts.excluirPrompt
export const excluirPrompts = _prompts.excluirPrompts
export const usarPrompt = _prompts.usarPrompt
export const listarMeusPrompts = _prompts.listarMeusPrompts
export const listarPromptsPublicos = _prompts.listarPromptsPublicos
export const clonarPrompt = _prompts.clonarPrompt
export const favoritarDesfavoritarPrompt = _prompts.favoritarDesfavoritarPrompt

// ─── sharing ──────────────────────────────────────────────────────────────────
export const searchDestinatariosByQuery = _sharing.searchDestinatariosByQuery
export const shareChat = _sharing.shareChat
export const getAllSharedChats = _sharing.getAllSharedChats
export const SharedSent = _sharing.SharedSent
export const SharedReceived = _sharing.SharedReceived
export const deleteAllSharingChats = _sharing.deleteAllSharingChats
export const deleteSharingChat = _sharing.deleteSharingChat
export const getSharedChatBySharingId = _sharing.getSharedChatBySharingId
export const updateShared = _sharing.updateShared
export const continueChatBySharingId = _sharing.continueChatBySharingId

// ─── solicitacoes ─────────────────────────────────────────────────────────────
export const criarSolicitacao = _solicitacoes.criarSolicitacao
export const listarMinhasSolicitacoes = _solicitacoes.listarMinhasSolicitacoes
export const buscarSolicitacao = _solicitacoes.buscarSolicitacao
export const listarTodasSolicitacoes = _solicitacoes.listarTodasSolicitacoes
export const exportarTodasSolicitacoes = _solicitacoes.exportarTodasSolicitacoes
export const atualizarSolicitacao = _solicitacoes.atualizarSolicitacao
export const excluirSolicitacao = _solicitacoes.excluirSolicitacao
export const obterEstatisticasSolicitacoes = _solicitacoes.obterEstatisticasSolicitacoes
export const obterGraficoMensalSolicitacoes = _solicitacoes.obterGraficoMensalSolicitacoes
export const listarSolicitacoesRecentes = _solicitacoes.listarSolicitacoesRecentes
export const buscarHistoricoSolicitacao = _solicitacoes.buscarHistoricoSolicitacao
export const buscarImagensSolicitacao = _solicitacoes.buscarImagensSolicitacao
export const getUrlCentralAjudaDownloadImagem = _solicitacoes.getUrlCentralAjudaDownloadImagem
export const getUrlCentralAjudaDownloadAnexos = _solicitacoes.getUrlCentralAjudaDownloadAnexos

// ─── user ─────────────────────────────────────────────────────────────────────
export const recuperarInformacoesUsuario = _user.recuperarInformacoesUsuario
export const linkLogin = _user.linkLogin
export const checkHealth = _user.checkHealth
export const getUserTheme = _user.getUserTheme
export const saveUserTheme = _user.saveUserTheme
export const getUserPreferences = _user.getUserPreferences
export const updateUserPreferences = _user.updateUserPreferences
export const buscarAvatar = _user.buscarAvatar

// ─── http ─────────────────────────────────────────────────────────────────────
export const createAxiosInstance = _createAxiosInstance
