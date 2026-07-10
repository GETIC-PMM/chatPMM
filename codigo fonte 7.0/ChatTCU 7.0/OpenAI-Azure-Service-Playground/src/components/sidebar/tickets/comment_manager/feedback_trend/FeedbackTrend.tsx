import {
    Chart as ChartJS,
    CategoryScale,
    LinearScale,
    PointElement,
    LineElement,
    Tooltip,
    Legend,
    ChartData,
    ChartOptions
} from 'chart.js'
import React, { useEffect, useMemo, useRef, useState } from 'react'
import { Line } from 'react-chartjs-2'

import { Box } from '@mui/material'

import './FeedbackTrend.scss'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend)

export interface TrendSeries {
    label: string
    data: number[]
}

interface FeedbackTrendProps {
    title: string
    series: TrendSeries[]
    selectedMonth?: number
    onMonthChange?: (monthIndex: number, seriesLabel?: string) => void
}

const MONTHS = [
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

const calcularStepSize = (maxValue: number) => {
    if (maxValue <= 20) return 5
    if (maxValue <= 50) return 10
    if (maxValue <= 100) return 20
    if (maxValue <= 200) return 50
    return 100
}

const FeedbackTrend: React.FC<FeedbackTrendProps> = ({
    title,
    series,
    selectedMonth = new Date().getMonth(),
    onMonthChange
}) => {
    const chartRef = useRef<any>(null)

    const naoGosteiSeries = useMemo(
        () => series.find(s => s.label.toLowerCase().includes('não') || s.label.toLowerCase().includes('nao')),
        [series]
    )

    const gosteiSeries = useMemo(
        () =>
            series.find(
                s =>
                    s.label.toLowerCase().includes('gostei') &&
                    !s.label.toLowerCase().includes('não') &&
                    !s.label.toLowerCase().includes('nao')
            ),
        [series]
    )

    const naoGosteiData = naoGosteiSeries?.data ?? Array(12).fill(0)
    const gosteiData = gosteiSeries?.data ?? Array(12).fill(0)

    const allValues = [...naoGosteiData, ...gosteiData]
    const maxValue = Math.max(...allValues)
    const stepSize = calcularStepSize(maxValue)
    const suggestedMax = maxValue + stepSize

    const [localSelectedMonth, setLocalSelectedMonth] = useState(selectedMonth)
    const [selectedDataset, setSelectedDataset] = useState<0 | 1 | null>(null)
    const [hiddenDatasets, setHiddenDatasets] = useState<{ [key: number]: boolean }>({})

    const [hoverInfo] = useState<{
        datasetIndex: number
        index: number
    } | null>(null)

    useEffect(() => {
        if (selectedMonth !== localSelectedMonth) {
            setLocalSelectedMonth(selectedMonth)
        }
    }, [localSelectedMonth, selectedMonth])

    let activeNaoGosteiMonth: number
    if (hoverInfo?.datasetIndex === 0) {
        activeNaoGosteiMonth = hoverInfo.index
    } else if (selectedDataset === 0 || selectedDataset === null) {
        activeNaoGosteiMonth = localSelectedMonth
    } else {
        activeNaoGosteiMonth = -1
    }

    let activeGosteiMonth: number
    if (hoverInfo?.datasetIndex === 1) {
        activeGosteiMonth = hoverInfo.index
    } else if (selectedDataset === 1 || selectedDataset === null) {
        activeGosteiMonth = localSelectedMonth
    } else {
        activeGosteiMonth = -1
    }

    /** 🔴 Não Gostei */
    const naoGosteiPointRadius = naoGosteiData.map((_, i) => (i === activeNaoGosteiMonth ? 8 : 5))

    const naoGosteiPointBackground = naoGosteiData.map(() => '#ef5350')

    const naoGosteiPointBorderColor = naoGosteiData.map((_, i) => (i === activeNaoGosteiMonth ? '#ffffff' : '#ef5350'))

    const naoGosteiPointBorderWidth = naoGosteiData.map((_, i) => (i === activeNaoGosteiMonth ? 3 : 1))

    /** 🟢 Gostei */
    const gosteiPointRadius = gosteiData.map((_, i) => (i === activeGosteiMonth ? 8 : 5))

    const gosteiPointBackground = gosteiData.map(() => '#66bb6a')

    const gosteiPointBorderColor = gosteiData.map((_, i) => (i === activeGosteiMonth ? '#ffffff' : '#66bb6a'))

    const gosteiPointBorderWidth = gosteiData.map((_, i) => (i === activeGosteiMonth ? 3 : 1))

    const toggleLegend = (datasetIndex: number) => {
        setHiddenDatasets(prev => ({ ...prev, [datasetIndex]: !prev[datasetIndex] }))
    }

    const data: ChartData<'line'> = {
        labels: MONTHS,
        datasets: [
            {
                label: 'Não Gostei',
                data: naoGosteiData,
                borderColor: '#ef5350',
                backgroundColor: 'rgba(239,83,80,0.15)',
                pointRadius: naoGosteiPointRadius,
                pointBackgroundColor: naoGosteiPointBackground,
                pointBorderColor: naoGosteiPointBorderColor,
                pointBorderWidth: naoGosteiPointBorderWidth,
                tension: 0,
                order: 1,
                hidden: hiddenDatasets[0]
            },
            {
                label: 'Gostei',
                data: gosteiData,
                borderColor: '#66bb6a',
                backgroundColor: 'rgba(102,187,106,0.15)',
                pointRadius: gosteiPointRadius,
                pointBackgroundColor: gosteiPointBackground,
                pointBorderColor: gosteiPointBorderColor,
                pointBorderWidth: gosteiPointBorderWidth,
                tension: 0,
                order: 2,
                hidden: hiddenDatasets[1]
            }
        ]
    }

    /** 📐 Linha vertical dinâmica */
    const verticalLinePlugin = {
        id: 'verticalLine',
        afterDatasetsDraw(chart: any) {
            if (hoverInfo) {
                const meta = chart.getDatasetMeta(hoverInfo.datasetIndex)
                const point = meta.data[hoverInfo.index]
                if (point) {
                    const ctx = chart.ctx
                    const yBottom = chart.scales.y.bottom
                    const color = hoverInfo.datasetIndex === 0 ? '#ef5350' : '#66bb6a'

                    ctx.save()
                    ctx.setLineDash([6, 6])
                    ctx.strokeStyle = color
                    ctx.lineWidth = 1.5
                    ctx.beginPath()
                    ctx.moveTo(point.x, point.y)
                    ctx.lineTo(point.x, yBottom)
                    ctx.stroke()
                    ctx.restore()
                }
            }

            if (selectedDataset !== null) {
                const meta = chart.getDatasetMeta(selectedDataset)
                const point = meta.data[localSelectedMonth]
                if (point) {
                    const ctx = chart.ctx
                    const yBottom = chart.scales.y.bottom
                    const color = selectedDataset === 0 ? '#ef5350' : '#66bb6a'

                    ctx.save()
                    ctx.setLineDash([5, 5])
                    ctx.strokeStyle = color
                    ctx.lineWidth = 2
                    ctx.globalAlpha = 0.7
                    ctx.beginPath()
                    ctx.moveTo(point.x, chart.scales.y.top)
                    ctx.lineTo(point.x, yBottom)
                    ctx.stroke()
                    ctx.restore()
                }
            }
        }
    }

    const handleHover = (event: any, elements: any[]) => {
        const canvas = event?.native?.target

        if (!canvas) return

        if (elements.length) {
            canvas.style.cursor = 'pointer'
        } else {
            canvas.style.cursor = 'default'
        }
    }

    const handleClick = (_: any, elements: any[]) => {
        if (!elements.length) return

        const { datasetIndex, index } = elements[0]
        const clickedSeriesLabel = data.datasets[datasetIndex].label

        setLocalSelectedMonth(index)
        setSelectedDataset(datasetIndex as 0 | 1)

        onMonthChange?.(index, clickedSeriesLabel)
    }

    const options: ChartOptions<'line'> = {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        interaction: {
            mode: 'nearest',
            intersect: true
        },
        onHover: handleHover,
        onClick: handleClick,
        plugins: {
            legend: {
                display: false
            },
            tooltip: {
                enabled: true,
                position: 'nearest',
                displayColors: false,
                animation: {
                    duration: 0
                },
                callbacks: {
                    title: items => {
                        const monthIndex = items?.[0]?.dataIndex
                        return typeof monthIndex === 'number' ? MONTHS[monthIndex] : ''
                    },
                    label: context => `${context.dataset.label}: ${context.parsed.y}`
                }
            }
        },
        scales: {
            x: { grid: { display: false } },
            y: {
                beginAtZero: true,
                suggestedMax,
                ticks: { stepSize },
                grid: { color: '#f0f0f0' },
                border: { display: false }
            }
        }
    }

    return (
        <Box className='feedback-trend__container'>
            <Box className='feedback-trend__header'>
                <Box className='feedback-trend__title'>{title}</Box>
            </Box>

            <Box
                style={{
                    display: 'flex',
                    justifyContent: 'center',
                    gap: '24px',
                    marginBottom: '16px'
                }}>
                <Box
                    onClick={() => toggleLegend(1)}
                    style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        cursor: 'pointer',
                        opacity: hiddenDatasets[1] ? 0.5 : 1
                    }}>
                    <Box
                        style={{
                            width: '14px',
                            height: '14px',
                            backgroundColor: hiddenDatasets[1] ? '#BDBDBD' : '#66bb6a',
                            borderRadius: '2px'
                        }}
                    />
                    <span style={{ fontSize: '14px', color: '#49494b' }}>Gostei</span>
                </Box>
                <Box
                    onClick={() => toggleLegend(0)}
                    style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        cursor: 'pointer',
                        opacity: hiddenDatasets[0] ? 0.5 : 1
                    }}>
                    <Box
                        style={{
                            width: '14px',
                            height: '14px',
                            backgroundColor: hiddenDatasets[0] ? '#BDBDBD' : '#ef5350',
                            borderRadius: '2px'
                        }}
                    />
                    <span style={{ fontSize: '14px', color: '#49494b' }}>Não gostei</span>
                </Box>
            </Box>

            <Box className='feedback-trend__chart-wrapper'>
                <Line
                    ref={chartRef}
                    data={data}
                    options={options}
                    plugins={[verticalLinePlugin]}
                />
            </Box>

            <Box className='feedback-trend__footer'>
                {selectedDataset === 0 && (
                    <Box>
                        <strong>{MONTHS[localSelectedMonth]}</strong>:{' '}
                        <span className='feedback-trend__value feedback-trend__value--dislike'>
                            {naoGosteiData[localSelectedMonth]}
                        </span>
                    </Box>
                )}
                {selectedDataset === 1 && (
                    <Box>
                        <strong>{MONTHS[localSelectedMonth]}</strong>:{' '}
                        <span className='feedback-trend__value feedback-trend__value--like'>
                            {gosteiData[localSelectedMonth]}
                        </span>
                    </Box>
                )}
                {selectedDataset === null && (
                    <Box className='feedback-trend__footer-placeholder'>
                        Clique em um ponto do gráfico para ver detalhes
                    </Box>
                )}
            </Box>
        </Box>
    )
}

export default FeedbackTrend
