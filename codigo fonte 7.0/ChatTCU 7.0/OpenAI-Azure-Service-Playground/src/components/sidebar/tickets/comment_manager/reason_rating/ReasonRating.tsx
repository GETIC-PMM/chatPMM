import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend } from 'chart.js'
import React, { useEffect } from 'react'
import { Bar } from 'react-chartjs-2'

import { Box } from '@mui/material'

import './ReasonRating.scss'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

// Componente customizado para o ícone do select
const CustomIcon = ({ open, ...props }: any) => {
    return (
        <span
            {...props}
            className={`${props.className} ${open ? 'icon-chevron-up' : 'icon-chevron-down'}`}
        />
    )
}

const generateYears = (startYear: number, endYear: number): number[] => {
    const years: number[] = []
    // Gera anos em ordem decrescente para ter os mais recentes no topo
    for (let year = endYear; year >= startYear; year--) {
        years.push(year)
    }
    return years
}

// Define o ano atual e o ano final para a lista
const CURRENT_YEAR = new Date().getFullYear()

const YEARS_LIST = generateYears(2023, CURRENT_YEAR)

export interface ReasonItem {
    label: string
    value: number
    color: string
}

interface ReasonRatingProps {
    title: string
    reasons: ReasonItem[]
    currentYear?: number
    setCurrentYear?: React.Dispatch<React.SetStateAction<number>>
}

const ReasonRating: React.FC<ReasonRatingProps> = ({ title, reasons, currentYear, setCurrentYear }) => {
    useEffect(() => {
        // Só chama setCurrentYear se a função existir e o valor for diferente
        if (setCurrentYear && typeof currentYear === 'number') {
            setCurrentYear(currentYear)
        }
    }, [currentYear, setCurrentYear])

    const data = {
        labels: reasons.map(r => r.label),
        datasets: [
            {
                label: 'Quantidade',
                data: reasons.map(r => r.value),
                backgroundColor: reasons.map(r => r.color),
                borderRadius: 6,
                barThickness: 60
            }
        ]
    }

    // Calcula o valor máximo dos dados
    const maxValue = Math.max(...reasons.map(r => r.value), 0)
    // Função para determinar o stepSize dinâmico
    const calcularStepSize = (max: number) => {
        if (max <= 20) return 5
        if (max <= 50) return 10
        if (max <= 100) return 20
        if (max <= 200) return 50
        return 100
    }
    const stepSize = calcularStepSize(maxValue)
    // suggestedMax arredondado para cima para múltiplo de stepSize
    const suggestedMax = Math.ceil((maxValue + stepSize) / stepSize) * stepSize

    const options = {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
            y: {
                beginAtZero: true,
                ticks: { stepSize },
                suggestedMax
            }
        }
    }

    return (
        <Box className='reason-rating__container'>
            <Box className='reason-rating__header'>
                <h2>{title}</h2>
            </Box>
            <Box className='reason-rating__legend'>
                {reasons.map(item => (
                    <Box
                        key={item.label}
                        className='reason-rating__legend-item'>
                        <span
                            className='reason-rating__legend-dot'
                            style={{ backgroundColor: item.color }}
                        />
                        {item.label}
                    </Box>
                ))}
            </Box>

            <Box className='reason-rating__chart'>
                <Bar
                    data={data}
                    options={options}
                />
            </Box>

            <Box className='reason-rating__values'>
                {reasons.map(item => (
                    <span key={item.label}>{item.value}</span>
                ))}
            </Box>
        </Box>
    )
}

export default ReasonRating
