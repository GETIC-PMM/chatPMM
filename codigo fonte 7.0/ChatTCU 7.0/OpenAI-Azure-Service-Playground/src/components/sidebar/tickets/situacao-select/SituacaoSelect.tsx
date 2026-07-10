import { Box } from '@mui/material'
import React from 'react'

import './SituacaoSelect.scss'
import { IComentario, ISolicitacao } from 'src/infrastructure/utils/types'

interface SituacaoSelectProps {
    item: ISolicitacao | IComentario
    onClick: (event: React.MouseEvent<HTMLDivElement>) => void
    showResolvido?: boolean
}

export type SituacaoType = 'pendente' | 'verificado' | 'bug' | 'melhoria' | 'arquivado'

const isSolicitacao = (item: ISolicitacao | IComentario): item is ISolicitacao => {
    if (!item) return false
    return 'usuario_id' in item
}

export const getSituacaoFromItem = (item: ISolicitacao | IComentario, showResolvido: boolean): SituacaoType => {
    if (!item) return 'pendente'
    if (showResolvido && item.resolvido === true) return 'arquivado'

    if (isSolicitacao(item)) {
        if (item.is_critical) return 'bug'
        if (item.melhoria === true) return 'melhoria'
        if (item.observacoes_equipe !== null && item.observacoes_equipe !== undefined) return 'verificado'
        return 'pendente'
    }

    const comentario = item as IComentario
    if (comentario.melhoria === true) return 'melhoria'
    if (comentario.pontoCritico) return 'bug'
    if (comentario.observacoesPontoCritico !== null && comentario.observacoesPontoCritico !== undefined)
        return 'verificado'
    return 'pendente'
}

export const getSituacaoLabel = (situacao: SituacaoType): string => {
    const labels: Record<SituacaoType, string> = {
        pendente: 'Pendente',
        verificado: 'Verificado',
        bug: 'Bug',
        melhoria: 'Melhoria',
        arquivado: 'Arquivado'
    }
    return labels[situacao]
}

export const getSituacaoColor = (situacao: SituacaoType): string => {
    const colors: Record<SituacaoType, string> = {
        pendente: '#757575',
        verificado: '#1976D2',
        bug: '#D32F2F',
        melhoria: '#ED6C02',
        arquivado: '#2E7D32'
    }
    return colors[situacao]
}

const SituacaoSelect: React.FC<SituacaoSelectProps> = ({ item, onClick, showResolvido = true }) => {
    const situacao = getSituacaoFromItem(item, showResolvido)
    const label = getSituacaoLabel(situacao)

    const handleClick = (e: React.MouseEvent<HTMLDivElement>) => {
        e.preventDefault()
        e.stopPropagation()
        onClick(e)
    }

    return (
        <Box
            onClick={handleClick}
            className={`situacao-select situacao-select--${situacao}`}
            sx={{
                cursor: 'pointer',
                pointerEvents: 'all',
                zIndex: 1
            }}>
            <span className='situacao-select__label'>{label}</span>
            <span className='situacao-select__icon icon-chevron-down' />
        </Box>
    )
}

export default SituacaoSelect
