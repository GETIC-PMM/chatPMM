import {
    Box,
    Typography,
    TextField,
    Select,
    MenuItem,
    Slider,
    FormControl,
    Tooltip,
    FormControlLabel,
    InputLabel
} from '@mui/material'
import { CheckboxUnio } from 'src/design-system'
import { formatMessage } from 'src/locales/intlHelper'

import './ConfigRealtime.scss'

export interface IConfigRealtimeProps {
    handleChangeConfigRealtime: (field: keyof IConfigRealtimeAudio, value: any) => void
    config: IConfigRealtimeAudio
    isAudioOn: boolean
}
export interface IConfigRealtimeAudio {
    instructions: string
    modalities: ['audio', 'text']
    input_audio_transcription: {
        model: string
    }
    turn_detection: { type: string; threshold: number; prefix_padding_ms: number; silence_duration_ms: number }
    voice:
        | 'amuch'
        | 'dan'
        | 'elan'
        | 'marilyn'
        | 'meadow'
        | 'breeze'
        | 'cove'
        | 'ember'
        | 'jupiter'
        | 'alloy'
        | 'echo'
        | 'shimmer'
    temperature: number // between 0.6 and 1.2
    max_response_output_tokens: number
    tools: string[]
    is_headset: boolean
}

const ConfigRealtime: React.FC<IConfigRealtimeProps> = ({ handleChangeConfigRealtime, config, isAudioOn }) => {
    const voices = [
        'marilyn',
        'amuch',
        'dan',
        'elan',
        'meadow',
        'breeze',
        'cove',
        'ember',
        'jupiter',
        'alloy',
        'echo',
        'shimmer'
    ]

    return (
        <Box className='config-realtime'>
            <FormControlLabel
                className='config-realtime__form'
                control={
                    <CheckboxUnio
                        data-testid='is-headset-checkbox'
                        color='primary'
                        checked={config.is_headset}
                        onChange={e => handleChangeConfigRealtime('is_headset', e.target.checked)}
                        disabled={isAudioOn}
                    />
                }
                label='Ativar interrupção por fala. Se houver retorno de áudio, desative ou use fones de ouvido.'
            />

            <TextField
                label='Instruções para o assistente'
                fullWidth
                multiline
                maxRows={4}
                value={config.instructions}
                onChange={e => handleChangeConfigRealtime('instructions', e.target.value)}
                margin='normal'
                disabled={isAudioOn}
            />
            <Box className='config-realtime__turn-detection'>
                <Typography className='config-realtime__title'>Detecção de fala:</Typography>
                <Box className='config-realtime__container'>
                    <Box>
                        <Tooltip
                            title={formatMessage('label.deteccaoProVozModelo')}
                            arrow>
                            <TextField
                                disabled
                                label='Tipo'
                                fullWidth
                                value={config.turn_detection.type}
                                onChange={e =>
                                    handleChangeConfigRealtime('turn_detection', {
                                        ...config.turn_detection,
                                        type: e.target.value
                                    })
                                }
                                margin='normal'
                            />
                        </Tooltip>
                    </Box>
                    <Box>
                        <Tooltip
                            title={formatMessage('label.falarMaisAlto')}
                            arrow>
                            <TextField
                                disabled={isAudioOn}
                                label='Sensibilidade de detecção'
                                type='number'
                                fullWidth
                                inputProps={{ step: 0.1 }}
                                value={config.turn_detection.threshold}
                                onChange={e =>
                                    handleChangeConfigRealtime('turn_detection', {
                                        ...config.turn_detection,
                                        threshold: parseFloat(e.target.value)
                                    })
                                }
                                margin='normal'
                            />
                        </Tooltip>
                    </Box>
                    <Box>
                        <Tooltip
                            title={formatMessage('label.qtdAudioSubmetido')}
                            arrow>
                            <TextField
                                disabled={isAudioOn}
                                label='Tempo de preparação (ms)'
                                type='number'
                                fullWidth
                                value={config.turn_detection.prefix_padding_ms}
                                onChange={e =>
                                    handleChangeConfigRealtime('turn_detection', {
                                        ...config.turn_detection,
                                        prefix_padding_ms: parseInt(e.target.value, 10)
                                    })
                                }
                                margin='normal'
                            />
                        </Tooltip>
                    </Box>
                    <Box>
                        <Tooltip
                            title={formatMessage('label.tempoSilencio')}
                            arrow>
                            <TextField
                                disabled={isAudioOn}
                                label='Duração do Silêncio (ms)'
                                type='number'
                                fullWidth
                                value={config.turn_detection.silence_duration_ms}
                                onChange={e =>
                                    handleChangeConfigRealtime('turn_detection', {
                                        ...config.turn_detection,
                                        silence_duration_ms: parseInt(e.target.value, 10)
                                    })
                                }
                                margin='normal'
                            />
                        </Tooltip>
                    </Box>

                    <Box>
                        <FormControl
                            fullWidth
                            margin='normal'>
                            <InputLabel id='voice-select-label'>Voz</InputLabel>
                            <Select
                                disabled={isAudioOn}
                                labelId='voice-select-label'
                                label='Voz'
                                value={config.voice}
                                onChange={e => handleChangeConfigRealtime('voice', e.target.value)}>
                                {voices.map(voice => (
                                    <MenuItem
                                        key={voice}
                                        value={voice}>
                                        {voice}
                                    </MenuItem>
                                ))}
                            </Select>
                        </FormControl>
                    </Box>

                    <Box>
                        <TextField
                            disabled={isAudioOn}
                            label='Limite de tokens na resposta'
                            type='number'
                            fullWidth
                            value={config.max_response_output_tokens}
                            onChange={e =>
                                handleChangeConfigRealtime('max_response_output_tokens', parseInt(e.target.value, 10))
                            }
                            margin='normal'
                        />
                    </Box>
                </Box>
            </Box>

            <Box>
                <TextField
                    disabled
                    label='Ferramentas'
                    fullWidth
                    value={config.tools.join(', ')}
                    onChange={e =>
                        handleChangeConfigRealtime(
                            'tools',
                            e.target.value.split(',').map(tool => tool.trim())
                        )
                    }
                    margin='normal'
                />
            </Box>

            <Box>
                <Box>
                    <span className='config-realtime__title'>Temperatura ({config.temperature.toFixed(1)})</span>
                    <Tooltip
                        title={formatMessage('label.modeloVaria')}
                        arrow>
                        <Slider
                            className='config-realtime__slider'
                            disabled={isAudioOn}
                            data-testid='temperature-slider'
                            value={config.temperature}
                            min={0.6}
                            max={1.2}
                            step={0.1}
                            onChange={(_e, value) => handleChangeConfigRealtime('temperature', value)}
                        />
                    </Tooltip>
                </Box>
            </Box>
        </Box>
    )
}

export default ConfigRealtime
