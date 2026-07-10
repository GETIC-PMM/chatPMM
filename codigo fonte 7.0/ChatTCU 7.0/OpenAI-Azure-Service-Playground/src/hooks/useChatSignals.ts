import { useEffect, useState } from 'react'

export function useChatSignals() {
    const [toClearImages, setToClearImages] = useState(false)
    const [toClearLLMSettings, setToClearLLMSettings] = useState(false)

    useEffect(() => {
        if (toClearImages) setToClearImages(false)
    }, [toClearImages])

    useEffect(() => {
        if (toClearLLMSettings) setToClearLLMSettings(false)
    }, [toClearLLMSettings])

    return {
        toClearImages,
        setToClearImages,
        toClearLLMSettings,
        setToClearLLMSettings
    }
}
