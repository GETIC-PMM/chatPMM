/* @refresh reset */
import React, { createContext, ReactNode, useContext, useMemo, useState } from 'react'
import { IntlProvider, useIntl } from 'react-intl'
import { DEFAULT_LOCALE, getBrowserLocale, getMessages } from '../locales'
import { setIntl } from 'src/locales/intlHelper'

interface LocaleContextType {
    locale: string
    setLocale: (locale: string) => void
}

export const LocaleContext = createContext<LocaleContextType>({
    locale: DEFAULT_LOCALE,
    setLocale: () => {}
})

export const useLocale = () => useContext(LocaleContext)

interface LocaleProviderProps {
    children: ReactNode
}

export const LocaleProvider: React.FC<LocaleProviderProps> = ({ children }) => {
    const [locale, setLocale] = useState<string>(getBrowserLocale())

    const messages = getMessages(locale)

    const contextValue = useMemo(() => ({ locale, setLocale }), [locale])

    return (
        <LocaleContext.Provider value={contextValue}>
            <IntlProvider
                locale={locale}
                defaultLocale={DEFAULT_LOCALE}
                messages={messages}>
                <IntlInitializer />
                {children}
            </IntlProvider>
        </LocaleContext.Provider>
    )
}

const IntlInitializer = () => {
    const intl = useIntl()
    setIntl(intl) // Aqui inicializamos o Intl global
    return null
}
