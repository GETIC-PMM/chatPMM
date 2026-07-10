import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend } from 'chart.js'
import React, { useState, useEffect } from 'react'
import { Bar } from 'react-chartjs-2'
import SimpleLoading from 'src/components/simple-loading/SimpleLoading'
import { useGraficoMensalSolicitacoes } from 'src/hooks/useSolicitacoesDashboard'

import Box from '@mui/material/Box'

import './TipoBarChart.scss'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

interface TipoBarChartProps {
    startYear?: number
    selectedYear?: number
}

const TipoBarChart: React.FC<TipoBarChartProps> = ({ selectedYear: externalSelectedYear }) => {
    const currentYear = new Date().getFullYear()
    const [internalSelectedYear, setInternalSelectedYear] = useState(externalSelectedYear ?? currentYear)

    useEffect(() => {
        if (externalSelectedYear !== undefined) {
            setInternalSelectedYear(externalSelectedYear)
        }
    }, [externalSelectedYear])

    const selectedYear = internalSelectedYear

    const { graficoData, isLoading, error } = useGraficoMensalSolicitacoes(selectedYear)

    if (isLoading) {
        return (
            <Box className='tipo-bar__container tipo-bar__loading'>
                <SimpleLoading />
            </Box>
        )
    }

    if (error || !graficoData) {
        return (
            <Box className='tipo-bar__container tipo-bar__error'>
                <p>Erro ao carregar dados do gráfico</p>
            </Box>
        )
    }

    // Somar todos os valores do ano selecionado
    const totalProblemas = (graficoData.dados_por_tipo.problema ?? []).reduce((a: number, b: number) => a + b, 0)
    const totalRecursos = (graficoData.dados_por_tipo.recurso ?? []).reduce((a: number, b: number) => a + b, 0)
    const totalElogios = (graficoData.dados_por_tipo.elogio ?? []).reduce((a: number, b: number) => a + b, 0)

    const reasons = [
        {
            label: 'Relatos de problemas',
            value: totalProblemas,
            color: '#ef5350'
        },
        {
            label: 'Sugestão de recursos',
            value: totalRecursos,
            color: '#42a5f5'
        },
        {
            label: 'Elogios recebidos',
            value: totalElogios,
            color: '#66bb6a'
        }
    ]

    const data = {
        labels: reasons.map(r => r.label),
        datasets: [
            {
                label: 'Quantidade',
                data: reasons.map(r => r.value),
                backgroundColor: reasons.map(r => r.color),
                borderRadius: 6,
                barThickness: 80
            }
        ]
    }

    const maxValue = Math.max(...reasons.map(r => r.value), 10)

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            tooltip: {
                backgroundColor: '#fff',
                titleColor: '#333',
                bodyColor: '#666',
                borderColor: '#ddd',
                borderWidth: 1,
                displayColors: false,
                callbacks: {
                    label: (context: any) => `Total: ${context.formattedValue}`
                }
            }
        },
        scales: {
            x: {
                grid: { display: false },
                ticks: {
                    font: { size: 11 },
                    color: '#666'
                }
            },
            y: {
                beginAtZero: true,
                max: Math.ceil(maxValue * 1.2),
                border: { display: false },
                grid: { color: '#f0f0f0' },
                ticks: {
                    stepSize: Math.ceil(maxValue / 4),
                    font: { size: 11 },
                    color: '#999',
                    padding: 8
                }
            }
        }
    }

    return (
        <Box className='tipo-bar__container'>
            <Box className='tipo-bar__header'>
                <h2>Tipo - {selectedYear}</h2>
            </Box>

            <Box className='tipo-bar__legend'>
                {reasons.map(item => (
                    <Box
                        key={item.label}
                        className='tipo-bar__legend-item'>
                        <span
                            className='tipo-bar__legend-dot'
                            style={{ backgroundColor: item.color }}
                        />
                        {item.label}
                    </Box>
                ))}
            </Box>

            <Box className='tipo-bar__chart'>
                <Bar
                    data={data}
                    options={options}
                />
            </Box>

            <Box className='tipo-bar__values'>
                {reasons.map(item => (
                    <span key={item.label}>{item.value}</span>
                ))}
            </Box>
        </Box>
    )
}

export default TipoBarChart
