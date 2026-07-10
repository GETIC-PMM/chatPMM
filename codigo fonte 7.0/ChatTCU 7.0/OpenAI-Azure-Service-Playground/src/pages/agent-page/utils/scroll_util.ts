import { useCallback, useEffect, useRef } from 'react'
import clsx from 'clsx'

export const useScrollUtil = (scrollArea: any, hasScrolledUpOnce: any, setButtonNone?: any) => {
    const botaoSetaRef = useRef<HTMLButtonElement | null>(null)
    const dividerRef = useRef<HTMLButtonElement>(null)
    const resizeObserverRef = useRef<ResizeObserver | null>(null)

    const isAtBottom = (el: HTMLElement, thresholdPx = 4) => {
        return Math.abs(el.scrollHeight - el.scrollTop - el.clientHeight) <= thresholdPx
    }

    const shouldScrollToBottom = (forceScroll = false) => {
        if (scrollArea.current) {
            const scrollElement = scrollArea.current
            const nearBottom = scrollElement.scrollHeight - scrollElement.scrollTop <= scrollElement.clientHeight + 100

            if (forceScroll || (nearBottom && !hasScrolledUpOnce.current)) {
                if (typeof scrollElement.scrollTo === 'function') {
                    scrollElement.scrollTo({
                        top: scrollElement.scrollHeight,
                        behavior: 'auto'
                    })
                }
            }
        }
    }

    const handleScroll = useCallback(() => {
        const scrollableElement = scrollArea.current
        if (!scrollableElement) return
        const atBottom = isAtBottom(scrollableElement)
        if (hasScrolledUpOnce) {
            hasScrolledUpOnce.current = !atBottom
        }
        if (botaoSetaRef.current && dividerRef.current) {
            const displayStyle = atBottom ? 'none' : 'flex'
            const classList = botaoSetaRef.current.className.split(' ')
            if (!classList.includes('chat-box__botao-rolagem')) {
                botaoSetaRef.current.className = clsx(botaoSetaRef.current.className, 'chat-box__botao-rolagem')
            }
            botaoSetaRef.current.className = clsx(botaoSetaRef.current.className.replace(/\boculto\b/g, '').trim(), {
                oculto: atBottom
            })

            dividerRef.current.className = clsx('chat-box__divisor', {
                oculto: atBottom
            })

            botaoSetaRef.current.style.display = displayStyle
        }
        if (setButtonNone) {
            setButtonNone(atBottom)
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [])

    const handleArrow = useCallback(() => {
        if (!scrollArea.current) return
        scrollArea.current.scrollTo({
            top: scrollArea.current.scrollHeight,
            behavior: 'smooth'
        })
        // Ao clicar na seta, voltamos a acompanhar o final
        if (hasScrolledUpOnce) {
            hasScrolledUpOnce.current = false
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [handleScroll])

    useEffect(() => {
        const el: HTMLElement | null = scrollArea?.current ?? null
        if (!el) return

        const onResize = () => {
            if (!hasScrolledUpOnce?.current) {
                shouldScrollToBottom(false)
            }
        }

        const target = (el.firstElementChild as HTMLElement) || el

        if ('ResizeObserver' in window) {
            const ro = new ResizeObserver(() => onResize())
            ro.observe(target)
            resizeObserverRef.current = ro
        } else if ('MutationObserver' in window) {
            const mo = new MutationObserver(() => onResize())
            mo.observe(target, { childList: true, subtree: true, characterData: true })
            // eslint-disable-next-line @typescript-eslint/ban-ts-comment
            // @ts-ignore
            resizeObserverRef.current = mo
        }

        return () => {
            const ro = resizeObserverRef.current as any
            try {
                if (ro?.disconnect) {
                    ro.disconnect()
                }
            } catch (_) {
                console.error('ResizeObserver disconnect error')
            }
            resizeObserverRef.current = null
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [scrollArea?.current])

    return {
        shouldScrollToBottom,
        handleScroll,
        handleArrow,
        botaoSetaRef,
        dividerRef
    }
}
