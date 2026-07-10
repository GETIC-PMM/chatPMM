import { useState } from 'react'
import { ISolicitacao, IComentario } from 'src/infrastructure/utils/types'
import { SituacaoType } from '../situacao-select/SituacaoSelect'

interface UseSituacaoProps<T> {
    onUpdate: (item: T, data: any) => Promise<void>
    convertToBackend: (situacao: SituacaoType, nota: string) => any
    onSuccess?: (situacao: SituacaoType) => void
}

export const useSituacao = <T extends ISolicitacao | IComentario>({
    onUpdate,
    convertToBackend,
    onSuccess
}: UseSituacaoProps<T>) => {
    const [isSituacaoModalOpen, setIsSituacaoModalOpen] = useState(false)
    const [selectedItemForSituacao, setSelectedItemForSituacao] = useState<T | null>(null)

    const handleOpenSituacaoModal = (item: T) => {
        setSelectedItemForSituacao(item)
        setIsSituacaoModalOpen(true)
    }

    const handleCloseSituacaoModal = () => {
        setIsSituacaoModalOpen(false)
        setSelectedItemForSituacao(null)
    }

    const handleSaveSituacao = async (item: T, situacao: SituacaoType, nota: string): Promise<void> => {
        const updateData = convertToBackend(situacao, nota)
        await onUpdate(item, updateData)
        onSuccess?.(situacao)
    }

    return {
        isSituacaoModalOpen,
        selectedItemForSituacao,
        handleOpenSituacaoModal,
        handleCloseSituacaoModal,
        handleSaveSituacao
    }
}

export const convertSituacaoToSolicitacaoBackend = (situacao: SituacaoType, nota: string): any => {
    const baseUpdate: any = {
        observacoes_equipe: nota.trim() || null
    }

    switch (situacao) {
        case 'bug':
            return { ...baseUpdate, is_critical: true, resolvido: false, melhoria: false }
        case 'melhoria':
            return { ...baseUpdate, melhoria: true, is_critical: false, resolvido: false }
        case 'arquivado':
            return {
                ...baseUpdate,
                resolvido: true,
                motivo_resolucao: nota.trim() || '',
                is_critical: false,
                melhoria: false
            }
        case 'verificado':
            return { observacoes_equipe: nota.trim() || '', is_critical: false, resolvido: false, melhoria: false }
        case 'pendente':
        default:
            return { observacoes_equipe: null, is_critical: false, resolvido: false, melhoria: false }
    }
}

export const convertSituacaoToComentarioBackend = (situacao: SituacaoType, nota: string): any => {
    switch (situacao) {
        case 'bug':
            return {
                situacao: 'bug',
                ponto_critico: true,
                observacoes_ponto_critico: nota.trim() || null,
                resolvido: false,
                melhoria: false,
                motivo_resolucao: null
            }
        case 'melhoria':
            return {
                situacao: 'melhoria',
                ponto_critico: false,
                observacoes_ponto_critico: nota.trim() || null,
                resolvido: false,
                melhoria: true,
                motivo_resolucao: null
            }
        case 'arquivado':
            return {
                situacao: 'arquivado',
                ponto_critico: false,
                observacoes_ponto_critico: null,
                resolvido: true,
                melhoria: false,
                motivo_resolucao: nota.trim() || null
            }
        case 'verificado':
            return {
                situacao: 'verificado',
                ponto_critico: false,
                observacoes_ponto_critico: nota.trim() || null,
                resolvido: false,
                melhoria: false,
                motivo_resolucao: null
            }
        case 'pendente':
        default:
            return {
                situacao: 'pendente',
                ponto_critico: false,
                observacoes_ponto_critico: null,
                resolvido: false,
                melhoria: false,
                motivo_resolucao: null
            }
    }
}
