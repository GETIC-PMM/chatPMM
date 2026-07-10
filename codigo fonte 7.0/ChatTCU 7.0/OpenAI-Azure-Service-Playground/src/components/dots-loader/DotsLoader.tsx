import Lottie from 'lottie-react'
import React from 'react'

import logoAnimado from '../../assets/lotties/logo-chattcu-animado.json'

import './DotsLoader.scss'

const DotsLoader = () => {
    return (
        <div className='dots-loader'>
            <div className='dots-loader__container'>
                <Lottie
                    animationData={logoAnimado}
                    loop={true}
                    autoplay={true}
                    style={{ width: 48, height: 48 }}
                />
            </div>
        </div>
    )
}

export default DotsLoader
