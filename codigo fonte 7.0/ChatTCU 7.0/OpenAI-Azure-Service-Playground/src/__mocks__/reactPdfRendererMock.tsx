import React from 'react'

export const PDFDownloadLink = ({ children }: any) =>
    typeof children === 'function' ? children({ loading: false }) : children

export const Document = ({ children }: any) => <div>{children}</div>
export const Page = ({ children }: any) => <div>{children}</div>
export const Text = ({ children }: any) => <span>{children}</span>
export const View = ({ children }: any) => <div>{children}</div>

export const StyleSheet = {
    create: (styles: any) => styles
}

export default {}
