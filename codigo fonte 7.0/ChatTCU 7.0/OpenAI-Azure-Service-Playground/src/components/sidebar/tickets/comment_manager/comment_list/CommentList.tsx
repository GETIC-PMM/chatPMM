import React from 'react'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { ButtonUnio } from 'src/design-system'

import Avatar from '@mui/material/Avatar'
import Box from '@mui/material/Box'
import Tooltip from '@mui/material/Tooltip'

import './CommentList.scss'

export interface CommentItem {
    id: string
    name: string
    date: string
    comment?: string
    avatar?: string
    liked: boolean
}

interface CommentListProps {
    title: string
    monthLabel: string
    year: number
    comments: CommentItem[]
    setOpenGestaoDrawer: React.Dispatch<React.SetStateAction<boolean>>
    isLoading?: boolean
}

const CommentList: React.FC<CommentListProps> = ({
    title,
    monthLabel,
    year,
    comments,
    setOpenGestaoDrawer,
    isLoading = false
}) => {
    const handleOpenGestao = () => {
        setOpenGestaoDrawer(true)
    }

    const getInitials = (name: string): string => {
        const names = name.trim().split(' ')
        if (names.length === 1) {
            return names[0].substring(0, 2).toUpperCase()
        }
        return (names[0][0] + names[names.length - 1][0]).toUpperCase()
    }

    const renderListContent = () => {
        if (isLoading) {
            return (
                <Box className='comment-list__loading'>
                    <SimpleLoading />
                </Box>
            )
        }
        if (comments.length === 0) {
            return <Box className='comment-list__empty'>Nenhum comentário encontrado para este mês</Box>
        }
        return comments.map(item => (
            <Box
                key={item.id}
                className='comment-list__item'>
                <Tooltip title={item.name}>
                    <Avatar
                        alt={item.name}
                        src={item.avatar ? `data:image/png;base64,${item.avatar}` : undefined}
                        className='comment-list__avatar'>
                        {!item.avatar ? getInitials(item.name) : null}
                    </Avatar>
                </Tooltip>

                <Box className='comment-list__content'>
                    <span className='comment-list__name'>{item.name}</span>
                    <span className='comment-list__date'>{item.date}</span>
                    <p className='comment-list__text'>&quot;{item.comment ?? 'Sem comentário'}&quot;</p>
                </Box>

                <Box className='comment-list__status'>
                    {item.liked ? (
                        <span className='comment-list__status-icon comment-list__status-icon--success icon-thumbs-up' />
                    ) : (
                        <span className='comment-list__status-icon comment-list__status-icon--error icon-thumbs-down' />
                    )}
                </Box>
            </Box>
        ))
    }

    return (
        <Box className='comment-list__container'>
            <h3 className='comment-list__title'>
                {title} - {monthLabel} - {year}
            </h3>
            <p className='comment-list__subtitle'>Comentários recentes</p>

            <Box className='comment-list__scroll'>{renderListContent()}</Box>
            <ButtonUnio
                variant='contained'
                className='comment-list__button'
                endIcon={<i className='icon-chevron-right' />}
                onClick={handleOpenGestao}>
                Ver todos os comentários
            </ButtonUnio>
        </Box>
    )
}

export default CommentList
