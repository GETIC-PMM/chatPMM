export type ExportFormat = 'CSV' | 'PDF' | 'XLSX' | 'DOCX'

export interface ExportColumn<T> {
    header: string
    accessor: (row: T) => string | number
}

export function triggerDownload(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
}

const rodape = (geradoPor: string) => `Gerado por: ${geradoPor} — ${new Date().toLocaleString('pt-BR')}`

export function gerarCSV<T>(data: T[], columns: ExportColumn<T>[], filename: string, geradoPor: string) {
    const BOM = '\uFEFF'
    const headers = columns.map(c => `"${c.header}"`).join(';')
    const rows = data.map(row => columns.map(c => `"${String(c.accessor(row)).replace(/"/g, '""')}"`).join(';'))
    const footer = `\n"${rodape(geradoPor)}"`
    const blob = new Blob([BOM + [headers, ...rows].join('\n') + footer], { type: 'text/csv;charset=utf-8;' })
    triggerDownload(blob, `${filename}.csv`)
}

export function gerarXLSX<T>(
    data: T[],
    columns: ExportColumn<T>[],
    filename: string,
    title: string,
    geradoPor: string
) {
    const headerRow = columns.map(c => `<Cell><Data ss:Type="String">${c.header}</Data></Cell>`).join('')
    const dataRows = data
        .map(
            row =>
                `<Row>${columns
                    .map(
                        c =>
                            `<Cell><Data ss:Type="String">${String(c.accessor(row))
                                .replace(/&/g, '&amp;')
                                .replace(/</g, '&lt;')
                                .replace(/>/g, '&gt;')}</Data></Cell>`
                    )
                    .join('')}</Row>`
        )
        .join('')

    const footerRow = `<Row><Cell ss:MergeAcross="${columns.length - 1}"><Data ss:Type="String">${rodape(
        geradoPor
    )}</Data></Cell></Row>`

    const xml = `<?xml version="1.0" encoding="UTF-8"?>
<?mso-application progid="Excel.Sheet"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"
  xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
  <Worksheet ss:Name="${title.substring(0, 31)}">
    <Table>
      <Row>${headerRow}</Row>
      ${dataRows}
      ${footerRow}
    </Table>
  </Worksheet>
</Workbook>`

    const blob = new Blob([xml], { type: 'application/vnd.ms-excel;charset=utf-8;' })
    triggerDownload(blob, `${filename}.xls`)
}

export function gerarDOCX<T>(
    data: T[],
    columns: ExportColumn<T>[],
    filename: string,
    title: string,
    geradoPor: string
) {
    const headerCells = columns
        .map(
            c => `<th style="background:#e8e8e8;border:1px solid #ccc;padding:6px 10px;font-size:11pt">${c.header}</th>`
        )
        .join('')
    const bodyRows = data
        .map(row => {
            const cells = columns
                .map(c => `<td style="border:1px solid #ccc;padding:5px 10px;font-size:10pt">${c.accessor(row)}</td>`)
                .join('')
            return `<tr>${cells}</tr>`
        })
        .join('')

    const html = `<html xmlns:o="urn:schemas-microsoft-com:office:office"
        xmlns:w="urn:schemas-microsoft-com:office:word"
        xmlns="http://www.w3.org/TR/REC-html40">
    <head><meta charset="utf-8"/></head>
    <body>
        <h2 style="font-family:Arial;font-size:14pt">${title}</h2>
        <p style="font-family:Arial;font-size:9pt;color:#666">
            ${data.length} registros — ${new Date().toLocaleDateString('pt-BR')}
        </p>
        <table style="border-collapse:collapse;width:100%;font-family:Arial">
            <thead><tr>${headerCells}</tr></thead>
            <tbody>${bodyRows}</tbody>
        </table>
        <p style="font-family:Arial;font-size:8pt;color:#999;margin-top:24px;border-top:1px solid #eee;padding-top:8px">
            ${rodape(geradoPor)}
        </p>
    </body></html>`

    const blob = new Blob([html], { type: 'application/msword;charset=utf-8;' })
    triggerDownload(blob, `${filename}.doc`)
}

export async function gerarPDF<T>(
    data: T[],
    columns: ExportColumn<T>[],
    filename: string,
    title: string,
    geradoPor: string
) {
    const { pdf, Document, Page, View, Text, StyleSheet } = await import('@react-pdf/renderer')

    const styles = StyleSheet.create({
        page: { padding: 30, fontFamily: 'Helvetica', fontSize: 9 },
        title: { fontSize: 14, fontWeight: 'bold', marginBottom: 4 },
        subtitle: { fontSize: 9, color: '#666', marginBottom: 12 },
        headerRow: { flexDirection: 'row', backgroundColor: '#e8e8e8' },
        row: { flexDirection: 'row', borderBottomWidth: 1, borderColor: '#eee' },
        cell: { flex: 1, padding: '4px 6px', borderRightWidth: 1, borderColor: '#ddd' },
        headerText: { fontWeight: 'bold', fontSize: 8 },
        cellText: { fontSize: 8 },
        footer: { marginTop: 16, paddingTop: 8, borderTopWidth: 1, borderColor: '#eee' },
        footerText: { fontSize: 7, color: '#999' }
    })

    const doc = (
        <Document>
            <Page
                size='A4'
                orientation='landscape'
                style={styles.page}>
                <Text style={styles.title}>{title}</Text>
                <Text style={styles.subtitle}>
                    {data.length} registros — {new Date().toLocaleDateString('pt-BR')}
                </Text>
                <View>
                    <View style={styles.headerRow}>
                        {columns.map(c => (
                            <View
                                key={c.header}
                                style={styles.cell}>
                                <Text style={styles.headerText}>{c.header}</Text>
                            </View>
                        ))}
                    </View>
                    {data.map((row, i) => {
                        const rowKey = columns.map(c => String(c.accessor(row))).join('_') || `row-${i}`
                        return (
                            <View
                                key={rowKey}
                                style={styles.row}>
                                {columns.map(c => (
                                    <View
                                        key={c.header}
                                        style={styles.cell}>
                                        <Text style={styles.cellText}>{String(c.accessor(row))}</Text>
                                    </View>
                                ))}
                            </View>
                        )
                    })}
                </View>
                <View style={styles.footer}>
                    <Text style={styles.footerText}>{rodape(geradoPor)}</Text>
                </View>
            </Page>
        </Document>
    )

    const blob = await pdf(doc).toBlob()
    triggerDownload(blob, `${filename}.pdf`)
}
