import {
    Box,
    IconButton,
    Paper,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Typography
} from '@mui/material'
import React from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { ButtonUnio } from 'src/design-system'
import GenericDrawer from 'src/components/GenericDrawer/GenericDrawer'
import ExportButton from '../ExportButton'
import './ArquivadosDrawerGeneric.scss'

export interface ArquivadosDrawerColumn {
    label: string
    render: (item: any) => React.ReactNode
    className?: string
}

interface ArquivadosDrawerGenericProps {
    open: boolean
    onClose: () => void
    title: string
    items: any[]
    total: number
    isLoading: boolean
    columns: ArquivadosDrawerColumn[]
    getItemId: (item: any) => string
    desarquivando: string | null
    onDesarquivar: (item: any) => void
    onExport: (format?: any) => void | Promise<void>
    page: number
    onPageChange: (page: number) => void
    itemsPerPage: number
}

const ArquivadosDrawerGeneric: React.FC<ArquivadosDrawerGenericProps> = ({
    open,
    onClose,
    title,
    items,
    total,
    isLoading,
    columns,
    getItemId,
    desarquivando,
    onDesarquivar,
    onExport,
    page,
    onPageChange,
    itemsPerPage
}) => {
    const totalPages = Math.ceil(total / itemsPerPage)
    const startItem = (page - 1) * itemsPerPage + 1
    const endItem = Math.min(page * itemsPerPage, total)
    const colSpan = columns.length + 1

    return (
        <GenericDrawer
            open={open}
            onClose={onClose}
            title=''
            width='90vw'
            className='arquivados-drawer'>
            <>
                <Box className='arquivados-drawer__header'>
                    <Typography variant='h5'>{title}</Typography>
                    <IconButton
                        onClick={onClose}
                        size='small'>
                        <i className='icon-x' />
                    </IconButton>
                </Box>

                <Box className='arquivados-drawer__content'>
                    <Box className='arquivados-drawer__toolbar'>
                        <Typography
                            variant='body2'
                            className='arquivados-drawer__counter'>
                            {total} {total === 1 ? 'item arquivado' : 'itens arquivados'}
                        </Typography>
                        <ExportButton
                            count={total}
                            disabled={total === 0}
                            onExport={onExport}
                        />
                    </Box>

                    <TableContainer
                        component={Paper}
                        className='arquivados-drawer__table'>
                        <Table>
                            <TableHead>
                                <TableRow>
                                    {columns.map(col => (
                                        <TableCell key={col.label}>{col.label}</TableCell>
                                    ))}
                                    <TableCell>Ações</TableCell>
                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {isLoading && (
                                    <TableRow>
                                        <TableCell
                                            colSpan={colSpan}
                                            align='center'>
                                            <SimpleLoading />
                                            <div>Carregando arquivados...</div>
                                        </TableCell>
                                    </TableRow>
                                )}
                                {!isLoading && items.length === 0 && (
                                    <TableRow>
                                        <TableCell
                                            colSpan={colSpan}
                                            align='center'>
                                            Nenhum item arquivado
                                        </TableCell>
                                    </TableRow>
                                )}
                                {!isLoading &&
                                    items.length > 0 &&
                                    items.map(item => {
                                        const id = getItemId(item)
                                        return (
                                            <TableRow
                                                key={id}
                                                hover>
                                                {columns.map(col => (
                                                    <TableCell
                                                        key={col.label}
                                                        className={col.className}>
                                                        {col.render(item)}
                                                    </TableCell>
                                                ))}
                                                <TableCell>
                                                    <ButtonUnio
                                                        variant='outlined'
                                                        size='small'
                                                        disabled={desarquivando === id}
                                                        onClick={() => onDesarquivar(item)}>
                                                        {desarquivando === id ? 'Desarquivando...' : 'Desarquivar'}
                                                    </ButtonUnio>
                                                </TableCell>
                                            </TableRow>
                                        )
                                    })}
                            </TableBody>
                        </Table>
                    </TableContainer>

                    <Box className='arquivados-drawer__pagination'>
                        <Typography variant='body2'>
                            {startItem}-{endItem} de {total} itens
                        </Typography>
                        <Typography variant='body2'>
                            {page} de {totalPages} páginas
                        </Typography>
                        <Box className='arquivados-drawer__pagination-actions'>
                            <IconButton
                                size='small'
                                disabled={page === 1}
                                onClick={() => onPageChange(1)}>
                                <i className='icon-chevrons-left' />
                            </IconButton>
                            <IconButton
                                size='small'
                                disabled={page === 1}
                                onClick={() => onPageChange(page - 1)}>
                                <i className='icon-chevron-left' />
                            </IconButton>
                            <IconButton
                                size='small'
                                disabled={page === totalPages || totalPages === 0}
                                onClick={() => onPageChange(page + 1)}>
                                <i className='icon-chevron-right' />
                            </IconButton>
                            <IconButton
                                size='small'
                                disabled={page === totalPages || totalPages === 0}
                                onClick={() => onPageChange(totalPages)}>
                                <i className='icon-chevrons-right' />
                            </IconButton>
                        </Box>
                    </Box>
                </Box>
            </>
        </GenericDrawer>
    )
}

export default ArquivadosDrawerGeneric
