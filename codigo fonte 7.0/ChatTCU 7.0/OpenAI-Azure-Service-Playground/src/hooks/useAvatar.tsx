import { useQuery } from '@tanstack/react-query'
import { buscarAvatar } from '../infrastructure/api'

const AVATAR_QUERY_KEY = ['avatar-image'] as const

export const useAvatar = () => {
    const {
        data: avatarBase64,
        isLoading,
        isError,
        error,
        refetch
    } = useQuery({
        queryKey: AVATAR_QUERY_KEY,
        queryFn: buscarAvatar,
        staleTime: 24 * 60 * 60 * 1000,
        cacheTime: 24 * 60 * 60 * 1000,
        refetchOnWindowFocus: false,
        retry: 1
    })

    const avatar = isError ? null : avatarBase64 ?? null

    return {
        avatar,
        isLoading,
        isError,
        error,
        refetch
    }
}
