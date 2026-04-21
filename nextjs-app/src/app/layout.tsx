import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: '智巡先锋 - 智能视觉异常检测系统',
  description: '基于AI的电厂设备异常智能检测系统',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="zh-CN">
      <body className="bg-white">{children}</body>
    </html>
  )
}