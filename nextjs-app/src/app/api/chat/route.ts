import { NextRequest, NextResponse } from 'next/server'

export async function POST(request: NextRequest) {
  try {
    const formData = await request.formData()
    const message = formData.get('message') as string
    const files = formData.getAll('files') as File[]

    // 调用Python后端API
    const pythonApiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

    const pythonFormData = new FormData()
    pythonFormData.append('message', message || '检测这些图片')

    files.forEach(file => {
      pythonFormData.append('files', file)
    })

    const response = await fetch(`${pythonApiUrl}/api/chat`, {
      method: 'POST',
      body: pythonFormData,
    })

    const data = await response.json()

    return NextResponse.json(data)
  } catch (error: any) {
    return NextResponse.json(
      { code: 500, message: error.message, data: null },
      { status: 500 }
    )
  }
}