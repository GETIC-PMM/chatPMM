import { atualizaBasesConhecimentosSelecionadoNoCache } from '../sidebar/history/BasesConhecimentosAccordion'
import React from 'react'
import { ButtonUnio } from 'src/design-system'

import { Box, Divider, Fade, ListItem, Typography, useMediaQuery, useTheme } from '@mui/material'
import { useQueryClient } from '@tanstack/react-query'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import ListItemText from '@mui/material/ListItemText'
import Menu from '@mui/material/Menu'

import { AgentModel } from '../../shared/interfaces/AgentModel'

import './SelectAgent.scss'

interface SelectAgentProps {
    selectedAgent: AgentModel | undefined
    setSelectedAgent: any
    isDisabled: boolean | undefined
}

const SelectAgent: React.FC<SelectAgentProps> = props => {
    const { selectedAgent, setSelectedAgent, isDisabled } = props
    const theme = useTheme()
    const isMobile = useMediaQuery(theme.breakpoints.down('sm'))
    const isTablet = useMediaQuery(theme.breakpoints.between('sm', 'md'))
    const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null)
    const open = Boolean(anchorEl)
    const queryClient = useQueryClient()
    const agentList: AgentModel[] | undefined = queryClient.getQueryData(['basesConhecimentos'])

    const isComponentDisabled = isDisabled || agentList?.length === 0

    const getMenuMaxHeight = () => {
        if (isMobile) return '50vh'
        if (isTablet) return '60vh'
        return '50vh'
    }

    const handleClick = (event: React.MouseEvent<HTMLElement>) => {
        if (isComponentDisabled) return
        setAnchorEl(event.currentTarget)
    }

    const handleClose = () => {
        setAnchorEl(null)
    }

    const handleSelect = (agent: AgentModel) => {
        if (isComponentDisabled) return
        atualizaBasesConhecimentosSelecionadoNoCache(queryClient, agent)
        setAnchorEl(null)
        agent.selected = true
        setSelectedAgent(agent)
    }

    return (
        <Box>
            <Box className='select-agent'>
                <Box className={`select-agent__model-box ${isComponentDisabled ? 'disabled' : ''}`}>
                    <ButtonUnio
                        size='small'
                        id='fade-button'
                        className='select-agent__button'
                        data-testid={'button-menu-agent'}
                        aria-controls={open ? 'fade-menu' : undefined}
                        aria-haspopup='true'
                        aria-expanded={open ? 'true' : undefined}
                        onClick={handleClick}
                        disabled={isComponentDisabled}
                        endIcon={
                            <span
                                className='icon-chevron-down'
                                style={{ fontSize: '14px' }}
                            />
                        }
                        startIcon={<span className='icon-layers' />}>
                        <Box className='select-agent__label'>{selectedAgent?.labelAgente}</Box>
                    </ButtonUnio>
                </Box>
            </Box>
            <Box id='select-agent__menu'>
                <Menu
                    id='fade-menu'
                    anchorEl={anchorEl}
                    data-testid={'button-close-menu'}
                    open={open}
                    onClose={handleClose}
                    TransitionComponent={Fade}
                    slotProps={{
                        paper: {
                            style: {
                                maxHeight: getMenuMaxHeight()
                            }
                        }
                    }}>
                    <nav aria-label='main mailbox folders'>
                        <Typography
                            variant='subtitle2'
                            sx={{ py: 1, px: 2, fontWeight: '600' }}>
                            Bases de conhecimento
                        </Typography>
                        <Divider variant='middle' />
                        <List className='select-agent__list'>
                            {agentList?.map(agent => (
                                <ListItem
                                    disablePadding
                                    key={agent.labelAgente.replace(' ', '_')}
                                    data-testid='label-button-agent'>
                                    <ListItemButton
                                        disabled={agent.disabled}
                                        selected={agent.selected}
                                        className='select-agent__list-item'
                                        data-testid={'button-select-agent'}
                                        onClick={() => handleSelect(agent)}>
                                        <ListItemText
                                            className='select-agent__list-item-nome'
                                            primary={agent.labelAgente}
                                        />
                                    </ListItemButton>
                                </ListItem>
                            ))}
                        </List>
                    </nav>
                </Menu>
            </Box>
        </Box>
    )
}

export default SelectAgent
