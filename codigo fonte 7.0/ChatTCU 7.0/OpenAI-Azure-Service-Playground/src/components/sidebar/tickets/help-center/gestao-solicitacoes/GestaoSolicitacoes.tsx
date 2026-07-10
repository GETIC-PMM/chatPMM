import {
    Box,
    Select,
    MenuItem,
    InputLabel,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    IconButton,
    Paper,
    InputAdornment,
    Typography
} from '@mui/material'
import dayjs from 'dayjs'
import { useQueryClient } from '@tanstack/react-query'
import { useState, useMemo } from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { ButtonUnio, CheckboxUnio, FormControlUnio, TextFieldUnio } from 'src/design-system'
import { useTodasSolicitacoes, useSolicitacoes } from 'src/hooks/useSolicitacoes'
import { IUserInfo, useUserInfo } from 'src/hooks/useUserInfo'
import { ISolicitacao } from 'src/infrastructure/utils/types'
import { LocalizationProvider } from '@mui/x-date-pickers'
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs'
import { DatePicker } from '@mui/x-date-pickers/DatePicker'
import 'dayjs/locale/pt-br'
import SituacaoModal from '../../situacao-modal/SituacaoModal'
import SituacaoSelect, { getSituacaoLabel, SituacaoType } from '../../situacao-select/SituacaoSelect'
import { formatarData } from '../../utils/dateValidation.utils'
import { useExportSolicitacoes } from '../../utils/useExportSolicitacoes'
import { useFiltroData } from '../../utils/useFiltroData'
import { useSituacao, convertSituacaoToSolicitacaoBackend } from '../../utils/useSituacao'
import ExportButton from '../../ExportButton'
import HelpCenterDetailsModal from '../help-center-details-modal/HelpCenterDetailsModal'
import { sortSolicitacoes, getTipoLabel, getSequentialId, useSolicitacoesSort } from './solicitacoesSort.utils'

import './GestaoSolicitacoes.scss'

import { useAlert } from 'src/context/AlertContext'
import ArquivadosSolicitacoesDrawer from '../../arquivados-drawer/ArquivadosSolicitacoesDrawer'

const CustomIcon = ({ open, ...props }: any) => {
    return (
        <span
            {...props}
            className={`${props.className} ${open ? 'icon-chevron-up' : 'icon-chevron-down'}`}
        />
    )
}

const CustomCalendarIcon = (props: any) => {
    return (
        <span
            {...props}
            className='icon-calendar'
            style={{ fontSize: '20px' }}
        />
    )
}

const MIN_DATE = dayjs('2022-01-01')
const MAX_DATE = dayjs()

interface GestaoSolicitacoesProps {
    onClose?: () => void
}

const GestaoSolicitacoes: React.FC<GestaoSolicitacoesProps> = ({ onClose }) => {
    const profile = useUserInfo() as IUserInfo
    const { atualizarSolicitacao } = useSolicitacoes()
    const queryClient = useQueryClient()

    const [selectedRows, setSelectedRows] = useState<string[]>([])
    const [selecionarTodosGlobal, setSelecionarTodosGlobal] = useState(false)
    const [tipoFilter, setTipoFilter] = useState('')
    const [situacaoFilter, setSituacaoFilter] = useState<SituacaoType | ''>('')
    const [searchText, setSearchText] = useState('')
    const [selectedSolicitacao, setSelectedSolicitacao] = useState<ISolicitacao | null>(null)
    const [openDetailsModal, setOpenDetailsModal] = useState(false)
    const [page, setPage] = useState(1)
    const [itemsPerPage, setItemsPerPage] = useState(100)
    const [openArquivados, setOpenArquivados] = useState(false)
    const {
        periodoInicial,
        periodoFinal,
        periodoInicialAplicado,
        periodoFinalAplicado,
        erroDataInicial,
        erroDataFinal,
        handleChangePeriodoInicial,
        handleChangePeriodoFinal,
        handleLimparDataInicial,
        handleLimparDataFinal,
        handleAplicarFiltros: aplicarFiltrosData,
        filtrosDesabilitados
    } = useFiltroData({ minDate: MIN_DATE, maxDate: MAX_DATE })

    const { handleAlert } = useAlert()

    const { ordenarPor, ordem, handleSort, renderSortIcon } = useSolicitacoesSort(setTipoFilter, setPage)

    const {
        solicitacoes: solicitacoesRaw,
        total,
        isLoading,
        refetch
    } = useTodasSolicitacoes({
        tipo: tipoFilter ?? undefined,
        situacao: situacaoFilter ?? undefined,
        texto_pesquisa: searchText ?? undefined,
        data_inicio: periodoInicialAplicado,
        data_fim: periodoFinalAplicado,
        pagina: page,
        por_pagina: itemsPerPage,
        ordenar_por: ordenarPor === 'id' ? 'data_criacao' : ordenarPor ?? undefined,
        ordem: ordem ?? undefined
    })

    const solicitacoes = useMemo(
        () => sortSolicitacoes(solicitacoesRaw, ordenarPor, ordem),
        [solicitacoesRaw, ordenarPor, ordem]
    )

    const { handleExport } = useExportSolicitacoes({
        filtros: {
            tipo: tipoFilter ?? undefined,
            situacao: situacaoFilter ?? undefined,
            texto_pesquisa: searchText ?? undefined,
            data_inicio: periodoInicialAplicado,
            data_fim: periodoFinalAplicado,
            ordenar_por: ordenarPor === 'id' ? 'data_criacao' : ordenarPor ?? undefined,
            ordem: ordem ?? undefined
        },
        total,
        count: selecionarTodosGlobal ? total : selectedRows.length,
        dadosCarregados: solicitacoes.filter(s => selectedRows.includes(s.id))
    })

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

    const handleApplyFilters = () => {
        aplicarFiltrosData()
        setPage(1)
        refetch()
    }

    const handleSelectAll = (event: React.ChangeEvent<HTMLInputElement>) => {
        if (event.target.checked) {
            setSelectedRows(solicitacoes.map(s => s.id))
        } else {
            setSelecionarTodosGlobal(false)
            setSelectedRows([])
        }
    }

    const handleSelectRow = (id: string) => {
        setSelecionarTodosGlobal(false)
        setSelectedRows(prev => (prev.includes(id) ? prev.filter(rowId => rowId !== id) : [...prev, id]))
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
        refetch()
        handleCloseModal()
    }

    const { total: totalArquivados } = useTodasSolicitacoes({
        situacao: 'arquivado',
        pagina: 1,
        por_pagina: 1
    })

    const totalPages = Math.ceil(total / itemsPerPage)
    const startItem = (page - 1) * itemsPerPage + 1
    const endItem = Math.min(page * itemsPerPage, total)

    return (
        <LocalizationProvider
            dateAdapter={AdapterDayjs}
            adapterLocale='pt-br'>
            <Box className='gestao-solicitacoes'>
                <Box className='gestao-solicitacoes__header'>
                    <Typography
                        variant='h5'
                        sx={{ fontSize: '20px', fontWeight: 600, margin: 0 }}>
                        Gestão de solicitações
                    </Typography>
                    {onClose && (
                        <IconButton
                            onClick={onClose}
                            size='small'>
                            <span
                                className='icon-x'
                                style={{ fontSize: '20px' }}
                            />
                        </IconButton>
                    )}
                </Box>

                <Box className='gestao-solicitacoes__filters'>
                    <FormControlUnio
                        size='medium'
                        className='gestao-solicitacoes__filter-select'>
                        <InputLabel
                            id='tipo-label'
                            shrink={true}>
                            Tipo
                        </InputLabel>
                        <Select
                            labelId='tipo-label'
                            value={tipoFilter}
                            onChange={e => setTipoFilter(e.target.value)}
                            label='Tipo'
                            displayEmpty
                            IconComponent={CustomIcon}
                            renderValue={selected => {
                                if (!selected) return <span style={{ color: '#aaa' }}>Selecione...</span>
                                return getTipoLabel(selected)
                            }}
                            inputProps={{ 'aria-label': 'Tipo' }}
                            endAdornment={
                                tipoFilter && (
                                    <InputAdornment position='end'>
                                        <IconButton
                                            size='small'
                                            sx={{ mr: '8px' }}
                                            onClick={e => {
                                                e.stopPropagation()
                                                setTipoFilter('')
                                            }}>
                                            <span
                                                className='icon-x'
                                                style={{ fontSize: '16px' }}
                                            />
                                        </IconButton>
                                    </InputAdornment>
                                )
                            }>
                            <MenuItem value=''>Selecione...</MenuItem>
                            <MenuItem value='problema'>Relatar problemas</MenuItem>
                            <MenuItem value='elogio'>Fazer elogio</MenuItem>
                            <MenuItem value='recurso'>Solicitar recurso</MenuItem>
                        </Select>
                    </FormControlUnio>

                    <FormControlUnio className='gestao-solicitacoes__filter-select'>
                        <InputLabel
                            id='situacao-label'
                            shrink={true}>
                            Situação
                        </InputLabel>
                        <Select
                            labelId='situacao-label'
                            value={situacaoFilter}
                            onChange={e => setSituacaoFilter(e.target.value as SituacaoType | '')}
                            label='Situação'
                            displayEmpty
                            IconComponent={CustomIcon}
                            renderValue={selected => {
                                if (!selected) return <span style={{ color: '#aaa' }}>Selecione...</span>
                                return getSituacaoLabel(selected as SituacaoType)
                            }}
                            inputProps={{ 'aria-label': 'Situação' }}
                            endAdornment={
                                situacaoFilter && (
                                    <InputAdornment position='end'>
                                        <IconButton
                                            size='small'
                                            sx={{ mr: '8px' }}
                                            onClick={e => {
                                                e.stopPropagation()
                                                setSituacaoFilter('')
                                            }}>
                                            <span
                                                className='icon-x'
                                                style={{ fontSize: '16px' }}
                                            />
                                        </IconButton>
                                    </InputAdornment>
                                )
                            }>
                            <MenuItem value=''>Selecione...</MenuItem>
                            <MenuItem value='pendente'>{getSituacaoLabel('pendente')}</MenuItem>
                            <MenuItem value='verificado'>{getSituacaoLabel('verificado')}</MenuItem>
                            <MenuItem value='bug'>{getSituacaoLabel('bug')}</MenuItem>
                            <MenuItem value='melhoria'>{getSituacaoLabel('melhoria')}</MenuItem>
                            <MenuItem value='arquivado'>{getSituacaoLabel('arquivado')}</MenuItem>
                        </Select>
                    </FormControlUnio>

                    <Box
                        className='gestao-solicitacoes__filter-date'
                        sx={{ position: 'relative' }}>
                        <DatePicker
                            label='Período inicial'
                            value={periodoInicial}
                            onChange={handleChangePeriodoInicial}
                            format='DD/MM/YYYY'
                            minDate={MIN_DATE}
                            maxDate={MAX_DATE}
                            sx={{ width: '100%' }}
                            slots={{ openPickerIcon: CustomCalendarIcon }}
                            slotProps={{
                                textField: {
                                    size: 'medium',
                                    error: !!erroDataInicial,
                                    helperText: erroDataInicial,
                                    fullWidth: true
                                },
                                actionBar: { actions: ['clear', 'accept'] }
                            }}
                        />
                        {periodoInicial && (
                            <IconButton
                                size='small'
                                onClick={handleLimparDataInicial}
                                sx={{ position: 'absolute', right: 40, top: 14, zIndex: 1 }}>
                                <span
                                    className='icon-x'
                                    style={{ fontSize: '16px' }}
                                />
                            </IconButton>
                        )}
                    </Box>

                    <Box
                        className='gestao-solicitacoes__filter-date'
                        sx={{ position: 'relative' }}>
                        <DatePicker
                            label='Período final'
                            value={periodoFinal}
                            onChange={handleChangePeriodoFinal}
                            format='DD/MM/YYYY'
                            minDate={periodoInicial ?? MIN_DATE}
                            maxDate={MAX_DATE}
                            sx={{ width: '100%' }}
                            slots={{ openPickerIcon: CustomCalendarIcon }}
                            slotProps={{
                                textField: {
                                    size: 'medium',
                                    error: !!erroDataFinal,
                                    helperText: erroDataFinal,
                                    fullWidth: true
                                },
                                actionBar: { actions: ['clear', 'accept'] }
                            }}
                        />
                        {periodoFinal && (
                            <IconButton
                                size='small'
                                onClick={handleLimparDataFinal}
                                sx={{ position: 'absolute', right: 40, top: 14, zIndex: 1 }}>
                                <span
                                    className='icon-x'
                                    style={{ fontSize: '16px' }}
                                />
                            </IconButton>
                        )}
                    </Box>

                    <ButtonUnio
                        variant='contained'
                        size='medium'
                        className='gestao-solicitacoes__apply-btn'
                        onClick={handleApplyFilters}
                        disabled={filtrosDesabilitados}>
                        Aplicar filtros
                    </ButtonUnio>
                </Box>

                <Box className='gestao-solicitacoes__search-box'>
                    <TextFieldUnio
                        className='gestao-solicitacoes__search'
                        label='Busca geral'
                        placeholder='Digite para buscar...'
                        size='medium'
                        fullWidth
                        value={searchText}
                        onChange={e => setSearchText(e.target.value)}
                        onKeyDown={e => {
                            if (e.key === 'Enter' && !filtrosDesabilitados) {
                                handleApplyFilters()
                            }
                        }}
                        InputProps={{
                            endAdornment: (
                                <InputAdornment position='end'>
                                    {searchText ? (
                                        <IconButton
                                            size='small'
                                            onClick={() => setSearchText('')}
                                            edge='end'>
                                            <span
                                                className='icon-x'
                                                style={{ fontSize: '16px' }}
                                            />
                                        </IconButton>
                                    ) : (
                                        <span
                                            className='icon-search'
                                            style={{ fontSize: '20px' }}
                                        />
                                    )}
                                </InputAdornment>
                            )
                        }}
                    />
                </Box>

                <Box className='gestao-solicitacoes__selection-info'>
                    <Box className='gestao-solicitacoes__itens-selecionados'>
                        {selecionarTodosGlobal ? total : selectedRows.length} itens selecionados
                        {total > 0 && (
                            <ButtonUnio
                                size='medium'
                                onClick={() => {
                                    if (selecionarTodosGlobal) {
                                        setSelecionarTodosGlobal(false)
                                        setSelectedRows([])
                                    } else {
                                        setSelecionarTodosGlobal(true)
                                        setSelectedRows(solicitacoes.map(s => s.id))
                                    }
                                }}
                                sx={{ ml: 2, textTransform: 'none' }}>
                                {selecionarTodosGlobal
                                    ? `Desmarcar todos os ${total} itens`
                                    : `Selecionar todos os ${total} itens`}
                            </ButtonUnio>
                        )}
                    </Box>

                    <Box sx={{ display: 'flex', gap: 1 }}>
                        <ButtonUnio
                            variant='outlined'
                            size='medium'
                            onClick={() => setOpenArquivados(true)}
                            startIcon={
                                <span
                                    className='icon-archive'
                                    style={{ fontSize: '14px' }}
                                />
                            }>
                            Arquivados {totalArquivados > 0 && `(${totalArquivados})`}
                        </ButtonUnio>
                        <ExportButton
                            count={selecionarTodosGlobal ? total : selectedRows.length}
                            disabled={selectedRows.length === 0 && !selecionarTodosGlobal}
                            onExport={handleExport}
                        />
                    </Box>
                </Box>

                <TableContainer
                    component={Paper}
                    className='gestao-solicitacoes__table'>
                    <Table>
                        <TableHead>
                            <TableRow>
                                <TableCell padding='checkbox'>
                                    <CheckboxUnio
                                        checked={solicitacoes.length > 0 && selectedRows.length === solicitacoes.length}
                                        indeterminate={
                                            selectedRows.length > 0 && selectedRows.length < solicitacoes.length
                                        }
                                        onChange={handleSelectAll}
                                    />
                                </TableCell>
                                <TableCell
                                    onClick={() => handleSort('id')}
                                    sx={{ cursor: 'pointer', userSelect: 'none' }}>
                                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                                        ID
                                        {renderSortIcon('id')}
                                    </Box>
                                </TableCell>
                                <TableCell>Tipo</TableCell>
                                <TableCell>Usuário</TableCell>
                                <TableCell
                                    onClick={() => handleSort('data_criacao')}
                                    sx={{ cursor: 'pointer', userSelect: 'none' }}>
                                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                                        Data
                                        {renderSortIcon('data_criacao')}
                                    </Box>
                                </TableCell>
                                <TableCell>Anexo</TableCell>
                                <TableCell>Descrição</TableCell>
                                <TableCell>Situação</TableCell>
                            </TableRow>
                        </TableHead>
                        <TableBody>
                            {isLoading && (
                                <TableRow>
                                    <TableCell
                                        colSpan={9}
                                        align='center'
                                        sx={{ py: 4 }}>
                                        <Box style={{ textAlign: 'center', padding: '16px' }}>
                                            <SimpleLoading />
                                            <div className='info-text'>Carregando solicitações...</div>
                                        </Box>
                                    </TableCell>
                                </TableRow>
                            )}
                            {!isLoading && solicitacoes.length === 0 && (
                                <TableRow>
                                    <TableCell
                                        colSpan={9}
                                        align='center'
                                        sx={{ py: 4 }}>
                                        Nenhuma solicitação encontrada
                                    </TableCell>
                                </TableRow>
                            )}
                            {!isLoading &&
                                solicitacoes.length > 0 &&
                                solicitacoes.map(solicitacao => (
                                    <TableRow
                                        key={solicitacao.id}
                                        selected={selectedRows.includes(solicitacao.id)}
                                        className='gestao-solicitacoes__table-row'
                                        hover
                                        onClick={() => handleSolicitacaoClick(solicitacao)}
                                        sx={{ cursor: 'pointer' }}>
                                        <TableCell
                                            padding='checkbox'
                                            onClick={e => e.stopPropagation()}>
                                            <CheckboxUnio
                                                checked={selectedRows.includes(solicitacao.id)}
                                                onChange={() => handleSelectRow(solicitacao.id)}
                                            />
                                        </TableCell>
                                        <TableCell>{getSequentialId(solicitacoes, solicitacao)}</TableCell>
                                        <TableCell>{getTipoLabel(solicitacao.tipo)}</TableCell>
                                        <TableCell>{solicitacao.usuario_nome}</TableCell>
                                        <TableCell>{formatarData(solicitacao.data_criacao)}</TableCell>
                                        <TableCell>
                                            {solicitacao.arquivos && solicitacao.arquivos.length > 0 ? (
                                                <IconButton
                                                    size='small'
                                                    sx={{ pointerEvents: 'none' }}>
                                                    <span className='icon-paper-clip' />
                                                </IconButton>
                                            ) : (
                                                'Sem anexo'
                                            )}
                                        </TableCell>
                                        <TableCell
                                            sx={{
                                                maxWidth: '300px',
                                                overflow: 'hidden',
                                                textOverflow: 'ellipsis',
                                                whiteSpace: 'nowrap'
                                            }}>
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

                <Box className='gestao-solicitacoes__pagination'>
                    <FormControlUnio size='small'>
                        <Select
                            value={itemsPerPage}
                            onChange={e => {
                                setItemsPerPage(Number(e.target.value))
                                setPage(1)
                            }}
                            className='gestao-solicitacoes__items-per-page'
                            IconComponent={CustomIcon}>
                            <MenuItem value={25}>Itens por página: 25</MenuItem>
                            <MenuItem value={50}>Itens por página: 50</MenuItem>
                            <MenuItem value={100}>Itens por página: 100</MenuItem>
                        </Select>
                    </FormControlUnio>

                    <Typography variant='body2'>
                        {startItem}-{endItem} de {total} itens
                    </Typography>
                    <Typography variant='body2'>
                        {page} de {totalPages} páginas
                    </Typography>

                    <Box sx={{ display: 'flex', gap: 1 }}>
                        <IconButton
                            size='small'
                            disabled={page === 1}
                            onClick={() => setPage(1)}>
                            <i className='icon-chevrons-left' />
                        </IconButton>
                        <IconButton
                            size='small'
                            disabled={page === 1}
                            onClick={() => setPage(prev => prev - 1)}>
                            <i className='icon-chevron-left' />
                        </IconButton>
                        <IconButton
                            size='small'
                            disabled={page === totalPages}
                            onClick={() => setPage(prev => prev + 1)}>
                            <i className='icon-chevron-right' />
                        </IconButton>
                        <IconButton
                            size='small'
                            disabled={page === totalPages}
                            onClick={() => setPage(totalPages)}>
                            <i className='icon-chevrons-right' />
                        </IconButton>
                    </Box>
                </Box>
            </Box>

            {selectedSolicitacao && (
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
            <ArquivadosSolicitacoesDrawer
                open={openArquivados}
                onClose={() => setOpenArquivados(false)}
                onDesarquivado={() => queryClient.invalidateQueries({ queryKey: ['todas-solicitacoes'] })}
            />
        </LocalizationProvider>
    )
}

export default GestaoSolicitacoes
