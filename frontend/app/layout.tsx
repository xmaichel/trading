import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: '📊 Trading Dashboard — Esteban',
  description: 'Portfolio tracking, tactical levels, and AI analysis',
  icons: {
    icon: '/favicon.svg',
  },
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="es" className="dark">
      <body className="antialiased">{children}</body>
    </html>
  )
}
