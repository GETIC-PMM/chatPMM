import { AxiosError } from 'axios'
import { useMutation } from '@tanstack/react-query'
import { deleteAgente, findAgenteById, inserirAgente, updateAgente } from '../infrastructure/api'

export interface MutationHandlers {
    onSuccess: (message: string, show?: boolean) => void
    onError: (message: string, show?: boolean) => void
}

interface ErrorResponse {
    mensagem: string
}

export const useStoreMutations = (handlers: MutationHandlers) => {
    const onBundaryError = (error: AxiosError) => {
        const responseStatus = error.response?.status
        return responseStatus === 401 || responseStatus === 403
    }
    const mutateSaveAgent = useMutation(async (formattedData: any) => await inserirAgente(formattedData), {
        onSuccess: () => {
            handlers.onSuccess('Agente criado com sucesso!')
        },
        onError: (error: AxiosError) => {
            const errorMessage = (error.response?.data as ErrorResponse).mensagem
            handlers.onError(errorMessage)
        },
        useErrorBoundary: onBundaryError
    })

    const mutateDeleteAgent = useMutation(async (agente: any) => await deleteAgente(agente), {
        onSuccess: () => {
            handlers.onSuccess('Agente excluido com sucesso!')
        },
        onError: (error: AxiosError) => {
            const errorMessage = (error.response?.data as ErrorResponse).mensagem
            handlers.onError(errorMessage)
        },
        useErrorBoundary: onBundaryError
    })

    const mutateFindAgentById = useMutation(async (id_agente: string) => await findAgenteById(id_agente), {
        onSuccess: data => {
            return data
        },
        onError: (error: AxiosError) => {
            const errorMessage = (error.response?.data as ErrorResponse).mensagem
            handlers.onError(errorMessage)
        },
        useErrorBoundary: onBundaryError
    })

    const mutateUpdateAgent = useMutation(async (agente: any) => await updateAgente(agente), {
        onSuccess: () => {
            handlers.onSuccess('Agente alterado com sucesso!')
        },
        onError: (error: AxiosError) => {
            const errorMessage = (error.response?.data as ErrorResponse).mensagem
            handlers.onError(errorMessage)
        },
        useErrorBoundary: onBundaryError
    })

    return {
        mutateFindAgentById,
        mutateSaveAgent,
        mutateDeleteAgent,
        mutateUpdateAgent
    }
}
