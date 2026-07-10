import {
    Box,
    Typography,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    IconButton,
    Paper,
    Drawer,
    Select,
    MenuItem,
    InputLabel
} from '@mui/material'
import moment from 'moment'
import React, { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { ButtonUnio, FormControlUnio } from 'src/design-system'
import { useSolicitacoes } from 'src/hooks/useSolicitacoes'
import { useEstatisticasSolicitacoes, useSolicitacoesRecentes } from 'src/hooks/useSolicitacoesDashboard'
import { useUserInfo, IUserInfo } from 'src/hooks/useUserInfo'
import { ISolicitacao } from 'src/infrastructure/utils/types'
import TipoBarChart from './help-center-dashboard/graphics/TipoBarChart'
import VolumeMonthlyChart from './help-center-dashboard/graphics/VolumeMonthlyChart'
import SituacaoModal from '../situacao-modal/SituacaoModal'
import SituacaoSelect, { SituacaoType } from '../situacao-select/SituacaoSelect'
import { useSituacao, convertSituacaoToSolicitacaoBackend } from '../utils/useSituacao'
import GestaoSolicitacoes from './gestao-solicitacoes/GestaoSolicitacoes'
import { getSequentialIdGlobal } from './gestao-solicitacoes/solicitacoesSort.utils'
import HelpCenterDetailsModal from './help-center-details-modal/HelpCenterDetailsModal'

import './HelpCenter.scss'
import { useAlert } from 'src/context/AlertContext'

const CustomIcon = ({ open, ...props }: any) => {
    return (
        <span
            {...props}
            className={`${props.className} ${open ? 'icon-chevron-up' : 'icon-chevron-down'}`}
        />
    )
}

const HelpCenter: React.FC = () => {
    const profile = useUserInfo() as IUserInfo
    const queryClient = useQueryClient()
    const [openGestaoDrawer, setOpenGestaoDrawer] = useState(false)
    const [selectedSolicitacao, setSelectedSolicitacao] = useState<ISolicitacao | null>(null)
    const [openDetailsModal, setOpenDetailsModal] = useState(false)

    const currentYear = new Date().getFullYear()
    const [globalYear, setGlobalYear] = useState(currentYear)
    const years = Array.from({ length: currentYear - 2023 + 1 }, (_, i) => currentYear - i)
    const { handleAlert } = useAlert()
    const { stats } = useEstatisticasSolicitacoes(globalYear)
    const { atualizarSolicitacao } = useSolicitacoes()

    const {
        solicitacoes: solicitacoesRecentes,
        isLoading: loadingRecentes,
        refetch: refetchRecentes
    } = useSolicitacoesRecentes(4)

    // Hook de situação
    const {
        isSituacaoModalOpen,
        selectedItemForSituacao,
        handleOpenSituacaoModal,
        handleCloseSituacaoModal,
        handleSaveSituacao
    } = useSituacao<ISolicitacao>({
        onUpdate: async (solicitacao, data) => {
            await atualizarSolicitacao(solicitacao.id, data)
            await queryClient.invalidateQueries({ queryKey: ['solicitacoes', 'recentes'] })
            await queryClient.invalidateQueries({ queryKey: ['todas-solicitacoes'] })
            queryClient.invalidateQueries({ queryKey: ['historico', 'solicitacao', solicitacao.id] })
        },
        onSuccess: (situacao: SituacaoType) => {
            const labels: Record<SituacaoType, string> = {
                pendente: 'Marcado como Pendente',
                verificado: 'Marcado como Verificado',
                bug: 'Marcado como Bug',
                melhoria: 'Marcado como Melhoria',
                arquivado: 'Solicitação arquivada'
            }
            handleAlert('success', labels[situacao])
        },
        convertToBackend: convertSituacaoToSolicitacaoBackend
    })

    const handleOpenGestao = () => {
        setOpenGestaoDrawer(true)
    }

    const handleCloseGestao = () => {
        setOpenGestaoDrawer(false)
        refetchRecentes()
    }

    const handleSolicitacaoClick = (solicitacao: ISolicitacao) => {
        setSelectedSolicitacao(solicitacao)
        setOpenDetailsModal(true)
    }

    const handleCloseModal = () => {
        setOpenDetailsModal(false)
        setSelectedSolicitacao(null)
    }

    const handleSolicitacaoUpdated = () => {
        refetchRecentes()
        handleCloseModal()
    }

    const formatDate = (dateString: string) => {
        return moment(dateString).format('DD/MM/YYYY')
    }

    const getTipoLabel = (tipo: string) => {
        const labels: Record<string, string> = {
            problema: 'Relatar problemas',
            recurso: 'Solicitar recurso',
            elogio: 'Fazer elogio'
        }
        return labels[tipo] || tipo
    }

    return (
        <>
            <Box className='central-ajuda'>
                <Box className='central-ajuda__year-selector'>
                    <FormControlUnio
                        size='medium'
                        className='central-ajuda__year-select'>
                        <InputLabel>Ano</InputLabel>
                        <Select
                            value={globalYear}
                            onChange={e => {
                                const newYear = Number(e.target.value)
                                setGlobalYear(newYear)
                            }}
                            label='Ano'
                            IconComponent={CustomIcon}>
                            {years.map(year => (
                                <MenuItem
                                    key={year}
                                    value={year}>
                                    {year}
                                </MenuItem>
                            ))}
                        </Select>
                    </FormControlUnio>
                </Box>

                <Box className='central-ajuda__charts'>
                    <Box className='central-ajuda__chart-item central-ajuda__chart-item--large'>
                        <VolumeMonthlyChart
                            startYear={2023}
                            selectedYear={globalYear}
                            key={`volume-${globalYear}`}
                        />
                    </Box>
                    <Box className='central-ajuda__chart-item central-ajuda__chart-item--small'>
                        <TipoBarChart
                            startYear={2020}
                            selectedYear={globalYear}
                            key={`tipo-${globalYear}`}
                        />
                    </Box>
                </Box>

                <Typography
                    variant='h6'
                    className='central-ajuda__solicitations-title'>
                    Solicitações recentes
                </Typography>

                {loadingRecentes && (
                    <Box className='central-ajuda__loading'>
                        <SimpleLoading />
                    </Box>
                )}
                {!loadingRecentes && (!solicitacoesRecentes || solicitacoesRecentes.length === 0) && (
                    <Box className='central-ajuda__empty'>
                        <Typography
                            variant='body2'
                            color='text.secondary'>
                            Nenhuma solicitação encontrada
                        </Typography>
                    </Box>
                )}
                {!loadingRecentes && solicitacoesRecentes && solicitacoesRecentes.length > 0 && (
                    <TableContainer
                        component={Paper}
                        className='central-ajuda__table-container'>
                        <Table>
                            <TableHead>
                                <TableRow>
                                    <TableCell>ID</TableCell>
                                    <TableCell>Tipo</TableCell>
                                    <TableCell>Usuário</TableCell>
                                    <TableCell>Data</TableCell>
                                    <TableCell>Anexo</TableCell>
                                    <TableCell>Descrição</TableCell>
                                    <TableCell>Situação</TableCell>
                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {solicitacoesRecentes.map((solicitacao: ISolicitacao) => (
                                    <TableRow
                                        key={solicitacao.id}
                                        className='central-ajuda__table-row'
                                        hover
                                        onClick={() => handleSolicitacaoClick(solicitacao)}
                                        sx={{ cursor: 'pointer' }}>
                                        <TableCell>
                                            {getSequentialIdGlobal(
                                                stats?.total_solicitacoes ?? 0,
                                                solicitacoesRecentes,
                                                solicitacao
                                            )}
                                        </TableCell>
                                        <TableCell>{getTipoLabel(solicitacao.tipo)}</TableCell>
                                        <TableCell>{solicitacao.usuario_nome}</TableCell>
                                        <TableCell>{formatDate(solicitacao.data_criacao)}</TableCell>
                                        <TableCell onClick={e => e.stopPropagation()}>
                                            {solicitacao.arquivos && solicitacao.arquivos.length > 0 ? (
                                                <IconButton
                                                    size='small'
                                                    data-testid='attachment-button'
                                                    className='central-ajuda__attachment-btn'>
                                                    <span className='icon-paper-clip' />
                                                </IconButton>
                                            ) : (
                                                'Sem anexo'
                                            )}
                                        </TableCell>
                                        <TableCell className='central-ajuda__description-cell'>
                                            {solicitacao.descricao}
                                        </TableCell>
                                        <TableCell onClick={e => e.stopPropagation()}>
                                            <SituacaoSelect
                                                item={solicitacao}
                                                showResolvido={true}
                                                onClick={e => {
                                                    e.stopPropagation()
                                                    handleOpenSituacaoModal(solicitacao)
                                                }}
                                            />
                                        </TableCell>
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                    </TableContainer>
                )}

                <Box className='central-ajuda__footer'>
                    <ButtonUnio
                        variant='contained'
                        endIcon={<i className='icon-chevron-right' />}
                        className='central-ajuda__view-all'
                        onClick={handleOpenGestao}>
                        Ver todas solicitações
                    </ButtonUnio>
                </Box>
            </Box>

            <Drawer
                anchor='right'
                open={openGestaoDrawer}
                onClose={handleCloseGestao}
                PaperProps={{ className: 'central-ajuda__drawer-paper' }}>
                <Box className='central-ajuda__drawer-content'>
                    <Box className='central-ajuda__drawer-scroll'>
                        <GestaoSolicitacoes onClose={handleCloseGestao} />
                    </Box>
                </Box>
            </Drawer>

            {selectedSolicitacao && openDetailsModal && (
                <HelpCenterDetailsModal
                    open={openDetailsModal}
                    solicitacao={selectedSolicitacao}
                    profile={profile}
                    onClose={handleCloseModal}
                    onSolicitacaoUpdated={handleSolicitacaoUpdated}
                />
            )}

            {isSituacaoModalOpen && selectedItemForSituacao && (
                <SituacaoModal
                    open={isSituacaoModalOpen}
                    item={selectedItemForSituacao}
                    showResolvido={true}
                    onClose={handleCloseSituacaoModal}
                    onSave={handleSaveSituacao}
                />
            )}
        </>
    )
}

export default HelpCenter
