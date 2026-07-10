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
import React, { useState, useEffect } from 'react'
import { Line } from 'react-chartjs-2'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { useGraficoMensalSolicitacoes } from 'src/hooks/useSolicitacoesDashboard'

import Box from '@mui/material/Box'

import './VolumeMonthlyChart.scss'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend)

interface VolumeMonthlyChartProps {
    startYear?: number
    selectedYear?: number
}

const DATASET_COLORS = ['#ef5350', '#42a5f5', '#66bb6a']
const DATASET_LABELS = ['Problemas', 'Sugestões', 'Elogios']
const VALUE_CLASSES = ['problema', 'sugestao', 'elogio']

const VolumeMonthlyChart: React.FC<VolumeMonthlyChartProps> = ({ selectedYear: externalSelectedYear }) => {
    const currentYear = new Date().getFullYear()
    const [internalSelectedYear, setInternalSelectedYear] = useState(externalSelectedYear || currentYear)
    const [selectedMonth, setSelectedMonth] = useState<number | null>(null)
    const [selectedDataset, setSelectedDataset] = useState<number | null>(null)
    const [hiddenDatasets, setHiddenDatasets] = useState<{ [key: number]: boolean }>({})

    useEffect(() => {
        if (externalSelectedYear !== undefined) {
            setInternalSelectedYear(externalSelectedYear)
        }
    }, [externalSelectedYear])

    const { graficoData, isLoading, error } = useGraficoMensalSolicitacoes(internalSelectedYear)

    if (isLoading) {
        return (
            <Box className='volume-monthly__container volume-monthly__loading'>
                <SimpleLoading />
            </Box>
        )
    }

    if (error || !graficoData) {
        return (
            <Box className='volume-monthly__container volume-monthly__error'>
                <p>Erro ao carregar dados do gráfico</p>
            </Box>
        )
    }

    const { meses, dados_por_tipo } = graficoData

    const seriesData = [dados_por_tipo.problema ?? [], dados_por_tipo.recurso ?? [], dados_por_tipo.elogio ?? []]

    const makePointArrays = (dataArr: number[], datasetIdx: number) => {
        const color = DATASET_COLORS[datasetIdx]
        const isActiveDataset = selectedDataset === datasetIdx || selectedDataset === null

        return {
            pointRadius: dataArr.map((_, i) => (i === selectedMonth && isActiveDataset ? 8 : 5)),
            pointBackgroundColor: dataArr.map(() => color),
            pointBorderColor: dataArr.map((_, i) => (i === selectedMonth && isActiveDataset ? '#ffffff' : color)),
            pointBorderWidth: dataArr.map((_, i) => (i === selectedMonth && isActiveDataset ? 3 : 1))
        }
    }

    const datasets = seriesData.map((dataArr, idx) => ({
        label: DATASET_LABELS[idx],
        data: dataArr,
        borderColor: DATASET_COLORS[idx],
        backgroundColor: `${DATASET_COLORS[idx]}26`,
        ...makePointArrays(dataArr, idx),
        pointHoverRadius: 8,
        borderWidth: 2,
        tension: 0,
        fill: false,
        order: idx + 1,
        hidden: hiddenDatasets[idx]
    }))

    const data: ChartData<'line'> = { labels: meses, datasets }

    const verticalLinePlugin = {
        id: 'verticalLine',
        afterDatasetsDraw(chart: any) {
            if (selectedDataset === null || selectedMonth === null) return

            const meta = chart.getDatasetMeta(selectedDataset)
            const point = meta?.data[selectedMonth]
            if (!point) return

            const ctx = chart.ctx
            const color = DATASET_COLORS[selectedDataset]

            ctx.save()
            ctx.setLineDash([5, 5])
            ctx.strokeStyle = color
            ctx.lineWidth = 2
            ctx.globalAlpha = 0.7
            ctx.beginPath()
            ctx.moveTo(point.x, chart.scales.y.top)
            ctx.lineTo(point.x, chart.scales.y.bottom)
            ctx.stroke()
            ctx.restore()
        }
    }

    const handleClick = (_: any, elements: any[]) => {
        if (!elements.length) return
        const { datasetIndex, index } = elements[0]
        setSelectedMonth(index)
        setSelectedDataset(datasetIndex)
    }

    const handleHover = (event: any, elements: any[]) => {
        const canvas = event?.native?.target
        if (canvas) canvas.style.cursor = elements.length ? 'pointer' : 'default'
    }

    const toggleLegend = (idx: number) => {
        setHiddenDatasets(prev => ({ ...prev, [idx]: !prev[idx] }))
    }

    const allValues = seriesData.flat()
    const maxValue = Math.max(...allValues, 0)
    const suggestedMax = maxValue + 10

    const options: ChartOptions<'line'> = {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        interaction: { mode: 'nearest', intersect: true },
        onHover: handleHover,
        onClick: handleClick,
        plugins: {
            legend: { display: false },
            tooltip: {
                enabled: true,
                displayColors: false,
                animation: { duration: 0 },
                callbacks: {
                    title: items => {
                        const idx = items?.[0]?.dataIndex
                        return typeof idx === 'number' ? meses[idx] ?? '' : ''
                    },
                    label: context => `${context.dataset.label}: ${context.parsed.y}`
                }
            }
        },
        scales: {
            x: {
                grid: { display: false },
                ticks: { font: { size: 12 }, color: '#999' }
            },
            y: {
                beginAtZero: true,
                suggestedMax,
                border: { display: false },
                grid: { color: '#f0f0f0' },
                ticks: { font: { size: 12 }, color: '#999', padding: 10 }
            }
        }
    }

    const selectedValue =
        selectedDataset !== null && selectedMonth !== null ? seriesData[selectedDataset][selectedMonth] : null

    return (
        <Box className='volume-monthly__container'>
            <Box className='volume-monthly__header'>
                <h2 className='volume-monthly__title'>Volume mensal por tipo - {internalSelectedYear}</h2>
            </Box>

            <Box className='volume-monthly__legend'>
                {DATASET_LABELS.map((label, idx) => (
                    <Box
                        key={label}
                        className='volume-monthly__legend-item'
                        onClick={() => toggleLegend(idx)}
                        style={{ cursor: 'pointer', opacity: hiddenDatasets[idx] ? 0.5 : 1 }}>
                        <span
                            className='volume-monthly__legend-color'
                            style={{ backgroundColor: hiddenDatasets[idx] ? '#BDBDBD' : DATASET_COLORS[idx] }}
                        />
                        <span>{label}</span>
                    </Box>
                ))}
            </Box>

            <Box className='volume-monthly__chart-wrapper'>
                <Line
                    data={data}
                    options={options}
                    plugins={[verticalLinePlugin]}
                />
            </Box>

            <Box className='volume-monthly__footer'>
                {selectedDataset !== null && selectedMonth !== null ? (
                    <Box>
                        <strong>{meses[selectedMonth]}</strong>
                        {': '}
                        <span
                            className={`volume-monthly__value volume-monthly__value--${VALUE_CLASSES[selectedDataset]}`}>
                            {selectedValue}
                        </span>
                    </Box>
                ) : (
                    <Box className='volume-monthly__footer-placeholder'>
                        Clique em um ponto do gráfico para ver detalhes
                    </Box>
                )}
            </Box>
        </Box>
    )
}

export default VolumeMonthlyChart
