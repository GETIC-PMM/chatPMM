import React, { useEffect, useRef, useState } from 'react'
import { IUserInfo } from 'src/hooks/useUserInfo'

import { Box, IconButton, TextField, Tooltip } from '@mui/material'

import SelectModelChat from '../../../components/select_model_chat/SelectModelChat'

import './InputAgent.scss'

interface InputAgentProps {
    profile: IUserInfo
    acaoAoEnviarMensagem: (inputRef: React.RefObject<any>) => void
    disabled: boolean | false
    disableSelectModel: boolean | false
    hasThreadId?: boolean
    streamRunning: boolean
    handleStopChatProcess: () => Promise<void>
}

const InputAgent: React.FC<InputAgentProps> = ({
    profile,
    acaoAoEnviarMensagem,
    disabled,
    disableSelectModel,
    hasThreadId,
    streamRunning,
    handleStopChatProcess
}) => {
    const inputRef = useRef<any>(null)
    const [inputValue, setInputValue] = useState('')
    const [inputPlaceholder, setInputPlaceholder] = useState('')
    const [isExpanded, setIsExpanded] = useState(false)
    const [hasTextContent, setHasTextContent] = useState(false)

    useEffect(() => {
        if (hasThreadId) {
            setInputPlaceholder('Pergunte algo ou faça uma requisição')
        } else {
            setInputPlaceholder('Informe o número do processo do e-TCU')
        }
    }, [hasThreadId])

    const sendMessage = () => {
        acaoAoEnviarMensagem(inputRef)
        setInputValue('')
    }
    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        setInputValue(e.target.value)
        setHasTextContent(e.target.value.trim().length > 0)

        // Se apagou todo o texto e está expandido, volta ao estado normal
        if (e.target.value.trim().length === 0 && isExpanded) {
            setIsExpanded(false)
        }
    }
    const handleSendMessage = event => {
        if (event.key !== 'Enter' || event.shiftKey) {
            return
        }
        event.preventDefault()
        sendMessage()
    }

    const canSendMessage = () => {
        return inputValue.trim() !== ''
    }

    const handleToggleExpand = () => {
        setIsExpanded(prev => !prev)
    }

    // Determina se deve mostrar o ícone de expandir
    const shouldShowExpandIcon = () => {
        return hasTextContent
    }

    return (
        <Box className='input-agent__bloco-input'>
            <Box className='input-agent__message'>
                <TextField
                    inputRef={inputRef}
                    value={inputValue}
                    onChange={handleChange}
                    fullWidth
                    id='fullWidth'
                    className={`input-agent__custom-textfield ${
                        isExpanded ? 'input-agent__custom-textfield--expanded' : ''
                    }`}
                    placeholder={inputPlaceholder}
                    multiline
                    minRows={isExpanded && hasTextContent ? 8 : 1}
                    maxRows={isExpanded && hasTextContent ? 20 : 3}
                    disabled={disabled}
                    onKeyDown={event => handleSendMessage(event)}
                    inputProps={{
                        'data-testid': 'chat-input'
                    }}
                    InputProps={{
                        endAdornment: shouldShowExpandIcon() ? (
                            <Box className='input-agent__expand-icon-container'>
                                <Tooltip
                                    placement='top'
                                    title={isExpanded ? 'Minimizar' : 'Expandir'}
                                    arrow>
                                    <IconButton
                                        className='input-agent__expand-icon-button'
                                        size='small'
                                        onClick={handleToggleExpand}
                                        data-testid='expand-button'>
                                        <span className={isExpanded ? 'icon-minimize' : 'icon-maximize'} />
                                    </IconButton>
                                </Tooltip>
                            </Box>
                        ) : null,
                        startAdornment: (
                            <>
                                <span aria-label='empty' />

                                <Box className='input-agent__modelos-bases'>
                                    <span aria-label='empty' />

                                    <Box>
                                        <SelectModelChat
                                            profile={profile}
                                            imageOnInput={false}
                                            imageOnHistory={false}
                                            isArchive={disableSelectModel}
                                            selectedModel={''}
                                            setSelectedAgent={() => {}}
                                            setIsModelLocked={() => {}}
                                            setIsImageButtonDisabled={() => {}}
                                        />
                                    </Box>
                                </Box>
                                <Box className='input-box__icones'>
                                    <IconButton
                                        disabled={disabled}
                                        className='input-agent__botao-enviar'
                                        data-testid='botao-enviar'
                                        aria-label='send'
                                        onClick={sendMessage}>
                                        <span
                                            className={`SendMessenger ${
                                                canSendMessage() ? 'active-icon' : ''
                                            } icon-send`}
                                        />
                                    </IconButton>
                                    {streamRunning && (
                                        <IconButton
                                            className='input-box__message__botao-stop'
                                            data-testid='botao-stop'
                                            aria-label='stop'
                                            onClick={handleStopChatProcess}>
                                            <span className='icon-square-filled' />
                                        </IconButton>
                                    )}
                                </Box>
                                <Box className='input-box__contador'>
                                    {/* Espaço vazio para aplicar padding do CSS */}
                                </Box>
                            </>
                        )
                    }}
                />
            </Box>
            <div className='input-agent__mensagem-atencao'>
                <b>Atenção:</b> O ChatTCU pode não ser preciso em todas as respostas. Verifique as informações.
            </div>
        </Box>
    )
}

export default InputAgent
