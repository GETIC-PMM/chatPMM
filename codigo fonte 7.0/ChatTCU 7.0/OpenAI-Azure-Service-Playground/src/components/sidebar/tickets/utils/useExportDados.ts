import dayjs from 'dayjs'
import { useAlert } from 'src/context/AlertContext'
import { ExportFormat, ExportColumn, gerarCSV, gerarXLSX, gerarDOCX, gerarPDF } from './exportGenerators'
import { useUserInfo, IUserInfo } from 'src/hooks/useUserInfo'

interface UseExportDadosParams<T, F> {
    filtros: F
    total: number
    count: number
    dadosCarregados: T[]
    fetchAll: (filtros: F & { por_pagina: number; pagina: number }) => Promise<{ items: T[]; total: number }>
    fetchExportAll?: () => Promise<{ items: T[] }>
    getColumns: () => ExportColumn<T>[]
    filenamePrefix: string
    title: string
}

export function useExportDados<T, F extends Record<string, any>>({
    filtros,
    total,
    count,
    dadosCarregados,
    fetchAll,
    fetchExportAll,
    getColumns,
    filenamePrefix,
    title
}: UseExportDadosParams<T, F>) {
    const { handleAlert } = useAlert()
    const profile = useUserInfo() as IUserInfo

    const handleExport = async (format: ExportFormat) => {
        handleAlert('info', 'Gerando arquivo para exportação...', 0, true)
        try {
            let dados: T[]

            if (count === total) {
                if (fetchExportAll) {
                    // endpoint dedicado — 1 request, sem paginação
                    const resposta = await fetchExportAll()
                    dados = resposta.items.filter(Boolean)
                } else {
                    // Fallback: paginação manual
                    const POR_PAGINA = 100
                    const filtrosLimpos = Object.fromEntries(
                        Object.entries(filtros).filter(([_, v]) => v !== undefined && v !== '')
                    ) as F

                    const primeiraResposta = await fetchAll({
                        ...filtrosLimpos,
                        por_pagina: POR_PAGINA,
                        pagina: 1
                    })

                    const totalReal = primeiraResposta.total
                    const totalPaginas = Math.ceil(totalReal / POR_PAGINA)

                    const demaisRespostas =
                        totalPaginas > 1
                            ? await Promise.all(
                                  Array.from({ length: totalPaginas - 1 }, (_, i) =>
                                      fetchAll({
                                          ...filtrosLimpos,
                                          por_pagina: POR_PAGINA,
                                          pagina: i + 2
                                      })
                                  )
                              )
                            : []

                    dados = [primeiraResposta, ...demaisRespostas].flatMap(r => r.items).filter(Boolean)
                }
            } else {
                dados = dadosCarregados.filter(Boolean)
            }

            const geradoPor = profile?.name ?? 'Usuário'
            const filename = `${filenamePrefix}_${dayjs().format('YYYY-MM-DD')}`
            const columns = getColumns()

            if (format === 'CSV') gerarCSV(dados, columns, filename, geradoPor)
            else if (format === 'XLSX') gerarXLSX(dados, columns, filename, title, geradoPor)
            else if (format === 'DOCX') gerarDOCX(dados, columns, filename, title, geradoPor)
            else if (format === 'PDF') await gerarPDF(dados, columns, filename, title, geradoPor)

            handleAlert('success', 'Arquivo exportado com sucesso!', 6000)
        } catch (err) {
            console.error('Erro ao exportar:', err)
            handleAlert('error', 'Erro ao gerar o arquivo. Tente novamente.', 6000)
        }
    }

    return { handleExport }
}
