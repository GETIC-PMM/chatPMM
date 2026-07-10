import { useEffect, useState } from 'react'
import { ButtonUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'

import { Box, Divider, IconButton, Tooltip } from '@mui/material'

import { ContentType } from '../../../shared/types/content-type'
import { IUserInfo } from '../../../hooks/useUserInfo'
import If from '../../operator/if'
import SidebarSwitcherItem from './SidebarSwitcherItem'

import '../../../assets/icons/style.css'
import './SidebarSwitcher.scss'

interface ISidebarSwitcher {
    profile: IUserInfo
    selected: ContentType
    onClickNewChat: (newChat?: boolean) => void
    onContentTypeChange: (contentType: ContentType) => void
    handleTabAgent: (contentType: ContentType) => void
    hideSidebar: () => void
    isMenuClose: boolean | undefined
}

const SidebarSwitcher: React.FC<ISidebarSwitcher> = ({
    selected,
    onClickNewChat,
    onContentTypeChange,
    handleTabAgent,
    hideSidebar,
    isMenuClose,
    profile
}) => {
    const [isLargeScreen, setIsLargeScreen] = useState(window.innerWidth > 1366)
    const [navDestination, setNavDestination] = useState<ContentType | null>(null)

    useEffect(() => {
        const handleResize = () => {
            setIsLargeScreen(window.innerWidth > 1366)
        }

        window.addEventListener('resize', handleResize)
        return () => window.removeEventListener('resize', handleResize)
    }, [])

    useEffect(() => {
        if (navDestination && selected === 'history' && navDestination !== 'history') {
            const destination = navDestination
            setNavDestination(null)

            setTimeout(() => {
                onContentTypeChange(destination)
            }, 50)
        }
    }, [selected, navDestination, onContentTypeChange])

    const navigateFromAgent = (targetContentType: ContentType) => {
        if (selected === targetContentType) return
        return onContentTypeChange(targetContentType)
    }

    // Função para resetar agentes - SEMPRE executa, independente do agente atual
    const handleAgentReset = (agentType: ContentType) => {
        switch (agentType) {
            case 'gabi':
                window.dispatchEvent(new CustomEvent('resetGabi'))
                break
            case 'voto':
                window.dispatchEvent(new CustomEvent('resetVoto'))
                break
            case 'acordao':
                window.dispatchEvent(new CustomEvent('resetAcordao'))
                break
            case 'embargo_declaracao':
                window.dispatchEvent(new CustomEvent('resetEmbargoDeclaracao'))
                break
            case 'tce':
                window.dispatchEvent(new CustomEvent('resetTCE'))
                break
            case 'ac':
                window.dispatchEvent(new CustomEvent('resetAC'))
                break
            case 'cc':
                window.dispatchEvent(new CustomEvent('resetCC'))
                break
        }

        window.dispatchEvent(new CustomEvent('resetModel'))

        handleTabAgent(agentType)
        hideSidebar()
    }

    return (
        <Box
            sx={{ flexDirection: 'column' }}
            className={'new-sidebar-switcher dev-mode'}>
            <Box className='new-sidebar-switcher__nova-conversa'>
                {isMenuClose || !isLargeScreen ? (
                    <Tooltip
                        title={formatMessage('label.novoChat')}
                        placement='right-start'
                        arrow>
                        <IconButton
                            data-testid='new-chat'
                            className={
                                isMenuClose || !isLargeScreen
                                    ? 'new-sidebar-switcher__nova-conversa-menu-close--botao'
                                    : 'new-sidebar-switcher__nova-conversa--botao'
                            }
                            color='primary'
                            onClick={() => onClickNewChat(true)}>
                            <span className='icon-file-edit' />
                        </IconButton>
                    </Tooltip>
                ) : (
                    <ButtonUnio
                        fullWidth
                        size='medium'
                        data-testid='new-chat'
                        variant='contained'
                        disableElevation
                        onClick={() => onClickNewChat(true)}>
                        {formatMessage('label.novoChat')}
                    </ButtonUnio>
                )}
            </Box>
            <Divider className='divisor' />
            <SidebarSwitcherItem
                label={formatMessage('label.chats')}
                contentType='history'
                className={selected === 'history' ? 'selected' : ''}
                icon={<span className='icon-message' />}
                onContentTypeChange={() => navigateFromAgent('history')}
                isExpanded={isLargeScreen}
                isMenuClose={isMenuClose}
            />

            <SidebarSwitcherItem
                label={formatMessage('label.compartilhados')}
                contentType='share'
                className={selected === 'share' ? 'selected' : ''}
                icon={<span className='icon-share' />}
                onContentTypeChange={() => navigateFromAgent('share')}
                isExpanded={isLargeScreen}
                isMenuClose={isMenuClose}
            />

            <SidebarSwitcherItem
                label={formatMessage('label.arquivados')}
                contentType='archive'
                className={selected === 'archive' ? 'selected' : ''}
                icon={<span className='icon-archive' />}
                onContentTypeChange={() => navigateFromAgent('archive')}
                isExpanded={isLargeScreen}
                isMenuClose={isMenuClose}
            />

            {/* <If test={profile?.perfilDev}>   NÃO REMOVER POIS FAZ PARTE DO STORE
                 <SidebarSwitcherItem
                     label='Agente de IA'
                     contentType='store'
                     className={selected === 'store' ? 'selected' : ''}
                     icon={<span className='icon-AgentesIA' />}
                     onContentTypeChange={() => {
                         handleTabAgent('store')
                         hideSidebar()
                     }}
                     isExpanded={isLargeScreen}
                 />
             </If> */}
            {/* <If test={profile?.perfilDev}>
                <SidebarSwitcherItem
                    label={formatMessage('label.bibliotecaPrompts')}
                    contentType='prompts'
                    className={selected === 'prompts' ? 'selected' : ''}
                    icon={<span className='icon-ia-agent-library' />}
                    onContentTypeChange={() => navigateFromAgent('prompts')}
                    isExpanded={isLargeScreen}
                    isMenuClose={isMenuClose}
                />
            </If> */}

            <Divider className='divisor' />

            <If test={isLargeScreen && !isMenuClose}>
                <Box className={`sidebar-item ${selected === 'store' ? 'selected' : ''}`}>
                    <Box className='new-sidebar-switcher__label'>{formatMessage('label.agentesDeIa')}</Box>
                </Box>
            </If>

            <SidebarSwitcherItem
                label={formatMessage('label.gabi')}
                description={formatMessage('label.gabi.descricao')}
                contentType='gabi'
                className={selected === 'gabi' ? 'selected' : ''}
                icon={<span className='icon-chat-bot' />}
                onContentTypeChange={() => handleAgentReset('gabi')}
                isExpanded={isLargeScreen}
                isMenuClose={isMenuClose}
            />

            <SidebarSwitcherItem
                label={formatMessage('label.minutaDeVoto')}
                description={formatMessage('label.minutaDeVoto.descricao')}
                contentType='voto'
                className={selected === 'voto' ? 'selected' : ''}
                icon={<span className='icon-chat-bot' />}
                onContentTypeChange={() => handleAgentReset('voto')}
                isExpanded={isLargeScreen}
                isMenuClose={isMenuClose}
            />

            <SidebarSwitcherItem
                label={formatMessage('label.minutaDeAcordon')}
                description={formatMessage('label.minutaDeAcordon.descricao')}
                contentType='acordao'
                className={selected === 'acordao' ? 'selected' : ''}
                icon={<span className='icon-chat-bot' />}
                onContentTypeChange={() => handleAgentReset('acordao')}
                isExpanded={isLargeScreen}
                isMenuClose={isMenuClose}
            />

            <SidebarSwitcherItem
                label={formatMessage('label.minutaEmbargoDeclaracao')}
                description={formatMessage('label.minutaEmbargoDeclaracao.descricao')}
                contentType='embargo_declaracao'
                className={selected === 'embargo_declaracao' ? 'selected' : ''}
                icon={<span className='icon-chat-bot' />}
                onContentTypeChange={() => handleAgentReset('embargo_declaracao')}
                isExpanded={isLargeScreen}
                isMenuClose={isMenuClose}
            />

            {profile.perfilDevOrPreview && (
                <SidebarSwitcherItem
                    label={formatMessage('label.tce')}
                    description={formatMessage('label.tce.descricao')}
                    contentType='tce'
                    className={selected === 'tce' ? 'selected' : ''}
                    icon={<span className='icon-chat-bot' />}
                    onContentTypeChange={() => handleAgentReset('tce')}
                    isExpanded={isLargeScreen}
                    isMenuClose={isMenuClose}
                />
            )}
            {profile.perfilDevOrPreview && (
                <SidebarSwitcherItem
                    label={formatMessage('label.ac')}
                    description={formatMessage('label.ac.descricao')}
                    contentType='ac'
                    className={selected === 'ac' ? 'selected' : ''}
                    icon={<span className='icon-chat-bot' />}
                    onContentTypeChange={() => handleAgentReset('ac')}
                    isExpanded={isLargeScreen}
                    isMenuClose={isMenuClose}
                />
            )}
            {profile.perfilDevOrPreview && (
                <SidebarSwitcherItem
                    label={formatMessage('label.cc')}
                    description={formatMessage('label.cc.descricao')}
                    contentType='cc'
                    className={selected === 'cc' ? 'selected' : ''}
                    icon={<span className='icon-chat-bot' />}
                    onContentTypeChange={() => handleAgentReset('cc')}
                    isExpanded={isLargeScreen}
                    isMenuClose={isMenuClose}
                />
            )}
        </Box>
    )
}

export default SidebarSwitcher
