import { useCallback, useEffect, useState } from 'react'
import { IComentario } from 'src/infrastructure/utils/types'
import { useComentarios } from 'src/hooks/useComentarios'
import { useQueryClient } from '@tanstack/react-query'

interface ObservationState {
    id: string
    text: string
}

interface UseCriticalPointsReturn {
    criticalPointIds: Set<string>
    observations: Map<string, ObservationState>
    handleAdicionarPontoCritico: (comentarioId: string, chatId: string, msgId: string) => Promise<void>
    handleRemoveCriticalPoint: (comentarioId: string, chatId: string, msgId: string) => Promise<void>
    handleConfirmObservation: (
        comentarioId: string,
        chatId: string,
        msgId: string,
        observationText: string
    ) => Promise<void>
    handleRemoveObservation: (comentarioId: string, chatId: string, msgId: string) => Promise<void>
}

interface UseCommentCriticalPointsOptions {
    onAfterUpdate?: () => void
}

export const useCommentCriticalPoints = (
    comentarios: IComentario[],
    options?: UseCommentCriticalPointsOptions
): UseCriticalPointsReturn => {
    const [criticalPointIds, setCriticalPointIds] = useState<Set<string>>(new Set())
    const [observations, setObservations] = useState<Map<string, ObservationState>>(new Map())

    const { atualizarComentario } = useComentarios()
    const queryClient = useQueryClient()

    useEffect(() => {
        if (!comentarios || comentarios.length === 0) return

        const newCriticalIds = new Set<string>()
        const newObservations = new Map<string, ObservationState>()

        comentarios.forEach((comentario: IComentario) => {
            if (comentario.pontoCritico) {
                newCriticalIds.add(comentario.id.toString())
            }
            if (comentario.observacoesPontoCritico) {
                newObservations.set(comentario.id.toString(), {
                    id: comentario.id.toString(),
                    text: comentario.observacoesPontoCritico
                })
            }
        })

        const criticalChanged =
            newCriticalIds.size !== criticalPointIds.size ||
            Array.from(newCriticalIds).some(id => !criticalPointIds.has(id))

        const observationsChanged =
            newObservations.size !== observations.size ||
            Array.from(newObservations.keys()).some(
                id => !observations.has(id) || observations.get(id)?.text !== newObservations.get(id)?.text
            )

        if (criticalChanged) {
            setCriticalPointIds(newCriticalIds)
        }
        if (observationsChanged) {
            setObservations(newObservations)
        }
    }, [comentarios, criticalPointIds, observations])

    const handleAdicionarPontoCritico = useCallback(
        async (comentarioId: string, chaId: string, msgId: string) => {
            try {
                setCriticalPointIds(prev => new Set(prev).add(comentarioId))
                await atualizarComentario(chaId, msgId, { ponto_critico: true })
                queryClient.setQueriesData({ queryKey: ['todos-comentarios'] }, (oldData: any) => {
                    if (!oldData?.comentarios) return oldData
                    return {
                        ...oldData,
                        comentarios: oldData.comentarios.map((c: IComentario) =>
                            c.id.toString() === comentarioId ? { ...c, pontoCritico: true } : c
                        )
                    }
                })
                if (options?.onAfterUpdate) {
                    options.onAfterUpdate()
                }
            } catch (error) {
                console.error('Erro ao marcar como crítico:', error)
                setCriticalPointIds(prev => {
                    const newSet = new Set(prev)
                    newSet.delete(comentarioId)
                    return newSet
                })
            }
        },
        [atualizarComentario, options, queryClient]
    )

    const handleRemoveCriticalPoint = useCallback(
        async (comentarioId: string, chaId: string, msgId: string) => {
            try {
                setCriticalPointIds(prev => {
                    const newSet = new Set(prev)
                    newSet.delete(comentarioId)
                    return newSet
                })
                await atualizarComentario(chaId, msgId, { ponto_critico: false })
                queryClient.setQueriesData({ queryKey: ['todos-comentarios'] }, (oldData: any) => {
                    if (!oldData?.comentarios) return oldData
                    return {
                        ...oldData,
                        comentarios: oldData.comentarios.map((c: IComentario) =>
                            c.id.toString() === comentarioId ? { ...c, pontoCritico: false } : c
                        )
                    }
                })
                if (options?.onAfterUpdate) {
                    options.onAfterUpdate()
                }
            } catch (error) {
                console.error('Erro ao desmarcar crítico:', error)
                setCriticalPointIds(prev => new Set(prev).add(comentarioId))
            }
        },
        [atualizarComentario, options, queryClient]
    )

    const handleConfirmObservation = useCallback(
        async (comentarioId: string, chaId: string, msgId: string, observationText: string) => {
            try {
                setObservations(prev => {
                    const newMap = new Map(prev)
                    if (observationText.trim()) {
                        newMap.set(chaId, { id: comentarioId, text: observationText })
                    } else {
                        newMap.delete(comentarioId)
                    }
                    return newMap
                })
                await atualizarComentario(chaId, msgId, {
                    observacoes_ponto_critico: observationText.trim() ?? ''
                })
                queryClient.setQueriesData({ queryKey: ['todos-comentarios'] }, (oldData: any) => {
                    if (!oldData?.comentarios) return oldData
                    return {
                        ...oldData,
                        comentarios: oldData.comentarios.map((c: IComentario) =>
                            c.id.toString() === comentarioId
                                ? { ...c, observacoesPontoCritico: observationText.trim() ?? '' }
                                : c
                        )
                    }
                })
            } catch (error) {
                console.error('Erro ao salvar observação:', error)
                setObservations(prev => {
                    const newMap = new Map(prev)
                    newMap.delete(comentarioId)
                    return newMap
                })
            }
        },
        [atualizarComentario, queryClient]
    )

    const handleRemoveObservation = useCallback(
        async (comentarioId: string, chaId: string, msgId: string) => {
            try {
                setObservations(prev => {
                    const newMap = new Map(prev)
                    newMap.delete(comentarioId)
                    return newMap
                })
                await atualizarComentario(chaId, msgId, {
                    observacoes_ponto_critico: ''
                })
                queryClient.setQueriesData({ queryKey: ['todos-comentarios'] }, (oldData: any) => {
                    if (!oldData?.comentarios) return oldData
                    return {
                        ...oldData,
                        comentarios: oldData.comentarios.map((c: IComentario) =>
                            c.id.toString() === comentarioId ? { ...c, observacoesPontoCritico: '' } : c
                        )
                    }
                })
            } catch (error) {
                console.error('Erro ao remover observação:', error)
                const comentario = comentarios.find(c => c.id.toString() === comentarioId)
                if (comentario?.observacoes_equipe) {
                    setObservations(prev => {
                        const newMap = new Map(prev)
                        newMap.set(comentarioId, { id: comentarioId, text: comentario.observacoes_equipe! })
                        return newMap
                    })
                }
            }
        },
        [atualizarComentario, comentarios, queryClient]
    )

    return {
        criticalPointIds,
        observations,
        handleAdicionarPontoCritico,
        handleRemoveCriticalPoint,
        handleConfirmObservation,
        handleRemoveObservation
    }
}
