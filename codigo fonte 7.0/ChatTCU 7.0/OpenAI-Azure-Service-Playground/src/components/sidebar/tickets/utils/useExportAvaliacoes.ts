import dayjs from 'dayjs'
import { exportarTodosComentarios, listarTodosComentarios } from 'src/infrastructure/api'
import { IComentario, IFiltrosComentarios } from 'src/infrastructure/utils/types'
import { getSituacaoLabel } from '../situacao-select/SituacaoSelect'
import { useExportDados } from './useExportDados'

function derivarSituacao(c: IComentario): string {
    if (c.resolvido) return getSituacaoLabel('resolvido')
    if (c.is_critical || c.pontoCritico) return getSituacaoLabel('critico')
    return getSituacaoLabel('nao_analisado')
}

interface UseExportAvaliacoesParams {
    filtros: IFiltrosComentarios
    total: number
    count: number
    dadosCarregados: IComentario[]
}

export function useExportAvaliacoes({ filtros, total, count, dadosCarregados }: UseExportAvaliacoesParams) {
    const tipoLabelMap: Record<string, string> = { LIKED: 'Gostei', DISLIKED: 'Não gostei' }
    const tipoLabel = filtros.tipo ? tipoLabelMap[filtros.tipo] ?? 'Todos' : 'Todos'

    return useExportDados({
        filtros,
        total,
        count,
        dadosCarregados,
        fetchAll: async f => {
            const r = await listarTodosComentarios(f)
            return { items: r.comentarios, total: r.total }
        },
        fetchExportAll: async () => {
            const r = await exportarTodosComentarios(filtros)
            return { items: r.comentarios }
        },
        getColumns: () => [
            { header: 'Avaliação', accessor: (c: IComentario) => c.avaliacao },
            { header: 'Usuário', accessor: (c: IComentario) => c.usuario },
            { header: 'Data', accessor: (c: IComentario) => dayjs(c.data).format('DD/MM/YYYY') },
            { header: 'Motivo', accessor: (c: IComentario) => c.motivo ?? '' },
            { header: 'Comentário', accessor: (c: IComentario) => c.comentarios ?? '' },
            { header: 'Situação', accessor: (c: IComentario) => derivarSituacao(c) }
        ],
        filenamePrefix: `avaliacoes_${filtros.tipo?.toLowerCase() ?? 'todas'}`,
        title: `Gestão de Comentários — ${tipoLabel}`
    })
}
