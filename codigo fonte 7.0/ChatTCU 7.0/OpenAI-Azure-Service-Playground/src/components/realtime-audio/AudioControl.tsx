import { forwardRef, useImperativeHandle, useState } from 'react'
import { ButtonUnio } from 'src/design-system'

import { Box, Divider, Typography } from '@mui/material'

import AudioManager from '../../infrastructure/realtime-audio/AudioManager'
import ButtonRealtimeAudio from './ButtonRealtimeAudio'
import ConfigRealtime, { IConfigRealtimeAudio } from './ConfigRealtime'

import './AudioControl.scss'

type AudioControlProps = {}
export interface IAudioControlHandle {
    cleanup: () => void //
}

const AudioControl = forwardRef<IAudioControlHandle, AudioControlProps>((props, ref) => {
    const [audioManager, setAudioManager] = useState<AudioManager | null>(null)
    const [isAudioOn, setIsAudioOn] = useState(false)
    const isFirefox = () => {
        const userAgent = navigator.userAgent.toLowerCase()
        return userAgent.includes('firefox')
    }

    const [configSessionRealtime, setConfigSessionRealtime] = useState<IConfigRealtimeAudio>({
        instructions:
            'Você é um assistente virtual educado e prestativo, que responde de forma sucinta. ' +
            'Sempre utiliza a língua portuguesa do Brasil.',
        modalities: ['audio', 'text'],
        input_audio_transcription: {
            model: 'whisper-1'
        },
        turn_detection: { type: 'server_vad', threshold: 0.8, prefix_padding_ms: 300, silence_duration_ms: 1200 },
        voice: 'marilyn',
        temperature: 0.6,
        max_response_output_tokens: 1999,
        tools: ['search_normas'],
        is_headset: !isFirefox()
    })

    // limpeza por acionamento externo via callback
    const cleanup = () => {
        if (audioManager) void audioManager.sendStopSessionConversationChat()
    }

    useImperativeHandle(ref, () => ({
        cleanup
    }))

    const handleToggleAudio = async () => {
        let manager: AudioManager
        if (!isAudioOn) {
            manager = new AudioManager(configSessionRealtime)

            try {
                // isso não foi internalizado em Audio Manager por motido de alguns bloqueios
                // por motores de segurança de browsers que não permitem a execução desvencilhada
                // de uma ação de áudio sem ação do usuário
                const stream = await navigator.mediaDevices.getUserMedia({
                    audio: {
                        channelCount: 1,
                        sampleRate: 48000,
                        echoCancellation: true,
                        noiseSuppression: true,
                        autoGainControl: true
                    },
                    video: false
                })

                manager.setStream(stream)
                manager.setIsToSend(true)
                await manager.start()

                setAudioManager(manager)
                setIsAudioOn(true)
            } catch (error) {
                console.error('Falha ao iniciar o áudio: ', error)
            }
        } else {
            // parar a sessão toda
            if (audioManager) {
                await audioManager.sendStopSessionConversationChat()
            } else {
                console.error('Instância de AudioManager não inicializada.')
            }
            setAudioManager(null)
            setIsAudioOn(false)
        }
    }

    const handleChangeConfigRealtime = (field: keyof IConfigRealtimeAudio, value: any) => {
        setConfigSessionRealtime({ ...configSessionRealtime, [field]: value })
    }

    const handleCancelIncomingResponse = async () => {
        if (audioManager && audioManager instanceof AudioManager) {
            // interrompe a fala do modelo, porém mantém a sessão
            await audioManager.sendCancelResponseIncoming()
        }
    }
    return (
        <Box className='audio-control'>
            <Box className='audio-control__button-initial'>
                <ButtonRealtimeAudio
                    testId='button-realtime-audio'
                    isPlaying={isAudioOn}
                    onClick={handleToggleAudio}
                />
                <Divider />
                <Box>
                    {isAudioOn && (
                        <ButtonUnio
                            // className='button-realtime__cancelar'
                            onClick={handleCancelIncomingResponse}>
                            {'Cancelar Resposta'}
                        </ButtonUnio>
                    )}
                </Box>
            </Box>
            <Box className='audio-control__config-session'>
                <Typography className='audio-control__title'> Configurações da sessão</Typography>

                <Box>
                    <ConfigRealtime
                        handleChangeConfigRealtime={handleChangeConfigRealtime}
                        config={configSessionRealtime}
                        isAudioOn={isAudioOn}
                    />
                </Box>
            </Box>
        </Box>
    )
})

export default AudioControl
