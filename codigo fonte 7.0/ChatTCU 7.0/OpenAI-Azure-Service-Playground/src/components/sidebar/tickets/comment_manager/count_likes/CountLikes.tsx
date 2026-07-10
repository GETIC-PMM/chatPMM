import React from 'react'
import { FaThumbsUp, FaThumbsDown } from 'react-icons/fa'

import { Box } from '@mui/material'

import './CountLikes.scss'

interface CountLikesProps {
    likes: number
    dislikes: number
}

const CountLikes: React.FC<CountLikesProps> = ({ likes, dislikes }) => {
    return (
        <Box className='count-likes__container'>
            <Box className='count-likes__card count-likes__card--like'>
                <Box className='count-likes__icon-wrapper'>
                    <FaThumbsUp />
                </Box>
                <p className='count-likes__title'>Total de Gostei</p>
                <p className='count-likes__value'>{likes}</p>
            </Box>

            <Box className='count-likes__card count-likes__card--dislike'>
                <Box className='count-likes__icon-wrapper'>
                    <FaThumbsDown />
                </Box>
                <p className='count-likes__title'>Total de Não Gostei</p>
                <p className='count-likes__value'>{dislikes}</p>
            </Box>
        </Box>
    )
}

export default CountLikes
