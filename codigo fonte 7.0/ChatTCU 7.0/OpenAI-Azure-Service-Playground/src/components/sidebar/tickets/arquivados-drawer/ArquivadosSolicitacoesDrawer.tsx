import React, { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import moment from 'moment'
import { useTodasSolicitacoes, useSolicitacoes } from 'src/hooks/useSolicitacoes'
import { useAlert } from 'src/context/AlertContext'
import { ISolicitacao } from 'src/infrastructure/utils/types'
import { convertSituacaoToSolicitacaoBackend } from '../utils/useSituacao'
import { useExportSolicitacoes } from '../utils/useExportSolicitacoes'
import { getTipoLabel } from '../help-center/gestao-solicitacoes/solicitacoesSort.utils'
import ArquivadosDrawerGeneric from './ArquivadosDrawerGeneric'

interface ArquivadosSolicitacoesDrawerProps {
    open: boolean
    onClose: () => void
    onDesarquivado?: () => void
}

const ArquivadosSolicitacoesDrawer: React.FC<ArquivadosSolicitacoesDrawerProps> = ({
    open,
    onClose,
    onDesarquivado
}) => {
    const { atualizarSolicitacao } = useSolicitacoes()
    const { handleAlert } = useAlert()
    const queryClient = useQueryClient()
    const [page, setPage] = useState(1)
    const [itemsPerPage] = useState(20)
    const [desarquivando, setDesarquivando] = useState<string | null>(null)

    const { solicitacoes, total, isLoading } = useTodasSolicitacoes({
        situacao: 'arquivado',
        pagina: page,
        por_pagina: itemsPerPage,
        ordenar_por: 'data_criacao',
        ordem: 'desc'
    })

    const { handleExport } = useExportSolicitacoes({
        filtros: { situacao: 'arquivado', ordenar_por: 'data_criacao', ordem: 'desc' },
        total,
        count: total,
        dadosCarregados: solicitacoes
    })

    const handleDesarquivar = async (solicitacao: ISolicitacao) => {
        setDesarquivando(solicitacao.id)
        try {
            const data = convertSituacaoToSolicitacaoBackend('pendente', '')
            await atualizarSolicitacao(solicitacao.id, data)
            await queryClient.invalidateQueries({ queryKey: ['todas-solicitacoes'] })
            handleAlert('success', 'Solicitação desarquivada')
            onDesarquivado?.()
            onClose()
        } catch (error) {
            console.error('Erro ao desarquivar:', error)
            handleAlert('error', 'Erro ao desarquivar solicitação')
        } finally {
            setDesarquivando(null)
        }
    }

    const formatDate = (d: string) => moment(d).format('DD/MM/YYYY')

    const columns = [
        { label: 'Tipo', render: (s: ISolicitacao) => getTipoLabel(s.tipo) },
        { label: 'Usuário', render: (s: ISolicitacao) => s.usuario_nome },
        { label: 'Data', render: (s: ISolicitacao) => formatDate(s.data_criacao) },
        {
            label: 'Descrição',
            render: (s: ISolicitacao) => s.descricao,
            className: 'arquivados-drawer__text-cell'
        }
    ]

    return (
        <ArquivadosDrawerGeneric
            open={open}
            onClose={onClose}
            title='Solicitações arquivadas'
            items={solicitacoes}
            total={total}
            isLoading={isLoading}
            columns={columns}
            getItemId={(s: ISolicitacao) => s.id}
            desarquivando={desarquivando}
            onDesarquivar={handleDesarquivar}
            onExport={handleExport}
            page={page}
            onPageChange={setPage}
            itemsPerPage={itemsPerPage}
        />
    )
}

export default ArquivadosSolicitacoesDrawer
