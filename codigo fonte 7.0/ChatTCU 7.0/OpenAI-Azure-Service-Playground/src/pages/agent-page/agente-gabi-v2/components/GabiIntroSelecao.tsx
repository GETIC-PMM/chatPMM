import React from 'react'
import MessageHeader from 'src/components/chat-box/message/MessageHeader'
import If from 'src/components/operator/if'
import { FormControlUnio } from 'src/design-system'

import { Box, Typography, Select, MenuItem, ListSubheader, Chip, IconButton } from '@mui/material'

import { GabiIntroSelecaoProps, IAudioVideoFile } from '../types/GabiTypes'

const StyledListSubheader: React.FC<React.PropsWithChildren<{}>> = props => {
    return (
        <ListSubheader
            className='agente-gabi__folder-header'
            {...props}
            style={{
                backgroundColor: '#f0f7ff',
                fontWeight: 700,
                fontSize: '14px',
                fontFamily: 'Roboto, sans-serif',
                color: '#2563eb',
                padding: '8px 16px',
                letterSpacing: '0.5px',
                borderBottom: '1px solid rgba(37, 99, 235, 0.1)',
                position: 'static',
                pointerEvents: 'none'
            }}>
            {props.children}
        </ListSubheader>
    )
}

const GabiSelectIcon: React.FC = () => (
    <Box
        component='span'
        className='agente-gabi__select-icon'>
        <IconButton size='small'>
            <span className='icon-chevron-down' />
        </IconButton>
    </Box>
)

const StyledMenuItem: React.FC<React.ComponentProps<typeof MenuItem>> = props => {
    return (
        <MenuItem
            className='agente-gabi__file-item'
            {...props}
            style={{
                paddingLeft: '24px',
                fontSize: '12px',
                fontFamily: 'Roboto, sans-serif',
                fontWeight: 400,
                color: '#333'
            }}>
            {props.children}
        </MenuItem>
    )
}

export const GabiIntroSelecao: React.FC<GabiIntroSelecaoProps> = ({
    selectedAgentLabel,
    selectedModelName,
    availableFiles,
    groupedFiles,
    selectedFile,
    isSelectedFileDisabled,
    handleOpenUpload,
    handleFileSelect,
    handleFileTypeSelect,
    completeIntro = true
}) => {
    const renderMenuItems = () => {
        if (Object.keys(groupedFiles).length === 0) {
            return (
                <MenuItem
                    value=''
                    disabled
                    style={{
                        opacity: 0.7,
                        color: '#757575',
                        fontSize: '12px'
                    }}>
                    <em>Nenhum arquivo com transcrição disponível</em>
                </MenuItem>
            )
        }

        return Object.entries(groupedFiles)
            .map(([folderName, files]) => [
                <StyledListSubheader key={`header-${folderName}`}>{folderName}</StyledListSubheader>,
                ...(files as IAudioVideoFile[]).map(file => (
                    <StyledMenuItem
                        key={file.id}
                        value={file.id}>
                        {file.name}
                    </StyledMenuItem>
                ))
            ])
            .flat()
    }

    return (
        <Box>
            <MessageHeader
                codigo='gabi-header'
                nome_personalizado={selectedAgentLabel}
                modelo_utilizado={selectedModelName}
            />
            <Box className='agente-gabi__intro'>
                <If test={completeIntro}>
                    <Typography className='agente-gabi__greeting'>
                        Olá! <strong>Eu sou o agente Gabi</strong>, seu assistente virtual especializado em transformar
                        suas reuniões em atas completas e organizadas. Basta me enviar um vídeo ou áudio, e eu cuidarei
                        de tudo!
                    </Typography>
                </If>
                <Box className='agente-gabi__greeting'>
                    <strong>Selecione o arquivo </strong> para iniciarmos nossa interação ou{' '}
                    <Box
                        component='span'
                        className='agente-gabi__upload-link'
                        onClick={handleOpenUpload}>
                        faça carregamento de um novo.
                    </Box>
                    <Box sx={{ mt: 1 }}>Formatos aceitos: mp3, mp4 e links do youtube.</Box>
                </Box>
            </Box>

            <Box className='agente-gabi__file-selection'>
                <FormControlUnio>
                    <Select
                        value={selectedFile ? (selectedFile.id as unknown as string) : ''}
                        onChange={handleFileSelect}
                        displayEmpty
                        disabled={isSelectedFileDisabled}
                        className='agente-gabi__file-select'
                        MenuProps={{
                            PaperProps: {
                                className: 'agente-gabi__select-paper',
                                style: { maxHeight: 300 }
                            }
                        }}
                        renderValue={selected => {
                            if (availableFiles.length === 0) {
                                return <span>Nenhum arquivo disponível</span>
                            } else if (selected) {
                                const file = availableFiles.find(f => f.id === selected)
                                return file ? file.name : ''
                            }
                            return <span>Escolha o arquivo</span>
                        }}
                        IconComponent={GabiSelectIcon}>
                        {renderMenuItems()}
                    </Select>
                </FormControlUnio>
            </Box>

            {selectedFile && (
                <Box className='agente-gabi__media-type'>
                    <Box
                        sx={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center'
                        }}>
                        <Typography
                            className={`agente-gabi__label ${
                                isSelectedFileDisabled ? 'agente-gabi__label--disabled' : ''
                            }`}>
                            Do que se trata essa mídia ?
                        </Typography>
                    </Box>
                    <Box className='agente-gabi__media-options'>
                        {['Reunião', 'Conteúdo diverso'].map(type => (
                            <Chip
                                key={type}
                                label={type}
                                onClick={selectedFile ? () => handleFileTypeSelect(type) : undefined}
                                disabled={isSelectedFileDisabled}
                                className='agente-gabi__chip-itens'
                            />
                        ))}
                    </Box>
                </Box>
            )}
        </Box>
    )
}
