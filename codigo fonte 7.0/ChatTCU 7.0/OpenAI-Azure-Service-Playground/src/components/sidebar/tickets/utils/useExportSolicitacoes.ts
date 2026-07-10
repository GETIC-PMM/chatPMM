import dayjs from 'dayjs'
import { exportarTodasSolicitacoes, listarTodasSolicitacoes } from 'src/infrastructure/api'
import { ISolicitacao, IFiltrosSolicitacao } from 'src/infrastructure/utils/types'
import { getSituacaoLabel } from '../situacao-select/SituacaoSelect'
import { useExportDados } from './useExportDados'

function derivarSituacao(s: ISolicitacao): string {
    if (s.resolvido) return getSituacaoLabel('resolvido')
    if (s.is_critical) return getSituacaoLabel('critico')
    return getSituacaoLabel('nao_analisado')
}

interface UseExportSolicitacoesParams {
    filtros: IFiltrosSolicitacao
    total: number
    count: number
    dadosCarregados: ISolicitacao[]
}

export function useExportSolicitacoes({ filtros, total, count, dadosCarregados }: UseExportSolicitacoesParams) {
    return useExportDados({
        filtros,
        total,
        count,
        dadosCarregados,
        fetchAll: async f => {
            const r = await listarTodasSolicitacoes(f)
            return { items: r.solicitacoes, total: r.total }
        },
        fetchExportAll: async () => {
            const r = await exportarTodasSolicitacoes(filtros)
            return { items: r.solicitacoes }
        },
        getColumns: () => [
            { header: 'Tipo', accessor: (s: ISolicitacao) => s.tipo },
            { header: 'Usuário', accessor: (s: ISolicitacao) => s.usuario_nome },
            { header: 'Data', accessor: (s: ISolicitacao) => dayjs(s.data_criacao).format('DD/MM/YYYY') },
            { header: 'Descrição', accessor: (s: ISolicitacao) => s.descricao ?? '' },
            { header: 'Situação', accessor: (s: ISolicitacao) => derivarSituacao(s) }
        ],
        filenamePrefix: `solicitacoes_${filtros.tipo ?? 'todas'}`,
        title: 'Gestão de Solicitações'
    })
}
