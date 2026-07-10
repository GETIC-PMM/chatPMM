import ptBRMessages from './pt-BR/messages'
import ptBRLabels from './pt-BR/labels'

export const LOCALES = {
    PORTUGUESE: 'pt-BR'
}

export const messages = {
    [LOCALES.PORTUGUESE]: {
        ...ptBRMessages,
        ...ptBRLabels
    }
}

export const DEFAULT_LOCALE = LOCALES.PORTUGUESE

export const getBrowserLocale = () => {
    if (typeof navigator === 'undefined') {
        return DEFAULT_LOCALE
    }

    const browserLocale = navigator.language

    if (Object.values(LOCALES).includes(browserLocale)) {
        return browserLocale
    }

    return DEFAULT_LOCALE
}

export const getMessages = (locale: string) => {
    return messages[locale] || messages[DEFAULT_LOCALE]
}

export default {
    LOCALES,
    messages,
    DEFAULT_LOCALE,
    getBrowserLocale,
    getMessages
}
