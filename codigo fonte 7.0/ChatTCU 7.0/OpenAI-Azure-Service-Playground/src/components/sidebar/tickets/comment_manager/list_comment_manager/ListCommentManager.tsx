import {
    Box,
    FormControl,
    IconButton,
    InputAdornment,
    InputLabel,
    MenuItem,
    Paper,
    Select,
    SelectChangeEvent,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Typography
} from '@mui/material'
import {
    getSequentialIdGlobal,
    sortComentarios,
    useComentariosSort
} from 'src/components/sidebar/tickets/comment_manager/list_comment_manager/comentariosSort.utils'
import dayjs from 'dayjs'
import moment from 'moment/moment'
import React, { useMemo, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useAlert } from 'src/context/AlertContext'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import CommentDetailsModal from 'src/components/sidebar/tickets/comment_manager/comment-details-modal/CommentDetailsModal'
import { ButtonUnio, CheckboxUnio, FormControlUnio, TextFieldUnio } from 'src/design-system'
import { useTodosComentarios } from 'src/hooks/useAvaliacoes'
import { useComentarios } from 'src/hooks/useComentarios'
import { IUserInfo, useUserInfo } from 'src/hooks/useUserInfo'
import { IComentario } from 'src/infrastructure/utils/types'

import { DatePicker, LocalizationProvider } from '@mui/x-date-pickers'
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs'

import SituacaoModal from '../../situacao-modal/SituacaoModal'
import SituacaoSelect, { getSituacaoLabel, SituacaoType } from '../../situacao-select/SituacaoSelect'
import { useExportAvaliacoes } from '../../utils/useExportAvaliacoes'
import { useFiltroData } from '../../utils/useFiltroData'
import { convertSituacaoToComentarioBackend, useSituacao } from '../../utils/useSituacao'
import ExportButton from '../../ExportButton'
import { MotivoReacaoDisliked, MotivoReacaoLiked } from './MotivoReacao.enum'

import './ListCommentManager.scss'
import ArquivadosAvaliacoesDrawer from '../../arquivados-drawer/ArquivadosAvaliacoesDrawer'

interface ListCommentManagerProps {
    onClose?: () => void
}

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
        />
    )
}

const getDadosSigilososSelectValue = (filter: boolean | null): string => {
    if (filter === null) return ''
    return filter === false ? 'sim' : 'nao'
}

const MIN_DATE = dayjs('2022-01-01')
const MAX_DATE = dayjs()

const ListCommentManager: React.FC<ListCommentManagerProps> = ({ onClose }) => {
    const profile = useUserInfo() as IUserInfo
    const { atualizarComentario } = useComentarios()
    const { handleAlert } = useAlert()
    const [selectedRows, setSelectedRows] = useState<string[]>([])
    const [tipoAvaliacao, setTipoAvaliacao] = useState('')
    const [tipoMotivoAvaliacao, setTipoMotivoAvaliacao] = useState('')
    const [situacaoFilter, setSituacaoFilter] = useState<SituacaoType | ''>('')
    const [dadosSigilososFilter, setDadosSigilososFilter] = useState<boolean | null>(null)
    const [searchText, setSearchText] = useState('')
    const [selectedComentario, setSelectedComentario] = useState<IComentario | null>(null)
    const [page, setPage] = useState(1)
    const [itemsPerPage, setItemsPerPage] = useState(100)
    const [motivosAvaliacao, setMotivosAvaliacao] = useState<{ key: string; label: string }[]>([])
    const [openDetailsModal, setOpenDetailsModal] = useState(false)
    const [selecionarTodosGlobal, setSelecionarTodosGlobal] = useState(false)
    const [openArquivados, setOpenArquivados] = useState(false)

    const motivosLiked = [
        { key: 'ajudou', label: MotivoReacaoLiked.AJUDOU_RESOLVER_PROBLEMA },
        { key: 'clara', label: MotivoReacaoLiked.CLARA_FACIL_ENTENDER },
        { key: 'exata', label: MotivoReacaoLiked.RESPONDEU_EXATAMENTE },
        { key: 'atualizada', label: MotivoReacaoLiked.INFORMACAO_ATUALIZADA_PRECISA },
        { key: 'outra', label: MotivoReacaoLiked.OUTRO }
    ]
    const motivosDisliked = [
        { key: 'inveridico', label: MotivoReacaoDisliked.RESPOSTA_INCORRETA_INCOMPLETA },
        { key: 'desatualizado', label: MotivoReacaoDisliked.INFORMACAO_DESATUALIZADA },
        { key: 'nao_ajudou', label: MotivoReacaoDisliked.NAO_ENTENDI_EXPLICACAO },
        { key: 'ofensivo', label: MotivoReacaoDisliked.RESPOSTA_OFENSIVA_INAPROPRIADA },
        { key: 'outra', label: MotivoReacaoDisliked.OUTRA }
    ]

    const { ordenarPor, ordem, handleSort, renderSortIcon } = useComentariosSort(setTipoAvaliacao, setPage)

    const queryClient = useQueryClient()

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

    const {
        comentarios: comentarioRaw,
        total,
        isLoading,
        refetch
    } = useTodosComentarios({
        tipo: tipoAvaliacao || undefined,
        tipoMotivoAvaliacao: tipoMotivoAvaliacao || undefined,
        situacao: situacaoFilter || undefined,
        texto_pesquisa: searchText || undefined,
        data_inicio: periodoInicialAplicado ?? undefined,
        data_fim: periodoFinalAplicado ?? undefined,
        autoriza_acesso_interacao: dadosSigilososFilter ?? undefined,
        pagina: page,
        por_pagina: itemsPerPage,
        ordenar_por: ordenarPor ?? 'data',
        ordem: ordem ?? 'desc'
    })

    const { total: totalArquivados } = useTodosComentarios({
        situacao: 'arquivado',
        pagina: 1,
        por_pagina: 1
    })

    const comentarios = useMemo(
        () => sortComentarios(comentarioRaw, ordenarPor, ordem),
        [comentarioRaw, ordenarPor, ordem]
    )

    const { handleExport } = useExportAvaliacoes({
        filtros: {
            tipo: tipoAvaliacao || undefined,
            tipoMotivoAvaliacao: tipoMotivoAvaliacao || undefined,
            situacao: situacaoFilter || undefined,
            texto_pesquisa: searchText || undefined,
            data_inicio: periodoInicialAplicado ?? undefined,
            data_fim: periodoFinalAplicado ?? undefined,
            autoriza_acesso_interacao: dadosSigilososFilter ?? undefined,
            ordenar_por: ordenarPor ?? 'data',
            ordem: ordem ?? 'desc'
        },
        total,
        count: selecionarTodosGlobal ? total : selectedRows.length,
        dadosCarregados: comentarios.filter(c => selectedRows.includes(c.id.toString()))
    })

    const {
        isSituacaoModalOpen,
        selectedItemForSituacao,
        handleOpenSituacaoModal,
        handleCloseSituacaoModal,
        handleSaveSituacao
    } = useSituacao<IComentario>({
        onUpdate: async (comentario, data) => {
            await atualizarComentario(
                comentario.chatId?.toString() ?? '',
                comentario.mensagemId?.toString() ?? '',
                data
            )
            await queryClient.invalidateQueries({ queryKey: ['todos-comentarios'] })
        },
        onSuccess: (situacao: SituacaoType) => {
            const labels: Record<SituacaoType, string> = {
                pendente: 'Marcado como Pendente',
                verificado: 'Marcado como Verificado',
                bug: 'Marcado como Bug',
                melhoria: 'Marcado como Melhoria',
                arquivado: 'Feedback arquivado'
            }
            handleAlert('success', labels[situacao])
        },

        convertToBackend: convertSituacaoToComentarioBackend
    })

    const totalParaId = total

    const handleApplyFilters = () => {
        aplicarFiltrosData()
        setPage(1)
        refetch()
    }

    const handleSelectAll = (event: React.ChangeEvent<HTMLInputElement>) => {
        if (event.target.checked) {
            setSelectedRows(comentarios.map(s => s.id.toString()))
        } else {
            setSelecionarTodosGlobal(false)
            setSelectedRows([])
        }
    }

    const handleComentarioClick = (comentario: IComentario) => {
        setSelectedComentario(comentario)
        setOpenDetailsModal(true)
    }

    const formatDate = (dateString: string) => {
        return moment(dateString).format('DD/MM/YYYY')
    }

    const handleSelectRow = (id: string) => {
        setSelecionarTodosGlobal(false)
        setSelectedRows(prev =>
            prev.includes(String(id)) ? prev.filter(rowId => rowId !== id.toString()) : [...prev, id.toString()]
        )
    }

    const totalPages = Math.ceil(total / itemsPerPage)
    const startItem = (page - 1) * itemsPerPage + 1
    const endItem = Math.min(page * itemsPerPage, total)

    const handleCloseModal = () => {
        setOpenDetailsModal(false)
        setSelectedComentario(null)
    }

    const handleComentarioUpdated = () => {
        refetch()
        handleCloseModal()
    }

    const handleTipoAvaliacaoChange = (e: SelectChangeEvent<string>) => {
        const value = e.target.value
        setTipoAvaliacao(value)
        setTipoMotivoAvaliacao('')
        if (value === 'LIKED') {
            setMotivosAvaliacao(motivosLiked)
        } else if (value === 'DISLIKED') {
            setMotivosAvaliacao(motivosDisliked)
        } else {
            setMotivosAvaliacao([])
        }
    }

    const getDadosSigilosos = (comentario: IComentario) => {
        if (comentario.autoriza_acesso_interacao === false) return 'Sim'
        if (comentario.autoriza_acesso_interacao === true) return 'Não'
        return '—'
    }

    return (
        <LocalizationProvider
            dateAdapter={AdapterDayjs}
            adapterLocale='pt-br'>
            <Box className='list-comment-manager'>
                <Box className='list-comment-manager__header'>
                    <Typography variant='h5'>Gestão de comentários</Typography>
                    <IconButton
                        onClick={onClose}
                        size='small'>
                        <i className='icon-x' />
                    </IconButton>
                </Box>

                <Box className='list-comment-manager__filters'>
                    <FormControlUnio
                        className='list-comment-manager__filter-select'
                        size='medium'>
                        <InputLabel
                            id='avaliacao-label'
                            shrink={true}>
                            Avaliação
                        </InputLabel>
                        <Select
                            labelId='avaliacao-label'
                            value={tipoAvaliacao}
                            onChange={handleTipoAvaliacaoChange}
                            label='Avaliação'
                            displayEmpty
                            IconComponent={CustomIcon}
                            renderValue={selected => {
                                if (!selected)
                                    return (
                                        <span className='list-comment-manager__select-placeholder'>Selecione...</span>
                                    )
                                if (selected === 'LIKED') return 'Gostei'
                                if (selected === 'DISLIKED') return 'Não gostei'
                                return selected
                            }}
                            inputProps={{ 'aria-label': 'Avaliação' }}
                            endAdornment={
                                tipoAvaliacao && (
                                    <InputAdornment position='end'>
                                        <IconButton
                                            size='medium'
                                            className='list-comment-manager__select-clear-btn'
                                            onClick={e => {
                                                e.stopPropagation()
                                                setTipoAvaliacao('')
                                            }}>
                                            <span className='icon-x' />
                                        </IconButton>
                                    </InputAdornment>
                                )
                            }>
                            <MenuItem value=''>Selecione...</MenuItem>
                            <MenuItem value='LIKED'>Gostei</MenuItem>
                            <MenuItem value='DISLIKED'>Não gostei</MenuItem>
                        </Select>
                    </FormControlUnio>

                    <FormControlUnio
                        className='list-comment-manager__filter-select'
                        size='medium'>
                        <InputLabel
                            id='motivo-label'
                            shrink={true}>
                            Motivo da avaliação
                        </InputLabel>
                        <Select
                            labelId='motivo-label'
                            value={tipoMotivoAvaliacao}
                            onChange={e => setTipoMotivoAvaliacao(e.target.value)}
                            label='Motivo da avaliação'
                            disabled={!tipoAvaliacao}
                            displayEmpty
                            IconComponent={CustomIcon}
                            renderValue={selected => {
                                if (!selected)
                                    return (
                                        <span className='list-comment-manager__select-placeholder'>Selecione...</span>
                                    )
                                return motivosAvaliacao.find(m => m.key === selected)?.label ?? selected
                            }}
                            inputProps={{ 'aria-label': 'Motivo da avaliação' }}
                            endAdornment={
                                tipoMotivoAvaliacao && (
                                    <InputAdornment position='end'>
                                        <IconButton
                                            size='medium'
                                            className='list-comment-manager__select-clear-btn'
                                            onClick={e => {
                                                e.stopPropagation()
                                                setTipoMotivoAvaliacao('')
                                            }}>
                                            <span className='icon-x' />
                                        </IconButton>
                                    </InputAdornment>
                                )
                            }>
                            <MenuItem value=''>Selecione...</MenuItem>
                            {motivosAvaliacao.map(motivo => (
                                <MenuItem
                                    key={motivo.key}
                                    value={motivo.key}>
                                    {motivo.label}
                                </MenuItem>
                            ))}
                        </Select>
                    </FormControlUnio>

                    <FormControlUnio
                        className='list-comment-manager__filter-select'
                        size='medium'>
                        <InputLabel
                            id='situacao-label'
                            shrink={true}>
                            Situação
                        </InputLabel>
                        <Select<SituacaoType | ''>
                            labelId='situacao-label'
                            value={situacaoFilter}
                            onChange={e => setSituacaoFilter(e.target.value as SituacaoType | '')}
                            label='Situação'
                            displayEmpty
                            IconComponent={CustomIcon}
                            renderValue={selected => {
                                if (!selected)
                                    return (
                                        <span className='list-comment-manager__select-placeholder'>Selecione...</span>
                                    )
                                return getSituacaoLabel(selected as SituacaoType)
                            }}
                            inputProps={{ 'aria-label': 'Situação' }}
                            endAdornment={
                                situacaoFilter && (
                                    <InputAdornment position='end'>
                                        <IconButton
                                            size='medium'
                                            className='list-comment-manager__select-clear-btn'
                                            onClick={e => {
                                                e.stopPropagation()
                                                setSituacaoFilter('')
                                            }}>
                                            <span className='icon-x' />
                                        </IconButton>
                                    </InputAdornment>
                                )
                            }>
                            <MenuItem value='pendente'>{getSituacaoLabel('pendente')}</MenuItem>
                            <MenuItem value='verificado'>{getSituacaoLabel('verificado')}</MenuItem>
                            <MenuItem value='bug'>{getSituacaoLabel('bug')}</MenuItem>
                            <MenuItem value='melhoria'>{getSituacaoLabel('melhoria')}</MenuItem>
                            <MenuItem value='arquivado'>{getSituacaoLabel('arquivado')}</MenuItem>
                        </Select>
                    </FormControlUnio>

                    <FormControlUnio
                        className='list-comment-manager__filter-select'
                        size='medium'>
                        <InputLabel
                            id='dados-sigilosos-label'
                            shrink={true}>
                            Dados Sigilosos
                        </InputLabel>
                        <Select
                            labelId='dados-sigilosos-label'
                            value={getDadosSigilososSelectValue(dadosSigilososFilter)}
                            onChange={e => {
                                const val = e.target.value
                                if (val === '') setDadosSigilososFilter(null)
                                else if (val === 'sim') setDadosSigilososFilter(false)
                                else setDadosSigilososFilter(true)
                            }}
                            label='Dados Sigilosos'
                            displayEmpty
                            IconComponent={CustomIcon}
                            renderValue={selected => {
                                if (!selected)
                                    return (
                                        <span className='list-comment-manager__select-placeholder'>Selecione...</span>
                                    )
                                return selected === 'sim' ? 'Sim' : 'Não'
                            }}
                            inputProps={{ 'aria-label': 'Dados Sigilosos' }}
                            endAdornment={
                                dadosSigilososFilter !== null && (
                                    <InputAdornment position='end'>
                                        <IconButton
                                            size='medium'
                                            className='list-comment-manager__select-clear-btn'
                                            onClick={e => {
                                                e.stopPropagation()
                                                setDadosSigilososFilter(null)
                                            }}>
                                            <span className='icon-x' />
                                        </IconButton>
                                    </InputAdornment>
                                )
                            }>
                            <MenuItem value=''>Selecione...</MenuItem>
                            <MenuItem value='sim'>Sim</MenuItem>
                            <MenuItem value='nao'>Não</MenuItem>
                        </Select>
                    </FormControlUnio>

                    <Box className='list-comment-manager__filter-date'>
                        <DatePicker
                            label='Período inicial'
                            value={periodoInicial}
                            onChange={handleChangePeriodoInicial}
                            format='DD/MM/YYYY'
                            minDate={MIN_DATE}
                            maxDate={MAX_DATE}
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
                                size='medium'
                                onClick={handleLimparDataInicial}
                                className='list-comment-manager__filter-date-clear-btn'>
                                <span className='icon-x' />
                            </IconButton>
                        )}
                    </Box>

                    <Box className='list-comment-manager__filter-date'>
                        <DatePicker
                            label='Período final'
                            value={periodoFinal}
                            onChange={handleChangePeriodoFinal}
                            format='DD/MM/YYYY'
                            minDate={periodoInicial || MIN_DATE}
                            maxDate={MAX_DATE}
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
                                size='medium'
                                onClick={handleLimparDataFinal}
                                className='list-comment-manager__filter-date-clear-btn'>
                                <span className='icon-x' />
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
                        className='list-comment-manager__filter-search'
                        label='Busca geral'
                        size='medium'
                        placeholder='Digite para buscar'
                        fullWidth
                        value={searchText}
                        onChange={e => setSearchText(e.target.value)}
                        onKeyDown={e => {
                            if (e.key === 'Enter') handleApplyFilters()
                        }}
                        InputProps={{
                            endAdornment: (
                                <InputAdornment position='end'>
                                    {searchText ? (
                                        <IconButton
                                            size='medium'
                                            onClick={() => setSearchText('')}
                                            edge='end'>
                                            <i className='icon-x' />
                                        </IconButton>
                                    ) : (
                                        <i className='icon-search' />
                                    )}
                                </InputAdornment>
                            )
                        }}
                    />
                </Box>

                <Box className='list-comment-manager__selection-info'>
                    <Box className='list-comment-manager__itens-selecionados'>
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
                                        setSelectedRows(comentarios.map(c => c.id.toString()))
                                    }
                                }}
                                className='list-comment-manager__selecionar-todos-btn'>
                                {selecionarTodosGlobal
                                    ? `Desmarcar todos os ${total} itens`
                                    : `Selecionar todos os ${total} itens`}
                            </ButtonUnio>
                        )}
                    </Box>
                    <Box className='list-comment-manager__selection-actions'>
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
                    className='list-comment-manager__table'>
                    <Table>
                        <TableHead>
                            <TableRow>
                                <TableCell padding='checkbox'>
                                    <CheckboxUnio
                                        checked={comentarios.length > 0 && selectedRows.length === comentarios.length}
                                        indeterminate={
                                            selectedRows.length > 0 && selectedRows.length < comentarios.length
                                        }
                                        onChange={handleSelectAll}
                                    />
                                </TableCell>
                                <TableCell
                                    onClick={() => handleSort('id')}
                                    className='list-comment-manager__sortable-cell'>
                                    <Box className='list-comment-manager__sort-box'>ID {renderSortIcon('id')}</Box>
                                </TableCell>
                                <TableCell>Avaliação</TableCell>
                                <TableCell>Usuário</TableCell>
                                <TableCell
                                    onClick={() => handleSort('data')}
                                    className='list-comment-manager__sortable-cell'>
                                    <Box className='list-comment-manager__sort-box'>Data {renderSortIcon('data')}</Box>
                                </TableCell>
                                <TableCell>Motivo da avaliação</TableCell>
                                <TableCell>Comentários</TableCell>
                                <TableCell>Dados Sigilosos</TableCell>
                                <TableCell>Situação</TableCell>
                            </TableRow>
                        </TableHead>

                        <TableBody>
                            {isLoading && (
                                <TableRow>
                                    <TableCell
                                        colSpan={9}
                                        align='center'
                                        className='list-comment-manager__empty-cell'>
                                        <SimpleLoading />
                                        <div className='info-text'>Carregando avaliações...</div>
                                    </TableCell>
                                </TableRow>
                            )}
                            {!isLoading && comentarios.length === 0 && (
                                <TableRow>
                                    <TableCell
                                        colSpan={9}
                                        align='center'
                                        className='list-comment-manager__empty-cell'>
                                        Nenhum comentário encontrado
                                    </TableCell>
                                </TableRow>
                            )}
                            {!isLoading &&
                                comentarios.length > 0 &&
                                comentarios.map(comentario => (
                                    <TableRow
                                        key={comentario.id}
                                        selected={selectedRows.includes(comentario.id.toString())}
                                        className='list-comment-manager__table-row'
                                        hover
                                        onClick={() => handleComentarioClick(comentario)}>
                                        <TableCell
                                            padding='checkbox'
                                            onClick={e => e.stopPropagation()}>
                                            <CheckboxUnio
                                                checked={selectedRows.includes(comentario.id.toString())}
                                                onChange={() => handleSelectRow(comentario.id)}
                                            />
                                        </TableCell>
                                        <TableCell>
                                            {getSequentialIdGlobal(
                                                totalParaId,
                                                comentarios,
                                                comentario,
                                                page,
                                                itemsPerPage,
                                                ordem
                                            )}
                                        </TableCell>
                                        <TableCell>{comentario.avaliacao}</TableCell>
                                        <TableCell>{comentario.usuario}</TableCell>
                                        <TableCell>{formatDate(comentario.data)}</TableCell>
                                        <TableCell>{comentario.motivo}</TableCell>
                                        <TableCell className='list-comment-manager__comentario-cell'>
                                            {comentario.comentarios}
                                        </TableCell>
                                        <TableCell>{getDadosSigilosos(comentario)}</TableCell>
                                        <TableCell onClick={e => e.stopPropagation()}>
                                            <SituacaoSelect
                                                item={comentario}
                                                showResolvido={true}
                                                onClick={e => {
                                                    e.stopPropagation()
                                                    handleOpenSituacaoModal(comentario)
                                                }}
                                            />
                                        </TableCell>
                                    </TableRow>
                                ))}
                        </TableBody>
                    </Table>
                </TableContainer>

                <Box className='list-comment-manager__pagination'>
                    <FormControl size='small'>
                        <Select
                            value={itemsPerPage}
                            onChange={e => {
                                setItemsPerPage(Number(e.target.value))
                                setPage(1)
                            }}
                            IconComponent={CustomIcon}
                            className='list-comment-manager__items-per-page'>
                            <MenuItem value={25}>Itens por página: 25</MenuItem>
                            <MenuItem value={50}>Itens por página: 50</MenuItem>
                            <MenuItem value={100}>Itens por página: 100</MenuItem>
                        </Select>
                    </FormControl>
                    <Typography variant='body2'>
                        {startItem}-{endItem} de {total} itens
                    </Typography>
                    <Typography variant='body2'>
                        {page} de {totalPages} páginas
                    </Typography>
                    <Box className='list-comment-manager__pagination-actions'>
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

            {selectedComentario && (
                <CommentDetailsModal
                    open={openDetailsModal}
                    comentario={selectedComentario}
                    onClose={handleCloseModal}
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
            <ArquivadosAvaliacoesDrawer
                open={openArquivados}
                onClose={() => setOpenArquivados(false)}
                onDesarquivado={() => refetch()}
            />
        </LocalizationProvider>
    )
}

export default ListCommentManager
