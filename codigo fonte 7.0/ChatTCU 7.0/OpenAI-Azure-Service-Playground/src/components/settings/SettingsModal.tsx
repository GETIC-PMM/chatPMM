import {
    Dialog,
    DialogContent,
    Box,
    Typography,
    IconButton,
    List,
    ListItemButton,
    ListItemIcon,
    ListItemText,
    Alert,
    Divider
} from '@mui/material'
import React, { useState, useEffect } from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'

// import { Help as HelpIcon } from '@mui/icons-material'

import { usePreferences } from '../../hooks/usePreferences'
import PersonalizeChatSection from './personalize-chats/PersonalizeChatSection'
import ThemeSection from './personalize-theme/ThemeSection'

import './SettingsModal.scss'

interface SettingsModalProps {
    open: boolean
    onClose: () => void
    profile?: { perfilDev?: boolean }
    onConfirm?: () => void
    onReset?: () => void
    onCancel?: () => void
    systemPrompt?: string
    setSystemPrompt?: React.Dispatch<React.SetStateAction<string>>
    temperatureChat?: number
    setTemperatureChat?: (value: number) => void
    contextualizationChat?: number
    setContextualizationChat?: (value: number) => void
}

type SettingsSection = 'theme' | 'personalize-chat' | 'help'

interface SectionConfig {
    id: SettingsSection
    label: string
    icon: React.ReactNode
    component: React.ReactNode
}

const SettingsModal: React.FC<SettingsModalProps> = ({
    open,
    onClose,
    profile,
    onConfirm = () => {},
    onReset = () => {},
    onCancel = () => {},
    systemPrompt = '',
    setSystemPrompt = () => {},
    temperatureChat = 0,
    setTemperatureChat = () => {},
    contextualizationChat = 15,
    setContextualizationChat = () => {}
}) => {
    const { preferences, isLoading: prefsLoading, isUpdating, error } = usePreferences()

    const [activeSection, setActiveSection] = useState<SettingsSection>('theme')

    useEffect(() => {
        if (open) {
            setActiveSection('theme')
        }
    }, [open])

    const sections: SectionConfig[] = [
        {
            id: 'theme',
            label: 'Aparência',
            icon: <span className='icon-theme-config' />,
            component: (
                <ThemeSection
                    preferences={preferences}
                    isLoading={prefsLoading}
                    onClose={onClose}
                />
            )
        },
        {
            id: 'personalize-chat',
            label: 'Configurações',
            icon: <span className='icon-settings' />,
            component: (
                <PersonalizeChatSection
                    profile={profile}
                    onConfirm={onConfirm}
                    onReset={onReset}
                    onCancel={onCancel}
                    systemPrompt={systemPrompt}
                    setSystemPrompt={setSystemPrompt}
                    temperatureChat={temperatureChat}
                    setTemperatureChat={setTemperatureChat}
                    contextualizationChat={contextualizationChat}
                    setContextualizationChat={setContextualizationChat}
                />
            )
        }
    ]

    const currentSection = sections.find(s => s.id === activeSection)

    if (prefsLoading) {
        return (
            <Dialog
                open={open}
                onClose={onClose}
                maxWidth='md'
                fullWidth
                className='settings-modal'>
                <DialogContent>
                    <Box className='settings-modal__loading'>
                        <SimpleLoading />
                        <Typography>Carregando configurações...</Typography>
                    </Box>
                </DialogContent>
            </Dialog>
        )
    }

    return (
        <Dialog
            open={open}
            onClose={onClose}
            maxWidth='md'
            fullWidth
            className='settings-modal'
            PaperProps={{
                className: 'settings-modal__paper'
            }}>
            <DialogContent className='settings-modal__content'>
                {error && (
                    <Alert
                        severity='error'
                        sx={{ m: 2, mb: 0 }}>
                        {error}
                    </Alert>
                )}

                <Box className='settings-modal__body'>
                    <Box className='settings-modal__sidebar'>
                        <Typography
                            variant='h6'
                            className='settings-modal__sidebar-title'>
                            Configurações
                            <IconButton
                                onClick={onClose}
                                disabled={isUpdating}>
                                <span className='icon-x' />
                            </IconButton>
                        </Typography>

                        <List className='settings-modal__nav'>
                            {sections.map(section => (
                                <ListItemButton
                                    key={section.id}
                                    selected={activeSection === section.id}
                                    onClick={() => setActiveSection(section.id)}
                                    disabled={isUpdating}
                                    className={`settings-modal__nav-item ${
                                        activeSection === section.id ? 'settings-modal__nav-item--active' : ''
                                    }`}>
                                    <ListItemIcon className='settings-modal__nav-icon'>{section.icon}</ListItemIcon>
                                    <ListItemText
                                        primary={section.label}
                                        className='settings-modal__nav-text'
                                    />
                                </ListItemButton>
                            ))}
                        </List>
                    </Box>

                    <Box className='settings-modal__main'>
                        <Box className='settings-modal__header'>
                            <Typography
                                variant='h4'
                                className='settings-modal__section-title'>
                                {currentSection?.label}
                            </Typography>
                            <IconButton
                                onClick={onClose}
                                disabled={isUpdating}>
                                <span className='icon-x' />
                            </IconButton>
                        </Box>
                        <Divider />
                        <Box>{currentSection?.component}</Box>
                    </Box>
                </Box>
            </DialogContent>
        </Dialog>
    )
}

export default SettingsModal
