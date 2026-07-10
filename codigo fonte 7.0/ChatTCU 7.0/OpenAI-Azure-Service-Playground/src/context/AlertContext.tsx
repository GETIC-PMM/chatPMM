import { createContext, useContext, ReactNode, useMemo, useState, useCallback } from 'react'
import { AlertColor } from '@mui/material'
import { IMessageToastProps } from '../components/message-toast/MessageToast'
import { v4 as uuidv4 } from 'uuid'

/*
===============================================================================================
 * HandleAlert possui 4 parametros: severity, message, duration, isLoading
 *  Nesse caso para ativar o loading, temos que passar o duration como 0 e isLoading como true.
===============================================================================================
 */

interface AlertContextProps {
    alerts: IMessageToastProps[]
    handleAlert: (severity: AlertColor | undefined, message: string, duration?: number, isLoading?: boolean) => void
    removeAlert: (id: string) => void
}

type AlertInternal = IMessageToastProps & { id: string }

const AlertContext = createContext<AlertContextProps | undefined>(undefined)

export const AlertProvider = ({ children }: { children: ReactNode }) => {
    const [alerts, setAlerts] = useState<AlertInternal[]>([])

    const removeAlert = useCallback((id: string) => {
        setAlerts(prev => prev.filter(alert => alert.id !== id))
    }, [])

    const removeLastAlert = useCallback(() => {
        setAlerts(prev => {
            const lastAlert = prev[prev.length - 1]
            if (lastAlert) {
                return prev.filter(alert => alert.id !== lastAlert.id)
            }
            return prev
        })
    }, [])

    const handleAlert = useCallback(
        (severity: AlertColor | undefined, msg: string, duration = 6000, isLoading = false) => {
            //  Antes de adicionar um novo toast, remova o anterior se ele for um loading.
            if (!isLoading) {
                // Remove o último alerta, que presumimos ser o de loading
                removeLastAlert()
            }

            const id = uuidv4()
            const newAlert: AlertInternal = {
                id,
                show: true,
                severity,
                msg,
                duration,
                isLoading,
                onClose: () => removeAlert(id)
            }

            setAlerts(prev => [...prev, newAlert])

            if (!isLoading) {
                setTimeout(() => {
                    removeAlert(id)
                }, duration)
            }
        },
        [removeAlert, removeLastAlert]
    )

    const contextValue = useMemo(
        () => ({
            alerts,
            handleAlert,
            removeAlert
        }),
        [alerts, handleAlert, removeAlert]
    )

    return <AlertContext.Provider value={contextValue}>{children}</AlertContext.Provider>
}

export const useAlert = (): AlertContextProps => {
    const context = useContext(AlertContext)
    if (!context) {
        throw new Error('useAlert must be used within an AlertProvider')
    }
    return context
}
