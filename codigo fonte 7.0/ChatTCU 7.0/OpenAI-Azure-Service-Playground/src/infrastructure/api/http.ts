import axios, { AxiosRequestConfig } from 'axios'
import getAccesToken from './access_token'

export async function createAxiosInstance(config?: AxiosRequestConfig) {
    const accessToken = await getAccesToken()
    const axiosRequestConfigToInject: AxiosRequestConfig = {
        baseURL: process.env.REACT_APP_BACK_ENDPOINT,
        headers: {
            'Content-Type': 'application/json; charset=utf-8',
            Authorization: `Bearer ${accessToken}`,
            'X-Client-App': 'chat-tcu-playground'
        },
        maxContentLength: Infinity,
        maxBodyLength: Infinity,
        ...config
    }
    return axios.create(axiosRequestConfigToInject)
}
