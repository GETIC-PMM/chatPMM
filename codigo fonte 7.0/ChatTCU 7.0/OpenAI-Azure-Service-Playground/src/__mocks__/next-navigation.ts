// Mock de next/navigation para uso do NextStep com Vite + React Router
// O NextStep foi originalmente feito para Next.js, mas podemos usar com React Router

export const useRouter = () => ({
    push: (url: string) => {
        if (typeof window !== 'undefined') {
            window.location.href = url
        }
    },
    replace: (url: string) => {
        if (typeof window !== 'undefined') {
            window.location.replace(url)
        }
    },
    back: () => {
        if (typeof window !== 'undefined') {
            window.history.back()
        }
    },
    forward: () => {
        if (typeof window !== 'undefined') {
            window.history.forward()
        }
    },
    refresh: () => {
        if (typeof window !== 'undefined') {
            window.location.reload()
        }
    },
    prefetch: () => {
        // No-op for Vite
    }
})

export const usePathname = () => {
    if (typeof window !== 'undefined') {
        return window.location.pathname
    }
    return '/'
}

export const useSearchParams = () => {
    if (typeof window !== 'undefined') {
        return new URLSearchParams(window.location.search)
    }
    return new URLSearchParams()
}

export const useParams = () => {
    return {}
}

export default {
    useRouter,
    usePathname,
    useSearchParams,
    useParams
}
