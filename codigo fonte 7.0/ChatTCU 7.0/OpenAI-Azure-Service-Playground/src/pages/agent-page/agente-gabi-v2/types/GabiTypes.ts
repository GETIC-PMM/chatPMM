import { IChat, IMessageHistory } from '../../../../infrastructure/utils/types'
import { AgentModel } from '../../../../shared/interfaces/AgentModel'
import { ISelectedFiles } from '../../../../shared/interfaces/SelectedFiles'
import { IUserInfo } from '../../../../hooks/useUserInfo'
import { SelectChangeEvent } from '@mui/material'

export interface IFile {
    id?: string
    nome?: string
    tipo_midia?: string
    [key: string]: any
}

export interface IMessage extends IMessageHistory {
    node_name?: string
}

export interface IAudioVideoFile {
    id: string
    name: string
    folder: string
    folderId: string
    file: IFile
}

export interface IErrorMessage {
    id?: string
    erro: string
    timestamp: number
}

export interface IAgenteGabiProps {
    profile: IUserInfo
    isShow: boolean
    isMobile: boolean
    handleStartShareChat?: (data: any) => void
    onReset?: () => void
    activeChat: IChat | null
    onInitNewChat: (newChat: IChat) => void
    updateChatStream?: (updatedChat: IChat) => void
    onStreamEnd?: (chat: IChat) => void
    onUnArchiveChat: (chat: IChat | null) => void
    isSharedChat: boolean
    shareId: string | null | undefined
    onGoToOriginalChat: (chat: IChat | null) => void
    onContinueConversation: (shareId: string | null | undefined) => void
    onRequestOpenUpload?: () => void
}

export interface IGabiState {
    messages: IMessage[]
    fileType: string
    selectedFile: IAudioVideoFile | null
    inputBoxOn: boolean
    selectedAgent: AgentModel
    availableFiles: IAudioVideoFile[]
    groupedFiles: { [key: string]: IAudioVideoFile[] }
    filesSelected: ISelectedFiles[]
    chatId: string | undefined
    chat: IChat | null
    isModelLocked: boolean
    titleAlertModal: string
    messageAlertModal: string
    openAlertModal: boolean
    controller: AbortController | null
    responseMap: { [key: string]: any[] }
    streamRunning: boolean | null
    isDownloading: boolean
    isSelectedFileDisabled: boolean
    promptSistema: string | undefined
    temperatureChat: number
    contextualizationChat: number
}

export interface IGabiActions {
    setMessages: React.Dispatch<React.SetStateAction<IMessage[]>>
    setFileType: React.Dispatch<React.SetStateAction<string>>
    setSelectedFile: React.Dispatch<React.SetStateAction<IAudioVideoFile | null>>
    setInputBoxOn: React.Dispatch<React.SetStateAction<boolean>>
    setSelectedAgent: React.Dispatch<React.SetStateAction<AgentModel>>
    setAvailableFiles: React.Dispatch<React.SetStateAction<IAudioVideoFile[]>>
    setGroupedFiles: React.Dispatch<React.SetStateAction<{ [key: string]: IAudioVideoFile[] }>>
    setFilesSelected: React.Dispatch<React.SetStateAction<ISelectedFiles[]>>
    setChatId: React.Dispatch<React.SetStateAction<string | undefined>>
    setChat: React.Dispatch<React.SetStateAction<IChat | null>>
    setIsModelLocked: React.Dispatch<React.SetStateAction<boolean>>
    setTitleAlertModal: React.Dispatch<React.SetStateAction<string>>
    setMessageAlertModal: React.Dispatch<React.SetStateAction<string>>
    setOpenAlertModal: React.Dispatch<React.SetStateAction<boolean>>
    setController: React.Dispatch<React.SetStateAction<AbortController | null>>
    setResponseMap: React.Dispatch<React.SetStateAction<{ [key: string]: any[] }>>
    setStreamRunning: React.Dispatch<React.SetStateAction<boolean | null>>
    setIsDownloading: React.Dispatch<React.SetStateAction<boolean>>
    setIsSelectedFileDisabled: React.Dispatch<React.SetStateAction<boolean>>
    setPromptSistema: React.Dispatch<React.SetStateAction<string | undefined>>
    setTemperatureChat: React.Dispatch<React.SetStateAction<number>>
    setContextualizationChat: React.Dispatch<React.SetStateAction<number>>
}

export interface IGabiServiceFunctions {
    handleFileSelect: (event: any) => void
    handleFileTypeSelect: (type: string) => Promise<void>
    handleStopChat: () => void
    addMessage: (message: IMessage) => void
    submitChatMessage: (manualPrompt?: string, images?: string[]) => Promise<void>
    handleDownloadFile: (file: any, transcricao?: boolean, ata?: boolean) => Promise<void>
}

export interface IInputAgentGabiProps {
    state: IGabiState
    actions: IGabiActions
    serviceFunctions: IGabiServiceFunctions
    profile: IUserInfo
    activeChat: IChat | null
    textareaRef: React.RefObject<HTMLTextAreaElement>
    foldersRef: React.MutableRefObject<any[]>
    chatHandler: any
    onUnArchiveChat: (chat: IChat | null) => void
    botaoSetaRef: React.RefObject<any>
    dividerRef: React.RefObject<any>
    handleArrow: () => void
    getSelectedModelFromActiveChat: () => string | undefined
}

export interface GabiIntroSelecaoProps {
    selectedAgentLabel?: string
    selectedModelName?: string
    availableFiles: IAudioVideoFile[]
    groupedFiles: Record<string, IAudioVideoFile[]>
    selectedFile: IAudioVideoFile | null
    isSelectedFileDisabled: boolean
    handleOpenUpload: () => void
    handleFileSelect: (event: SelectChangeEvent<string>) => void
    handleFileTypeSelect: (type: string) => void
    completeIntro?: boolean
}
