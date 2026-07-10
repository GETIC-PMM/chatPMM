import React, { useMemo, useState } from 'react'
import CommentList, { CommentItem } from 'src/components/sidebar/tickets/comment_manager/comment_list/CommentList'
import CountLikes from 'src/components/sidebar/tickets/comment_manager/count_likes/CountLikes'
import FeedbackTrend from 'src/components/sidebar/tickets/comment_manager/feedback_trend/FeedbackTrend'
import ListCommentManager from 'src/components/sidebar/tickets/comment_manager/list_comment_manager/ListCommentManager'
import ReasonRating from 'src/components/sidebar/tickets/comment_manager/reason_rating/ReasonRating'
import YearSelector from 'src/components/sidebar/tickets/comment_manager/search_and_year_input/YearSelector'
import { useAvaliacoesGraficosBarra, useAvaliacoesGraficosMensal, useTodosComentarios } from 'src/hooks/useAvaliacoes'

import { Box, Drawer } from '@mui/material'

import './commentManager.scss'

const MONTHS_FULL = [
    'Janeiro',
    'Fevereiro',
    'Março',
    'Abril',
    'Maio',
    'Junho',
    'Julho',
    'Agosto',
    'Setembro',
    'Outubro',
    'Novembro',
    'Dezembro'
]

const CommentManager: React.FC = () => {
    const [openGestaoDrawer, setOpenGestaoDrawer] = useState(false)
    const [currentYear, setCurrent] = useState(new Date().getFullYear())
    const [currentYearGostei, setCurrentYearGostei] = useState(new Date().getFullYear())
    const [currentYearNaoGostei, setCurrentYearNaoGostei] = useState(new Date().getFullYear())
    const [selectedMonth, setSelectedMonth] = useState(new Date().getMonth())
    const [selectedReaction, setSelectedReaction] = useState<'LIKED' | 'DISLIKED' | null>(null)

    const avaliacoesMensal = useAvaliacoesGraficosMensal(currentYear)
    const dadosGraficoBarraLike = useAvaliacoesGraficosBarra(currentYearGostei, selectedMonth + 1, 'LIKED')
    const dadosGraficoBarraDislike = useAvaliacoesGraficosBarra(currentYearNaoGostei, selectedMonth + 1, 'DISLIKED')

    const feedbackTrendSeries = [
        {
            label: 'Não Gostei',
            borderColor: '#d84141',
            pointColor: '#d84141',
            data: avaliacoesMensal.meses.map(m => m.nao_gostei)
        },
        {
            label: 'Gostei',
            borderColor: '#5bb58f',
            pointColor: '#5bb58f',
            data: avaliacoesMensal.meses.map(m => m.gostei)
        }
    ]

    const dataInicio = `${currentYearGostei}-${String(selectedMonth + 1).padStart(2, '0')}-01`

    const ultimoDia = new Date(currentYearGostei, selectedMonth + 1, 0).getDate()

    const dataFim = `${currentYearGostei}-${String(selectedMonth + 1).padStart(2, '0')}-${ultimoDia}`

    const { comentarios: comentariosDoMes, isLoading: isLoadingComentarios } = useTodosComentarios({
        data_inicio: dataInicio,
        data_fim: dataFim,
        tipo: selectedReaction ?? undefined,
        pagina: 1,
        por_pagina: 7,
        ordenar_por: 'data',
        ordem: 'desc'
    })

    const commentsForList = useMemo<CommentItem[]>(() => {
        return comentariosDoMes
            .map(comentario => ({
                id: String(comentario.id),
                name: comentario.usuario ?? 'Usuário desconhecido',
                date: new Date(comentario.data).toLocaleDateString('pt-BR'),
                comment: comentario.comentarios ?? 'Sem comentário',
                liked: comentario.avaliacao === 'Gostei',
                avatar: ''
            }))
            .slice(0, 7)
    }, [comentariosDoMes])

    const handleMonthChange = (monthIndex: number, seriesLabel?: string) => {
        setSelectedMonth(monthIndex)

        if (seriesLabel === 'Gostei') {
            setSelectedReaction('LIKED')
        } else if (seriesLabel === 'Não Gostei') {
            setSelectedReaction('DISLIKED')
        } else {
            setSelectedReaction(null)
        }
    }

    const getCommentListTitle = () => {
        if (selectedReaction === 'LIKED') return 'Gostei'
        if (selectedReaction === 'DISLIKED') return 'Não Gostei'
        return 'Tendência mensal'
    }

    const mapMotivosToReasons = (motivosObj, cores) =>
        Object.values(motivosObj ?? {}).map((item: any, idx) => ({
            label: item.descricao,
            value: item.count,
            color: cores[idx % cores.length]
        }))

    const motivosGostei = mapMotivosToReasons(dadosGraficoBarraLike.motivos_liked, [
        '#4a7ca5',
        '#f5d28e',
        '#d59aae',
        '#a8a3cf',
        '#75b5a2'
    ])

    const motivosNaoGostei = mapMotivosToReasons(dadosGraficoBarraDislike.motivos_disliked, [
        '#90b4ce',
        '#f9a03f',
        '#df544f',
        '#7ab8a6',
        '#8d6e63'
    ])

    return (
        <Box className='comment-manager'>
            <Box className='comment-manager__stats'>
                <CountLikes
                    likes={avaliacoesMensal.totalGostei ?? 0}
                    dislikes={avaliacoesMensal.totalNaoGostei ?? 0}
                />
            </Box>

            <Box className='comment-manager__top-row'>
                <YearSelector
                    initialYear={currentYear}
                    onYearChange={ano => {
                        setCurrent(ano)
                        setCurrentYearGostei(ano)
                        setCurrentYearNaoGostei(ano)
                    }}
                />
            </Box>

            <Box className='comment-manager__main-layout'>
                <Box className='comment-manager__left-column'>
                    <Box className='comment-manager__chart-item'>
                        <FeedbackTrend
                            title={`Tendência mensal de Feedback - ${currentYear}`}
                            series={feedbackTrendSeries}
                            selectedMonth={selectedMonth}
                            onMonthChange={handleMonthChange}
                        />
                    </Box>

                    <Box className='comment-manager__charts-bottom'>
                        <Box className='comment-manager__chart-item'>
                            <ReasonRating
                                title={`Motivos : Gostei - ${currentYearGostei}`}
                                reasons={motivosGostei}
                                currentYear={currentYearGostei}
                                setCurrentYear={setCurrentYearGostei}
                            />
                        </Box>
                        <Box className='comment-manager__chart-item'>
                            <ReasonRating
                                title={`Motivos : Não Gostei - ${currentYearNaoGostei}`}
                                reasons={motivosNaoGostei}
                                currentYear={currentYearNaoGostei}
                                setCurrentYear={setCurrentYearNaoGostei}
                            />
                        </Box>
                    </Box>
                </Box>

                <Box className='comment-manager__right-column'>
                    <Box className='comment-manager__chart-item comment-manager__chart-item--full-height'>
                        <CommentList
                            title={getCommentListTitle()}
                            monthLabel={MONTHS_FULL[selectedMonth]}
                            year={currentYear}
                            comments={commentsForList}
                            isLoading={isLoadingComentarios}
                            setOpenGestaoDrawer={setOpenGestaoDrawer}
                        />
                    </Box>
                </Box>
            </Box>

            <Drawer
                anchor='right'
                open={openGestaoDrawer}
                onClose={() => setOpenGestaoDrawer(false)}
                sx={{
                    '& .MuiDrawer-paper': {
                        width: '90%',
                        maxWidth: '90%'
                    }
                }}>
                <ListCommentManager onClose={() => setOpenGestaoDrawer(false)} />
            </Drawer>
        </Box>
    )
}

export default CommentManager
