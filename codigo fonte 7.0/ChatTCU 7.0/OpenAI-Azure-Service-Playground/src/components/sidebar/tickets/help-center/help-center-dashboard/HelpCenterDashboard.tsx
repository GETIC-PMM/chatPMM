import React, { useState } from 'react'
import { Box, Divider, Tab, Tabs } from '@mui/material'
import { IUserInfo } from '../../../../../hooks/useUserInfo' // Ajuste o path conforme necessário
import './HelpCenterDashboard.scss'
import HelpCenter from 'src/components/sidebar/tickets/help-center/HelpCenter'
import CommentManager from 'src/components/sidebar/tickets/comment_manager/CommentManager'

interface HelpCanterDashboardProps {
    profile: IUserInfo
}

const HelpCanterDashboard: React.FC<HelpCanterDashboardProps> = () => {
    const [currentTab, setCurrentTab] = useState<'avaliacao' | 'fale-conosco'>('avaliacao')
    const handleTabChange = (event: React.SyntheticEvent, newValue: 'avaliacao' | 'fale-conosco') => {
        setCurrentTab(newValue)
    }

    return (
        <Box className='tickets-dashboard'>
            <Box className='tickets-dashboard__tabs'>
                <Tabs
                    value={currentTab}
                    onChange={handleTabChange}
                    variant='fullWidth'
                    className='tickets-dashboard__tabs-container'>
                    <Tab
                        value='avaliacao'
                        label='Avaliação'
                    />
                    <Tab
                        value='fale-conosco'
                        label='Fale conosco'
                    />
                </Tabs>
            </Box>

            <Divider />

            <Box className='tickets-dashboard__content'>
                {currentTab === 'avaliacao' && (
                    <Box className='tickets-dashboard__tickets'>
                        <CommentManager />
                    </Box>
                )}

                {currentTab === 'fale-conosco' && (
                    <Box className='tickets-dashboard__tickets'>
                        <HelpCenter />
                    </Box>
                )}
            </Box>
        </Box>
    )
}

export default HelpCanterDashboard
