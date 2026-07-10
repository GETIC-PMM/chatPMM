import { IntlShape } from 'react-intl'

let intl: IntlShape | null = null

export const setIntl = (intlInstance: IntlShape) => {
    intl = intlInstance
}

export const formatMessage = (id: string, values?: Record<string, any>) => {
    if (!intl) {
        throw new Error('Intl não inicializado')
    }
    return intl.formatMessage({ id }, values)
}
