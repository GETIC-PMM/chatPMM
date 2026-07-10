import moment from 'moment'
import React from 'react'
import { IHistoricoAcao } from 'src/infrastructure/utils/types'

import { Dialog, DialogTitle, DialogContent, IconButton, Box } from '@mui/material'
import CloseIcon from '@mui/icons-material/Close'

import 'moment/locale/pt-br'

import './HistoricoModal.scss'

interface HistoricoModalProps {
    open: boolean
    solicitacaoId: string
    historico: IHistoricoAcao[]
    onClose: () => void
}

moment.locale('pt-br')

const HistoricoModal: React.FC<HistoricoModalProps> = ({ open, historico, onClose }) => {
    const getTipoAcao = (item: IHistoricoAcao): 'critico' | 'resolvido' | 'observacao' => {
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

    const formatarTexto = (texto: string): string => {
        return texto
            .split('_')
            .map(palavra => palavra.charAt(0).toUpperCase() + palavra.slice(1).toLowerCase())
            .join(' ')
    }

    const formatarData = (dataISO: string) => {
        return moment(dataISO).format('DD/MM/YYYY')
    }

    const formatarHora = (dataISO: string) => {
        return moment(dataISO).format('HH:mm')
    }

    return (
        <Dialog
            open={open}
            onClose={onClose}
            maxWidth='md'
            fullWidth
            PaperProps={{ className: 'historico-modal__paper' }}>
            <DialogTitle className='historico-modal__header'>
                <Box className='historico-modal__header-top'>
                    <Box className='historico-modal__title'>Histórico de Ações</Box>
                    <IconButton
                        onClick={onClose}
                        size='small'
                        className='historico-modal__close-button'>
                        <CloseIcon />
                    </IconButton>
                </Box>
                <Box className='historico-modal__subtitle'>Timeline de eventos do sistema</Box>
            </DialogTitle>

            <DialogContent className='historico-modal__content'>
                {historico.length === 0 ? (
                    <Box className='historico-modal__empty-state'>
                        <Box>Nenhuma ação registrada ainda</Box>
                    </Box>
                ) : (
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
                                            <Box className='historico-modal__action-title'>
                                                {formatarTexto(item.descricao)}
                                            </Box>
                                        </Box>

                                        <Box className='historico-modal__metadata'>
                                            <Box className='historico-modal__metadata-label'>Enviado por:</Box>
                                            <Box className='historico-modal__metadata-value'>{item.usuario_nome}</Box>
                                        </Box>
                                        {(() => {
                                            return item.observacoes_equipe ? (
                                                <Box className='historico-modal__observation-box'>
                                                    <Box className='historico-modal__observation-text'>
                                                        {item.observacoes_equipe}
                                                    </Box>
                                                </Box>
                                            ) : null
                                        })()}

                                        {(() => {
                                            return item.motivo_resolucao ? (
                                                <Box className='historico-modal__observation-box'>
                                                    <Box className='historico-modal__observation-label'>
                                                        Motivo da resolução:
                                                    </Box>
                                                    <Box className='historico-modal__observation-text'>
                                                        {item.motivo_resolucao}
                                                    </Box>
                                                </Box>
                                            ) : null
                                        })()}
                                    </Box>
                                </Box>
                            )
                        })}
                    </Box>
                )}
            </DialogContent>
        </Dialog>
    )
}

export default HistoricoModal
