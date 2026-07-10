import React from 'react'
import { ButtonUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, Fab } from '@mui/material'

import InputBox from '../../../../components/chat-box/InputBox'
import If from '../../../../components/operator/if'
import { IInputAgentGabiProps } from '../types/GabiTypes'

const InputAgentGabi: React.FC<IInputAgentGabiProps> = ({
    state,
    actions,
    serviceFunctions,
    profile,
    activeChat,
    textareaRef,
    foldersRef,
    chatHandler,
    onUnArchiveChat,
    botaoSetaRef,
    dividerRef,
    handleArrow,
    getSelectedModelFromActiveChat
}) => {
    const { inputBoxOn, filesSelected, chat, selectedAgent, isModelLocked } = state

    const {
        setFilesSelected,
        setChat,
        setPromptSistema,
        setTemperatureChat,
        setContextualizationChat,
        setIsModelLocked
    } = actions

    const { submitChatMessage, handleStopChat } = serviceFunctions

    const abortStream = () => {
        handleStopChat()
    }

    const setUpdatedFoldersFromChipsActions = (folders: any[]) => {
        foldersRef.current = folders
    }

    const handleSetSelectedAgent = (agent: any) => {
        if (agent) {
            actions.setSelectedAgent(agent)
        }
    }

    return (
        <Box
            className='agente-gabi__main__input-pack'
            style={{
                opacity: 1,
                pointerEvents: 'auto'
            }}>
            <Fab
                ref={botaoSetaRef}
                onClick={handleArrow}
                style={{ display: 'none' }}
                className='agente-gabi__fab-centered'
                size='small'
                aria-label='scroll down'>
                <span className='icon-arrow-down' />
            </Fab>
            <Box ref={dividerRef} />
            <Box className='chat-box__space-scroll' />

            <If test={!activeChat?.arquivado}>
                <InputBox
                    filesSelected={filesSelected}
                    setFilesSelected={setFilesSelected}
                    chat={chat}
                    setChat={setChat}
                    activeChat={chat}
                    chatHandler={chatHandler}
                    textareaRef={textareaRef}
                    foldersRef={foldersRef}
                    submitChatMessage={submitChatMessage}
                    setUpdatedFoldersFromChipsActions={setUpdatedFoldersFromChipsActions}
                    profile={profile}
                    abortStream={abortStream}
                    selectedAgent={selectedAgent}
                    setSelectedAgent={handleSetSelectedAgent}
                    setPromptSistema={setPromptSistema}
                    setTemperature={setTemperatureChat}
                    setContextualization={setContextualizationChat}
                    isModelLocked={isModelLocked}
                    setIsModelLocked={setIsModelLocked}
                    getSelectedModelFromActiveChat={getSelectedModelFromActiveChat}
                    inputBoxOn={inputBoxOn}
                    streamRunningGabiLegacy={state.streamRunning ?? false}
                />
            </If>

            <If test={activeChat?.arquivado}>
                <Box
                    key={`button_${activeChat?.id}`}
                    className={'chat-box__botao-desarquivar'}>
                    <Box className='chat-box__mensagem-atencao'>
                        Esta conversa foi arquivada. Para continuar, desarquive-a primeiro.
                    </Box>
                    <ButtonUnio
                        disableElevation
                        // className='chat-box__botao-desarquivar-button'
                        variant='contained'
                        onClick={() => {
                            onUnArchiveChat(activeChat)
                        }}
                        color='primary'>
                        {formatMessage('label.desarquivar')}
                    </ButtonUnio>
                </Box>
            </If>
        </Box>
    )
}

export default InputAgentGabi
