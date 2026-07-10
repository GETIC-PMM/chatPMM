import { useCallback } from 'react'
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { useAgent } from '../context/AgentContext'
import { IChat } from '../infrastructure/utils/types'
import { useQueryClient } from '@tanstack/react-query'
import {
    atualizaBasesConhecimentosSelecionadoNoCache,
    getBasesConhecimentosByValue
} from '../components/sidebar/history/BasesConhecimentosAccordion'

const makePath = (chat: IChat | null) => {
    if (chat) return chat.id_agente ? `/agent/${chat.id_agente}/chat/${chat.id}` : `/chat/${chat.id}`
    return '/'
}

const getChatIdOrTempChatId = (chat: IChat) => {
    return chat.id ?? chat.temp_chat_id
}

export const useChatNavigation = (options: {
    setActiveChat: (chat: IChat | null) => void
    setSelectedAgent: (agent: any) => void
    setFilesSelected: (files: any[]) => void
    cachedChats?: IChat[]
}) => {
    const navigate = useNavigate()
    const location = useLocation()
    const [searchParams] = useSearchParams()
    const { setAgentId } = useAgent()
    const queryClient = useQueryClient()

    const handleDefaultNavigation = useCallback(() => {
        const defaultAgent = getBasesConhecimentosByValue(queryClient, null)
        options.setActiveChat(null)
        atualizaBasesConhecimentosSelecionadoNoCache(queryClient, defaultAgent)
        options.setSelectedAgent(defaultAgent)
        options.setFilesSelected([])
        queryClient.invalidateQueries({ queryKey: ['listFolders'] })
        setAgentId(null)
    }, [options, queryClient])

    const handleRegularNavigation = useCallback(
        (chat: IChat) => {
            const targetChatId = getChatIdOrTempChatId(chat)

            if (!targetChatId) {
                return
            }

            const targetChat: IChat = {
                ...chat,
                id: targetChatId
            }

            const basePath = makePath(targetChat)
            const path = chat.arquivado ? `${basePath}?tab=archive` : basePath

            const currentPathname = location.pathname
            const currentFullPath = `${location.pathname}${location.search}`

            const isComingFromAgent = currentPathname.includes('/agent/')
            const targetIsAgentRoute = path.includes('/agent/')

            if (isComingFromAgent && !targetIsAgentRoute) {
                setAgentId(null)
            }

            if (options.cachedChats) {
                const cached =
                    options.cachedChats.find(c => c.id === targetChatId) ||
                    options.cachedChats.find(c => c.temp_chat_id === targetChatId)

                if (cached) {
                    options.setActiveChat({ ...cached, arquivado: chat.arquivado ?? cached.arquivado })
                }
            }

            if (currentFullPath !== path) {
                navigate(path)
            }
        },
        [location.pathname, location.search, navigate, setAgentId, options]
    )

    const openChatUrl = useCallback(
        (chat: IChat | null, newChat?: boolean) => {
            if (chat) {
                return handleRegularNavigation(chat)
            }

            let path = '/'
            const currentTab = searchParams.get('tab')

            if (!newChat) {
                if (currentTab === 'archive') {
                    path = '/?tab=archive'
                } else if (currentTab === 'share') {
                    path = '/?tab=share'
                }
            }

            navigate(path)

            // CORREÇÃO 🟡: usar microtask via Promise.resolve() é válido aqui
            // para não bloquear a navegação, mas mantemos explícito para clareza.
            Promise.resolve().then(() => {
                handleDefaultNavigation()
            })
        },
        [handleRegularNavigation, handleDefaultNavigation, navigate, searchParams, location.pathname]
    )

    return {
        openChatUrl,
        handleRegularNavigation,
        handleDefaultNavigation
    }
}
