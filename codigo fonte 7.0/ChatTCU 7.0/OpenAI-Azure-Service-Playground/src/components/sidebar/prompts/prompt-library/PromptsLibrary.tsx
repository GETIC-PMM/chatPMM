import { Box } from '@mui/material'
import { IPrompt } from '../../../../infrastructure/utils/types'
import { getSidebarTabClassName } from '../../../../infrastructure/utils/util'
import { useAlert } from '../../../../context/AlertContext'
import { IUserInfo } from '../../../../hooks/useUserInfo'
import MessageToast from '../../../message-toast/MessageToast'

import './PromptsLibrary.scss'
import PromptsContent from '../prompt-content/PromptContent'
import { Environment, EnvironmentContext } from 'src/context/AppContext'
import { useContext } from 'react'

interface IPromptsLibrary {
    profile: IUserInfo
    isShow: boolean
    isMobile: boolean
    onPromptSelect?: (prompt: IPrompt) => void
    hideSidebar: () => void
    onNewConversationWithPrompt?: (promptContent: string) => void
}

const PromptsLibrary: React.FC<IPromptsLibrary> = ({
    profile,
    isMobile,
    isShow,
    onPromptSelect,
    hideSidebar,
    onNewConversationWithPrompt
}) => {
    const { alerts } = useAlert()
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams

    const handlePromptSelect = (prompt: IPrompt) => {
        onPromptSelect?.(prompt)
        hideSidebar()
    }

    return (
        <Box className='prompts-library'>
            <Box className={getSidebarTabClassName(isMobile, isShow)}>
                <Box className={`prompts-library__container ${inTeams ? 'prompts-library__container__teams' : ''}`}>
                    <PromptsContent
                        profile={profile}
                        onPromptSelect={handlePromptSelect}
                        onNewConversationWithPrompt={onNewConversationWithPrompt}
                    />
                </Box>
            </Box>

            <Box
                className='prompts-library__alert'
                data-testid='message-toast'>
                {(alerts ?? []).map(toast => {
                    const key = JSON.stringify(toast)
                    return (
                        <MessageToast
                            key={key}
                            {...toast}
                        />
                    )
                })}
            </Box>
        </Box>
    )
}

export default PromptsLibrary
