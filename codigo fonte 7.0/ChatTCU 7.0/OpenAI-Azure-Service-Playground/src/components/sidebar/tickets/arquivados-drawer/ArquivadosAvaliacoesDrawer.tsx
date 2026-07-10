import React, { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import moment from 'moment'
import { useTodosComentarios } from 'src/hooks/useAvaliacoes'
import { useComentarios } from 'src/hooks/useComentarios'
import { useAlert } from 'src/context/AlertContext'
import { IComentario } from 'src/infrastructure/utils/types'
import { convertSituacaoToComentarioBackend } from '../utils/useSituacao'
import { useExportAvaliacoes } from '../utils/useExportAvaliacoes'
import ArquivadosDrawerGeneric from './ArquivadosDrawerGeneric'

interface ArquivadosAvaliacoesDrawerProps {
    open: boolean
    onClose: () => void
    onDesarquivado?: () => void
}

const ArquivadosAvaliacoesDrawer: React.FC<ArquivadosAvaliacoesDrawerProps> = ({ open, onClose, onDesarquivado }) => {
    const { atualizarComentario } = useComentarios()
    const { handleAlert } = useAlert()
    const queryClient = useQueryClient()
    const [page, setPage] = useState(1)
    const [itemsPerPage] = useState(20)
    const [desarquivando, setDesarquivando] = useState<string | null>(null)

    const { comentarios, total, isLoading } = useTodosComentarios({
        situacao: 'arquivado',
        pagina: page,
        por_pagina: itemsPerPage,
        ordenar_por: 'data',
        ordem: 'desc'
    })

    const { handleExport } = useExportAvaliacoes({
        filtros: { situacao: 'arquivado', ordenar_por: 'data', ordem: 'desc' },
        total,
        count: total,
        dadosCarregados: comentarios
    })

    const handleDesarquivar = async (comentario: IComentario) => {
        setDesarquivando(comentario.id.toString())
        try {
            const data = convertSituacaoToComentarioBackend('pendente', '')
            await atualizarComentario(
                comentario.chatId?.toString() ?? '',
                comentario.mensagemId?.toString() ?? '',
                data
            )
            await queryClient.invalidateQueries({ queryKey: ['todos-comentarios'] })
            handleAlert('success', 'Feedback desarquivado')
            onDesarquivado?.()
            onClose()
        } catch (error) {
            console.error('Erro ao desarquivar:', error)
            handleAlert('error', 'Erro ao desarquivar feedback')
        } finally {
            setDesarquivando(null)
        }
    }

    const formatDate = (d: string) => moment(d).format('DD/MM/YYYY')

    const columns = [
        { label: 'Avaliação', render: (c: IComentario) => c.avaliacao },
        { label: 'Usuário', render: (c: IComentario) => c.usuario },
        { label: 'Data', render: (c: IComentario) => formatDate(c.data) },
        { label: 'Motivo da avaliação', render: (c: IComentario) => c.motivo },
        {
            label: 'Comentários',
            render: (c: IComentario) => c.comentarios,
            className: 'arquivados-drawer__text-cell'
        }
    ]

    return (
        <ArquivadosDrawerGeneric
            open={open}
            onClose={onClose}
            title='Feedbacks arquivados'
            items={comentarios}
            total={total}
            isLoading={isLoading}
            columns={columns}
            getItemId={(c: IComentario) => c.id.toString()}
            desarquivando={desarquivando}
            onDesarquivar={handleDesarquivar}
            onExport={handleExport}
            page={page}
            onPageChange={setPage}
            itemsPerPage={itemsPerPage}
        />
    )
}

export default ArquivadosAvaliacoesDrawer
