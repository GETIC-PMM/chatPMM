import React, { useCallback, useEffect, useRef, useState } from 'react'
import { Card, CardContent, Typography, Box, Skeleton, useTheme } from '@mui/material'

type LinkPreviewData = {
    title?: string
    description?: string
    image?: string
    url: string
    domain?: string
}

type Props = {
    url: string
}

const STORAGE_KEY_PREFIX = 'lpc:'
const memoryCache = new Map<string, LinkPreviewData>()

const readCache = (url: string): LinkPreviewData | null => {
    if (memoryCache.has(url)) return memoryCache.get(url)!
    try {
        const raw = sessionStorage.getItem(STORAGE_KEY_PREFIX + url)
        if (raw) {
            const parsed = JSON.parse(raw) as LinkPreviewData
            memoryCache.set(url, parsed)
            return parsed
        }
    } catch (e) {
        console.warn('[LinkPreviewCard] Erro ao ler cache do sessionStorage:', e)
    }
    return null
}

const writeCache = (url: string, data: LinkPreviewData) => {
    memoryCache.set(url, data)
    try {
        sessionStorage.setItem(STORAGE_KEY_PREFIX + url, JSON.stringify(data))
    } catch (e) {
        console.warn('[LinkPreviewCard] Erro ao gravar cache no sessionStorage:', e)
    }
}

type QueueItem = { run: () => Promise<void>; signal: AbortSignal }
const requestQueue: QueueItem[] = []
let activeRequests = 0
const MAX_CONCURRENT = 2

const enqueue = (item: QueueItem) => {
    requestQueue.push(item)
    processQueue()
}

const processQueue = () => {
    while (activeRequests < MAX_CONCURRENT && requestQueue.length > 0) {
        const next = requestQueue.shift()!
        if (next.signal.aborted) continue
        activeRequests++
        next.run().finally(() => {
            activeRequests--
            processQueue()
        })
    }
}

const FETCH_TIMEOUT_MS = 5000

const safeDomain = (url: string): string => {
    try {
        return new URL(url).hostname
    } catch {
        return url
    }
}

const faviconUrl = (domain: string) => `https://www.google.com/s2/favicons?domain=${domain}&sz=64`

const LinkPreviewCardInner = ({ url }: Props) => {
    const cached = readCache(url)
    const [data, setData] = useState<LinkPreviewData | null>(cached)
    const [loading, setLoading] = useState(!cached)
    const [imgError, setImgError] = useState(false)
    const [faviconError, setFaviconError] = useState(false)

    const cardRef = useRef<HTMLDivElement | null>(null)
    const abortRef = useRef<AbortController | null>(null)
    const fetchedRef = useRef(!!cached)
    const fetchFnRef = useRef<() => Promise<void>>(async () => {})

    const theme = useTheme()
    const isDark = theme.palette.mode === 'dark'
    const domain = safeDomain(url)

    const fetchPreviewData = useCallback(async () => {
        const hit = readCache(url)
        if (hit) {
            setData(hit)
            setLoading(false)
            fetchedRef.current = true
            return
        }

        const controller = new AbortController()
        abortRef.current = controller
        const timeoutId = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS)

        try {
            const res = await fetch(`https://api.microlink.io?url=${encodeURIComponent(url)}`, {
                signal: controller.signal
            })

            if (!res.ok) {
                throw new Error(`HTTP ${res.status}`)
            }

            const json = await res.json()

            if (json.status !== 'success' || !json.data) {
                throw new Error('microlink: empty data')
            }

            const preview: LinkPreviewData = {
                url,
                title: json.data.title ?? url,
                description: json.data.description,
                image: json.data.image?.url,
                domain
            }

            writeCache(url, preview)
            setData(preview)
        } catch (e) {
            if ((e as Error).name === 'AbortError') return

            const fallback: LinkPreviewData = { url, title: url, domain }
            writeCache(url, fallback)
            setData(fallback)
        } finally {
            clearTimeout(timeoutId)
            setLoading(false)
            fetchedRef.current = true
        }
    }, [url, domain])

    fetchFnRef.current = fetchPreviewData

    useEffect(() => {
        if (fetchedRef.current) return

        const controller = new AbortController()
        abortRef.current = controller

        const el = cardRef.current
        if (!el) return

        const observer = new IntersectionObserver(
            ([entry]) => {
                if (!entry.isIntersecting) return
                observer.disconnect()
                enqueue({
                    run: () => fetchFnRef.current(),
                    signal: controller.signal
                })
            },
            { rootMargin: '200px' }
        )

        observer.observe(el)
        return () => {
            observer.disconnect()
            controller.abort()
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [url])

    useEffect(() => {
        return () => {
            abortRef.current?.abort()
        }
    }, [])

    const handleClick = useCallback(() => {
        window.open(url, '_blank', 'noopener,noreferrer')
    }, [url])

    const handleImgError = useCallback(() => {
        setImgError(true)
    }, [])

    const handleFaviconError = useCallback(() => {
        setFaviconError(true)
    }, [])

    const showImage = data?.image && !imgError

    const FallbackIcon = (
        <Box
            sx={{
                width: 80,
                height: 80,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                backgroundColor: isDark ? '#2c2c2c' : '#e0e0e0',
                flexShrink: 0,
                borderTopLeftRadius: 8,
                borderBottomLeftRadius: 8,
                fontSize: 28
            }}>
            🔗
        </Box>
    )

    const FaviconImage = (
        <Box
            component='img'
            src={faviconUrl(data?.domain ?? domain)}
            alt=''
            onError={handleFaviconError}
            sx={{
                width: 80,
                height: 80,
                objectFit: 'contain',
                p: 2,
                flexShrink: 0,
                backgroundColor: isDark ? '#2c2c2c' : '#e0e0e0',
                borderTopLeftRadius: 8,
                borderBottomLeftRadius: 8
            }}
        />
    )

    if (loading) {
        return (
            <Card
                ref={cardRef}
                onClick={handleClick}
                sx={{
                    display: 'flex',
                    mb: 2,
                    cursor: 'pointer',
                    borderRadius: 2,
                    backgroundColor: isDark ? '#1f1f1f' : '#f5f5f5',
                    transition: 'background-color 0.15s ease'
                }}>
                {faviconError ? FallbackIcon : FaviconImage}
                <CardContent sx={{ flex: 1 }}>
                    <Skeleton width='80%' />
                    <Skeleton width='60%' />
                    <Typography
                        variant='caption'
                        color='text.secondary'>
                        {domain}
                    </Typography>
                </CardContent>
            </Card>
        )
    }

    let previewMedia = FaviconImage

    if (showImage) {
        previewMedia = (
            <Box
                component='img'
                src={data.image}
                alt={data?.title ?? ''}
                loading='lazy'
                referrerPolicy='no-referrer'
                crossOrigin='anonymous'
                onError={handleImgError}
                sx={{
                    width: 80,
                    height: 80,
                    objectFit: 'cover',
                    borderTopLeftRadius: 8,
                    borderBottomLeftRadius: 8,
                    flexShrink: 0
                }}
            />
        )
    } else if (faviconError) {
        previewMedia = FallbackIcon
    }

    return (
        <Card
            ref={cardRef}
            onClick={handleClick}
            sx={{
                display: 'flex',
                mb: 2,
                cursor: 'pointer',
                borderRadius: 2,
                backgroundColor: isDark ? '#1f1f1f' : '#f5f5f5',
                '&:hover': { backgroundColor: isDark ? '#2a2a2a' : '#e8e8e8' },
                transition: 'background-color 0.15s ease'
            }}>
            {previewMedia}

            <CardContent sx={{ flex: 1, overflow: 'hidden' }}>
                <Typography
                    fontWeight='bold'
                    noWrap>
                    {data?.title}
                </Typography>

                {data?.description && (
                    <Typography
                        variant='body2'
                        color='text.secondary'
                        sx={{
                            display: '-webkit-box',
                            WebkitLineClamp: 2,
                            WebkitBoxOrient: 'vertical',
                            overflow: 'hidden'
                        }}>
                        {data.description}
                    </Typography>
                )}

                <Typography
                    variant='caption'
                    color='text.secondary'>
                    {data?.domain}
                </Typography>
            </CardContent>
        </Card>
    )
}

export const LinkPreviewCard = React.memo(LinkPreviewCardInner)
