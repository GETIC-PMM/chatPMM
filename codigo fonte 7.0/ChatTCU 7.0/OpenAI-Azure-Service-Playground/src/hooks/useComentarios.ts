import { useMutation, useQueryClient } from '@tanstack/react-query'
import { atualizarComentarioApi } from 'src/infrastructure/api'

import { IAvaliacaoUpdateData } from 'src/infrastructure/utils/types'

const COMENTARIOS_QUERY_KEY = ['comentarios'] as const
const MEUS_COMENTARIOS_QUERY_KEY = ['meus-comentarios'] as const
const TODOS_COMENTARIOS_QUERY_KEY = ['todas-comentarios'] as const

export const useComentarios = () => {
    const queryClient = useQueryClient()

    const atualizarComentarioMutation = useMutation({
        mutationFn: ({ chatId, msgId, dados }: { chatId: string; msgId: string; dados: IAvaliacaoUpdateData }) =>
            atualizarComentarioApi(chatId, msgId, dados),
        onSuccess: (data, variables) => {
            queryClient.invalidateQueries({ queryKey: MEUS_COMENTARIOS_QUERY_KEY })
            queryClient.invalidateQueries({ queryKey: TODOS_COMENTARIOS_QUERY_KEY })
            queryClient.setQueryData([COMENTARIOS_QUERY_KEY, variables.chatId], data)
        }
    })

    const atualizarComentario = async (
        chatId: string,
        msgId: string,
        dados: IAvaliacaoUpdateData
    ): Promise<{ status: number; mensagem: string }> => {
        return await atualizarComentarioMutation.mutateAsync({ chatId, msgId, dados })
    }

    return {
        // Mutations
        atualizarComentario,

        // Loading states
        isAtualizandoComentario: atualizarComentarioMutation.isLoading,

        // Errors
        erroAtualizarComentario: atualizarComentarioMutation.error
    }
}
