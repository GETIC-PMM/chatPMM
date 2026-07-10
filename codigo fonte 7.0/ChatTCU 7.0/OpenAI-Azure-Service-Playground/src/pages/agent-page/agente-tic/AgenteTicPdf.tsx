// AgenteTicPdf.tsx
import { Document, Page, Text, View, StyleSheet } from '@react-pdf/renderer'

interface AnaliseItem {
    regra: string
    explicacao: string
    atendida: boolean
}

interface AnaliseResult {
    num_processo?: string
    modelo?: string
    analise?: AnaliseItem[]
}

const styles = StyleSheet.create({
    page: {
        padding: 30,
        fontSize: 11
    },
    title: {
        fontSize: 16,
        marginBottom: 12,
        fontWeight: 'bold'
    },
    section: {
        marginBottom: 10
    },
    label: {
        fontWeight: 'bold'
    },
    card: {
        padding: 10,
        marginBottom: 10,
        borderLeftWidth: 4
    },
    atendida: {
        borderLeftColor: 'green'
    },
    naoAtendida: {
        borderLeftColor: 'red'
    },
    statusOk: {
        color: 'green',
        fontWeight: 'bold'
    },
    statusErro: {
        color: 'red',
        fontWeight: 'bold'
    }
})

export function AgenteTicPdf({ data }: { data: AnaliseResult | null }) {
    return (
        <Document>
            <Page
                size='A4'
                style={styles.page}>
                <Text style={styles.title}>Resultado da Análise – Agente TIC</Text>

                {data?.num_processo && (
                    <View style={styles.section}>
                        <Text>
                            <Text style={styles.label}>Processo: </Text>
                            {data.num_processo}
                        </Text>
                    </View>
                )}

                {data?.modelo && (
                    <View style={styles.section}>
                        <Text>
                            <Text style={styles.label}>Modelo utilizado: </Text>
                            {data.modelo}
                        </Text>
                    </View>
                )}

                {data?.analise?.map(item => (
                    <View
                        key={item.regra}
                        style={[styles.card, item.atendida ? styles.atendida : styles.naoAtendida]}>
                        <Text style={{ fontWeight: 'bold', marginBottom: 4 }}>{item.regra}</Text>

                        <Text style={{ marginBottom: 4 }}>{item.explicacao}</Text>

                        <Text style={item.atendida ? styles.statusOk : styles.statusErro}>
                            {item.atendida ? 'Atendida' : 'Não atendida'}
                        </Text>
                    </View>
                ))}
            </Page>
        </Document>
    )
}
