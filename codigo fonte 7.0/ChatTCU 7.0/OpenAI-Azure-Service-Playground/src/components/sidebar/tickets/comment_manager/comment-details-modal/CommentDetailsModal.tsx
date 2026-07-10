import moment from 'moment'
import React, { useState } from 'react'
import AccordionSumary from 'src/components/accordion-sumary/AccordionSumary'
import MarkdownLink from 'src/components/chat-box/message/markdown-link/markdown-link'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { ButtonUnio } from 'src/design-system'
import { useHistoricoComentario } from 'src/components/sidebar/tickets/utils/useHistorico'
import { listChatMessagesByFeedback } from 'src/infrastructure/api'
import { IComentario, IMessageHistory } from 'src/infrastructure/utils/types'
import { Accordion, AccordionDetails, Box, Dialog, DialogContent, Divider, IconButton } from '@mui/material'
import { useQueryClient } from '@tanstack/react-query'
import { ModelChat } from 'src/shared/interfaces/ModelChat'
import logoSvg from '../../../../../assets/logo.svg'
import 'moment/locale/pt-br'
import './CommentDetailsModal.scss'
import '../../historico-modal/HistoricoModal.scss'

moment.locale('pt-br')

interface CommentDetailsModalProps {
    open: boolean
    comentario: IComentario
    onClose: () => void
}

const getDadosSigilosos = (autoriza: boolean | null | undefined): string => {
    if (autoriza === false) return 'Sim'
    if (autoriza === true) return 'Não'
    return '—'
}

const CommentDetailsModal: React.FC<CommentDetailsModalProps> = ({ open, comentario, onClose }) => {
    const [ultimosChatsOpen, setUltimosChatsOpen] = useState(false)
    const [historicoOpen, setHistoricoOpen] = useState(false)
    const [mensagens, setMensagens] = useState<{
        user: IMessageHistory | null
        assistant: IMessageHistory | null
    } | null>(null)
    const [loadingMensagens, setLoadingMensagens] = useState(false)

    const queryClient = useQueryClient()

    const historicoId =
        comentario.chatId && comentario.mensagemId ? `${comentario.chatId}|||${comentario.mensagemId}` : ''

    const { historico, isLoading: loadingHistorico } = useHistoricoComentario(
        historicoId,
        historicoOpen && !!historicoId
    )

    const formatDate = (dateString: string) => moment(dateString).format('DD/MM/YYYY')
    const formatarData = (dataISO: string) => moment(dataISO).format('DD/MM/YYYY')
    const formatarHora = (dataISO: string) => moment(dataISO).format('HH:mm')

    const dadosSigilosos = getDadosSigilosos(comentario.autoriza_acesso_interacao)

    const resolverNomeModelo = (parametroModelo: string): string => {
        if (!parametroModelo) return parametroModelo
        const modelos = queryClient.getQueryData<ModelChat[]>(['modelChats'])
        if (!Array.isArray(modelos)) return parametroModelo
        const encontrado = modelos.find(
            m =>
                m.name === parametroModelo ||
                m.display_name === parametroModelo ||
                (m as any).deployment_name === parametroModelo
        )
        return encontrado?.display_name ?? parametroModelo
    }

    const getTipoAcao = (item: any): 'critico' | 'resolvido' | 'observacao' => {
        if (item.motivo_resolucao) return 'resolvido'

        const descricao = item.descricao

        const matchPara = descricao.match(/para\s+'([^']+)'/i)
        const destino = matchPara ? matchPara[1].toLowerCase() : descricao.toLowerCase()

        if (
            destino === 'bug' ||
            destino === 'critico' ||
            destino === 'crítico' ||
            destino === 'urgente' ||
            destino === 'erro'
        ) {
            return 'critico'
        }

        if (
            destino === 'lido' ||
            destino === 'resolvido' ||
            destino === 'concluído' ||
            destino === 'concluido' ||
            destino === 'finalizado' ||
            destino === 'aprovado'
        ) {
            return 'resolvido'
        }

        return 'observacao'
    }

    const formatarTexto = (texto: string): string =>
        texto
            .split('_')
            .map(p => p.charAt(0).toUpperCase() + p.slice(1).toLowerCase())
            .join(' ')

    const handleToggleUltimosChats = async () => {
        const novoEstado = !ultimosChatsOpen
        setUltimosChatsOpen(novoEstado)

        if (novoEstado && !mensagens && comentario.chatId) {
            setLoadingMensagens(true)
            try {
                const chat = await listChatMessagesByFeedback(comentario.chatId)
                const msgs: IMessageHistory[] = chat.mensagens ?? []
                const assistantIndex = msgs.findIndex(m => m.codigo === comentario.mensagemId)
                const assistant = assistantIndex !== -1 ? msgs[assistantIndex] : null
                const user = assistantIndex > 0 ? msgs[assistantIndex - 1] : null
                setMensagens({ user, assistant })
            } catch (e) {
                console.error('Erro ao carregar mensagens do chat:', e)
                setMensagens({ user: null, assistant: null })
            } finally {
                setLoadingMensagens(false)
            }
        }
    }

    const historicoContent = (() => {
        if (loadingHistorico) {
            return (
                <Box className='comment-details-modal__loading'>
                    <SimpleLoading />
                </Box>
            )
        }
        if (historico.length === 0) {
            return <Box className='comment-details-modal__detail-value'>Nenhuma ação registrada ainda.</Box>
        }
        return (
            <Box className='historico-modal__timeline'>
                {historico.map(item => {
                    const tipoAcao = getTipoAcao(item)
                    return (
                        <Box
                            key={item.id}
                            className='historico-modal__item'>
                            <Box className='historico-modal__timeline-column'>
                                <Box className={`historico-modal__dot historico-modal__dot--${tipoAcao}`} />
                            </Box>
                            <Box className='historico-modal__date-column'>
                                <Box className='historico-modal__date'>{formatarData(item.data_acao)}</Box>
                                <Box className='historico-modal__time'>{formatarHora(item.data_acao)}</Box>
                            </Box>
                            <Box className='historico-modal__card'>
                                <Box className='historico-modal__card-header'>
                                    <Box className='historico-modal__action-title'>{formatarTexto(item.descricao)}</Box>
                                </Box>
                                <Box className='historico-modal__metadata'>
                                    <Box className='historico-modal__metadata-label'>Enviado por:</Box>
                                    <Box className='historico-modal__metadata-value'>{item.usuario_nome}</Box>
                                </Box>
                                {item.observacoes_equipe && (
                                    <Box className='historico-modal__observation-box'>
                                        <Box className='historico-modal__observation-text'>
                                            {item.observacoes_equipe}
                                        </Box>
                                    </Box>
                                )}
                                {item.motivo_resolucao && (
                                    <Box className='historico-modal__observation-box'>
                                        <Box className='historico-modal__observation-label'>Motivo da resolução:</Box>
                                        <Box className='historico-modal__observation-text'>{item.motivo_resolucao}</Box>
                                    </Box>
                                )}
                            </Box>
                        </Box>
                    )
                })}
            </Box>
        )
    })()

    return (
        <Dialog
            open={open}
            onClose={onClose}
            maxWidth='md'
            fullWidth
            className='comment-details-modal'>
            <Box className='comment-details-modal__header-container'>
                <Box className='comment-details-modal__header'>
                    <Box className='comment-details-modal__title'>{comentario.motivo}</Box>
                    <IconButton
                        onClick={onClose}
                        size='small'
                        className='comment-details-modal__close-btn'>
                        <span className='icon-x' />
                    </IconButton>
                </Box>
                <Box className='comment-details-modal__subtitle'>Detalhes do comentário</Box>
            </Box>

            <DialogContent className='comment-details-modal__content'>
                <Box className='comment-details-modal__detail'>
                    <Box className='comment-details-modal__detail-item'>
                        <Box className='comment-details-modal__detail-label'>Usuário</Box>
                        <Box className='comment-details-modal__detail-value'>{comentario.usuario}</Box>
                    </Box>
                    <Box className='comment-details-modal__detail-item'>
                        <Box className='comment-details-modal__detail-label'>Data</Box>
                        <Box className='comment-details-modal__detail-value'>{formatDate(comentario.data)}</Box>
                    </Box>
                    <Box className='comment-details-modal__detail-item'>
                        <Box className='comment-details-modal__detail-label'>Motivo</Box>
                        <Box className='comment-details-modal__detail-value'>{comentario.motivo}</Box>
                    </Box>
                    <Box className='comment-details-modal__detail-item'>
                        <Box className='comment-details-modal__detail-label'>Modelo</Box>
                        <Box className='comment-details-modal__detail-value'>{comentario.modelo ?? '—'}</Box>
                    </Box>
                    <Box className='comment-details-modal__detail-item'>
                        <Box className='comment-details-modal__detail-label'>Dados Sigilosos:</Box>
                        <Box className='comment-details-modal__detail-value'>{dadosSigilosos}</Box>
                    </Box>
                </Box>

                <Box className='comment-details-modal__section'>
                    <Box className='comment-details-modal__section-title'>Descrição completa:</Box>
                    <Box className='comment-details-modal__description'>{comentario.comentarios}</Box>
                </Box>

                {comentario.autoriza_acesso_interacao === true && (
                    <Accordion
                        expanded={ultimosChatsOpen}
                        onChange={handleToggleUltimosChats}>
                        <AccordionSumary
                            className='comment-details-modal__accordion-summary'
                            summaryClassName='comment-details-modal__summary'
                            summaryTitle='Últimos chats'
                            summaryClassNameTitle='comment-details-modal__summary-title'
                            summaryAriaControls='ultimos-chats-content'
                            summaryId='ultimos-chats-header'
                            expanded={ultimosChatsOpen}
                            handleClick={() => {}}
                            counter={0}
                            hideMenuIcon={true}
                            hideCounter={true}
                        />
                        <AccordionDetails className='comment-details-modal__accordion-details'>
                            {loadingMensagens ? (
                                <Box className='comment-details-modal__loading'>
                                    <SimpleLoading />
                                </Box>
                            ) : (
                                <>
                                    {mensagens?.user && (
                                        <Box className='comment-details-modal__msg comment-details-modal__msg--user'>
                                            {mensagens.user.conteudo}
                                        </Box>
                                    )}
                                    {mensagens?.assistant && (
                                        <Box className='comment-details-modal__msg-assistant-wrapper'>
                                            <Box className='comment-details-modal__msg-assistant-avatar'>
                                                <img
                                                    src={logoSvg}
                                                    alt='ChatTCU'
                                                    width={25}
                                                    height={25}
                                                />
                                            </Box>
                                            <Box className='comment-details-modal__msg-assistant-body'>
                                                {(mensagens.user?.arquivos_busca ||
                                                    mensagens.user?.parametro_modelo_llm) && (
                                                    <Box className='comment-details-modal__msg-tags'>
                                                        {mensagens.user?.arquivos_busca && (
                                                            <Box className='comment-details-modal__msg-base'>
                                                                {mensagens.user.arquivos_busca}
                                                            </Box>
                                                        )}
                                                        {mensagens.user?.parametro_modelo_llm && (
                                                            <Box className='comment-details-modal__msg-modelo'>
                                                                {resolverNomeModelo(
                                                                    mensagens.user.parametro_modelo_llm
                                                                )}
                                                            </Box>
                                                        )}
                                                    </Box>
                                                )}
                                                <Box className='comment-details-modal__msg comment-details-modal__msg--assistant'>
                                                    <MarkdownLink conteudo={mensagens.assistant.conteudo} />
                                                </Box>
                                            </Box>
                                        </Box>
                                    )}
                                    {!mensagens?.user && !mensagens?.assistant && (
                                        <Box className='comment-details-modal__detail-value'>
                                            Mensagens não encontradas.
                                        </Box>
                                    )}
                                </>
                            )}
                        </AccordionDetails>
                    </Accordion>
                )}

                {(comentario.tem_historico === true ||
                    comentario.pontoCritico === true ||
                    (comentario.observacoesPontoCritico !== null && comentario.observacoesPontoCritico !== undefined) ||
                    comentario.resolvido === true) && (
                    <Accordion
                        expanded={historicoOpen}
                        onChange={() => setHistoricoOpen(prev => !prev)}>
                        <AccordionSumary
                            className='comment-details-modal__accordion-summary'
                            summaryClassName='comment-details-modal__summary'
                            summaryTitle='Histórico'
                            summaryClassNameTitle='comment-details-modal__summary-title'
                            summaryAriaControls='historico-content'
                            summaryId='historico-header'
                            expanded={historicoOpen}
                            handleClick={() => {}}
                            counter={0}
                            hideMenuIcon={true}
                            hideCounter={true}
                        />
                        <AccordionDetails className='comment-details-modal__accordion-details'>
                            {historicoContent}
                        </AccordionDetails>
                    </Accordion>
                )}
            </DialogContent>
            <Divider />

            <Box className='comment-details-modal__footer'>
                <Box className='comment-details-modal__footer-actions'>
                    <ButtonUnio
                        variant='outlined'
                        onClick={onClose}>
                        Fechar
                    </ButtonUnio>
                </Box>
            </Box>
        </Dialog>
    )
}

export default CommentDetailsModal
