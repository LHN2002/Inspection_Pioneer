'use client'

import { useState, useRef, useEffect } from 'react'

// 纯SVG图标组件
const Plus = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <path d="M12 5v14M5 12h14" />
  </svg>
)

const Trash2 = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2" />
  </svg>
)

const ImagePlus = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
    <circle cx="8.5" cy="8.5" r="1.5" />
    <path d="M21 15l-5-5L5 21" />
  </svg>
)

const X = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <path d="M18 6L6 18M6 6l12 12" />
  </svg>
)

const Loader2 = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className + ' animate-spin'}>
    <path d="M21 12a9 9 0 11-6.219-8.56" />
  </svg>
)

const Bot = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <rect x="4" y="4" width="16" height="16" rx="2" />
    <circle cx="9" cy="9" r="2" />
    <circle cx="15" cy="9" r="2" />
    <path d="M9 12h6" />
  </svg>
)

const User = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <circle cx="12" cy="7" r="4" />
    <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" />
  </svg>
)

const MenuIcon = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <path d="M3 12h18M3 6h18M3 18h18" />
  </svg>
)

const HomeIcon = ({ size = 24, className = '' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
    <path d="m3 9 9-7 9 7v11a2 2 0 01-2 2H5a2 2 0 01-2-2z" />
    <path d="M9 22V12h6v10" />
  </svg>
)

interface Message {
  role: 'user' | 'assistant'
  content: string
  imageIndex?: number  // 用于记录是哪张图片的检测结果
}

interface Chat {
  id: string
  title: string
  messages: Message[]
  images: string[]  // 保存图片URL列表
}

interface UploadedImage {
  file: File
  preview: string
  name: string
}

const API_URL = 'http://localhost:8000'
const STORAGE_KEY = 'zhixun_chats'

// 解析模型输出中的坐标和标签
interface DetectedObject {
  label: string
  x1: number
  y1: number
  x2: number
  y2: number
}

const parseDetectionResult = (content: string): DetectedObject[] => {
  const results: DetectedObject[] = []
  // 匹配格式：标签：(x1,y1),(x2,y2)  或  标签：(x1,y1),(x2,y2)
  // 坐标可能是直接像素值，也可能是归一化到1000的值
  const regex = /([^：:]+)[：:]\s*\((\d+),(\d+)\),\((\d+),(\d+)\)/g
  let match
  while ((match = regex.exec(content)) !== null) {
    const x1 = parseInt(match[2])
    const y1 = parseInt(match[3])
    const x2 = parseInt(match[4])
    const y2 = parseInt(match[5])

    // 判断是否是归一化坐标（如果值都大于图片最大可能尺寸，则认为是归一化坐标）
    // 这里假设图片最大不超过10000像素，如果坐标值都>10000认为是归一化到1000的
    const isNormalized = x1 <= 1000 && y1 <= 1000 && x2 <= 1000 && y2 <= 1000

    results.push({
      label: match[1].trim(),
      x1: isNormalized ? x1 : x1,  // 归一化坐标直接使用（需要配合图片尺寸转换）
      y1: isNormalized ? y1 : y1,
      x2: isNormalized ? x2 : x2,
      y2: isNormalized ? y2 : y2
    })
  }
  return results
}

// 在图片上绘制检测框并下载
const drawAndDownload = async (imagePreview: string, detections: DetectedObject[]) => {
  return new Promise<string>((resolve) => {
    const img = new Image()
    img.onload = () => {
      const canvas = document.createElement('canvas')
      canvas.width = img.width
      canvas.height = img.height
      const ctx = canvas.getContext('2d')!
      ctx.drawImage(img, 0, 0)

      // 绘制检测框
      detections.forEach((det, idx) => {
        const colors = ['#ff0000', '#00ff00', '#0000ff', '#ffff00', '#ff00ff', '#00ffff']
        const color = colors[idx % colors.length]

        // 判断是否为归一化坐标（值<=1000认为是归一化坐标）
        const isNormalized = det.x1 <= 1000 && det.y1 <= 1000 && det.x2 <= 1000 && det.y2 <= 1000

        // 转换坐标
        let x1 = det.x1
        let y1 = det.y1
        let x2 = det.x2
        let y2 = det.y2

        if (isNormalized) {
          // 归一化坐标还原为像素坐标
          x1 = Math.round(det.x1 * img.width / 1000)
          y1 = Math.round(det.y1 * img.height / 1000)
          x2 = Math.round(det.x2 * img.width / 1000)
          y2 = Math.round(det.y2 * img.height / 1000)
        }

        ctx.strokeStyle = color
        ctx.lineWidth = 3
        ctx.strokeRect(x1, y1, x2 - x1, y2 - y1)

        // 绘制标签背景
        ctx.fillStyle = color
        const fontSize = Math.max(16, Math.floor(img.height * 0.02))
        ctx.font = `bold ${fontSize}px sans-serif`
        const textWidth = ctx.measureText(det.label).width
        ctx.fillRect(x1, y1 - fontSize - 5, textWidth + 10, fontSize + 5)

        // 绘制标签文字
        ctx.fillStyle = '#ffffff'
        ctx.fillText(det.label, x1 + 5, y1 - 8)
      })

      resolve(canvas.toDataURL('image/jpeg', 0.9))
    }
    img.src = imagePreview
  })
}

// 将base64转为File对象
const base64ToFile = (base64: string, filename: string): File => {
  const arr = base64.split(',')
  const mime = arr[0].match(/:(.*?);/)?.[1] || 'image/jpeg'
  const bstr = atob(arr[1])
  let n = bstr.length
  const u8arr = new Uint8Array(n)
  while (n--) {
    u8arr[n] = bstr.charCodeAt(n)
  }
  return new File([u8arr], filename, { type: mime })
}

export default function Home() {
  const [chats, setChats] = useState<Chat[]>([])
  const [currentChatId, setCurrentChatId] = useState<string>('')
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [uploadedImages, setUploadedImages] = useState<UploadedImage[]>([])
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [showWelcome, setShowWelcome] = useState(true)

  const messagesEndRef = useRef<HTMLDivElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const chatFileInputRef = useRef<HTMLInputElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  // 加载历史对话
  const loadChats = () => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY)
      if (saved) {
        const parsed = JSON.parse(saved)
        if (parsed.length > 0) {
          return parsed
        }
      }
    } catch (e) {
      console.error('加载失败:', e)
    }
    return null
  }

  // 保存对话历史
  const saveChats = (chatsToSave: Chat[]) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(chatsToSave))
    } catch (e) {
      console.error('保存失败:', e)
    }
  }

  // 初始化
  useEffect(() => {
    const savedChats = loadChats()
    if (savedChats && savedChats.length > 0) {
      setChats(savedChats)
      setCurrentChatId(savedChats[0].id)
      setMessages(savedChats[0].messages || [])
      setShowWelcome((savedChats[0].messages || []).length === 0)
    } else {
      const defaultChat: Chat = {
        id: Date.now().toString(),
        title: '新对话',
        messages: [{ role: 'assistant', content: '你好！我是智巡先锋智能检测助手。请上传设备图片，我来帮你检测是否存在异常。' }],
        images: []
      }
      setChats([defaultChat])
      setCurrentChatId(defaultChat.id)
      setMessages(defaultChat.messages)
    }
  }, [])

  // 滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // 创建新对话
  const createNewChat = () => {
    const newChat: Chat = {
      id: Date.now().toString(),
      title: '新对话',
      messages: [],
      images: []
    }
    const updatedChats = [newChat, ...chats]
    setChats(updatedChats)
    setCurrentChatId(newChat.id)
    setMessages([])
    setUploadedImages([])
    setInput('')
    setShowWelcome(false)
    saveChats(updatedChats)
  }

  // 切换对话
  const switchChat = (chatId: string) => {
    const chat = chats.find(c => c.id === chatId)
    if (chat) {
      setCurrentChatId(chatId)
      setMessages(chat.messages || [])
      setShowWelcome((chat.messages || []).length === 0)
      // 加载保存的图片（base64转File）
      if (chat.images && chat.images.length > 0) {
        const images: UploadedImage[] = chat.images.map((preview, idx) => {
          // 将base64转为File
          const file = base64ToFile(preview, `image_${idx}.jpg`)
          return { file, name: `image_${idx}.jpg`, preview }
        })
        setUploadedImages(images)
      } else {
        setUploadedImages([])
      }
    }
  }

  // 返回主页（欢迎页）
  const goHome = () => {
    setShowWelcome(true)
    setMessages([])
    setCurrentChatId('')
    setUploadedImages([])
    setInput('')
  }

  // 删除对话
  const deleteChat = (chatId: string, e: React.MouseEvent) => {
    e.stopPropagation()
    const newChats = chats.filter(c => c.id !== chatId)
    setChats(newChats)
    saveChats(newChats)
    if (currentChatId === chatId) {
      if (newChats.length > 0) {
        switchChat(newChats[0].id)
      } else {
        createNewChat()
      }
    }
  }

  // 处理文件选择
  const handleFileSelect = (files: FileList | null) => {
    if (!files) return
    const newImages: UploadedImage[] = []
    Array.from(files).forEach(file => {
      if (file.type.startsWith('image/')) {
        const reader = new FileReader()
        reader.onload = (e) => {
          newImages.push({ file, name: file.name, preview: e.target?.result as string })
          if (newImages.length === files.length) {
            setUploadedImages([...uploadedImages, ...newImages])
          }
        }
        reader.readAsDataURL(file)
      }
    })
  }

  // 删除图片
  const deleteImage = (index: number) => {
    setUploadedImages(uploadedImages.filter((_, i) => i !== index))
  }

  // 自动调整textarea高度
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 200) + 'px'
    }
  }, [input])

  // 发送消息
  const sendMessage = async () => {
    if (!input.trim() && uploadedImages.length === 0) return

    const userMessage: Message = { role: 'user', content: input || '请检测这些图片' }
    const newMessages = [...messages, userMessage]

    setMessages(newMessages)
    setInput('')
    setIsLoading(true)
    setShowWelcome(false)

    const chatIndex = chats.findIndex(c => c.id === currentChatId)
    if (chatIndex >= 0) {
      chats[chatIndex].messages = newMessages
      // 保存图片到历史记录
      chats[chatIndex].images = uploadedImages.map(img => img.preview)
      if (chats[chatIndex].title === '新对话' && input.trim()) {
        chats[chatIndex].title = input.slice(0, 20)
      }
    }

    try {
      const formData = new FormData()
      uploadedImages.forEach(img => formData.append('files', img.file))
      formData.append('message', input || '请检测这些图片')

      const response = await fetch(`${API_URL}/api/chat`, { method: 'POST', body: formData })
      if (!response.ok) throw new Error(`HTTP ${response.status}`)

      const data = await response.json()
      const assistantMessage: Message = { role: 'assistant', content: data.data?.reply || '检测完成' }
      const finalMessages = [...newMessages, assistantMessage]
      setMessages(finalMessages)

      if (chatIndex >= 0) {
        chats[chatIndex].messages = finalMessages
        chats[chatIndex].images = uploadedImages.map(img => img.preview)
        saveChats(chats)
      }
    } catch (error: any) {
      const errorMessage: Message = { role: 'assistant', content: `检测失败: ${error.message}` }
      const finalMessages = [...newMessages, errorMessage]
      setMessages(finalMessages)
      if (chatIndex >= 0) {
        chats[chatIndex].messages = finalMessages
        chats[chatIndex].images = uploadedImages.map(img => img.preview)
        saveChats(chats)
      }
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey && !isLoading) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <div className="flex h-screen bg-white">
      {/* 侧边栏 */}
      <aside className={`${sidebarOpen ? 'w-64' : 'w-0'} flex-shrink-0 bg-[#f7f7f8] transition-all duration-300 overflow-hidden border-r border-gray-200`}>
        <div className="w-64 flex flex-col h-full">
          <div className="p-3">
            <button onClick={createNewChat} className="w-full px-3 py-2.5 bg-[#10a37f] hover:bg-[#0d8a6a] rounded-md text-sm text-white flex items-center gap-2">
              <Plus size={16} /><span>新聊天</span>
            </button>
          </div>
          <div className="flex-1 overflow-y-auto px-2 py-2">
            {chats.map(chat => (
              <div key={chat.id} onClick={() => switchChat(chat.id)}
                className={`group w-full px-3 py-2.5 rounded-md text-sm flex items-center justify-between cursor-pointer ${
                  currentChatId === chat.id ? 'bg-gray-200 text-gray-900' : 'text-gray-700 hover:bg-gray-200/50'
                }`}>
                <span className="truncate flex-1">{chat.title}</span>
                <button onClick={(e) => deleteChat(chat.id, e)} className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-500 hover:text-white rounded">
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </div>
      </aside>

      {/* 主区域 */}
      <main className="flex-1 flex flex-col">
        <header className="h-14 px-4 flex items-center justify-between border-b border-gray-200 bg-white">
          <div className="flex items-center gap-3">
            <button onClick={() => setSidebarOpen(!sidebarOpen)} className="p-2 hover:bg-gray-100 rounded-md">
              {sidebarOpen ? <MenuIcon size={18} className="text-gray-600" /> : <Plus size={18} className="text-gray-600" />}
            </button>
            <button onClick={goHome} className="flex items-center gap-2 px-3 py-1.5 hover:bg-gray-100 rounded-md">
              <HomeIcon size={16} className="text-gray-600" /><span className="text-sm text-gray-800 font-medium">智巡先锋</span>
            </button>
          </div>
          <span className="text-sm text-gray-800 font-medium">智巡先锋</span>
          <div className="w-10" />
        </header>

        <div className="flex-1 overflow-y-auto bg-white">
          <div className="max-w-3xl mx-auto py-4 px-4">
            {showWelcome && messages.length === 0 ? (
              <div className="pt-16 text-center">
                <div className="w-16 h-16 rounded-full bg-[#10a37f] flex items-center justify-center mx-auto mb-6">
                  <Bot size={32} className="text-white" />
                </div>
                <h1 className="text-2xl font-normal text-gray-800 mb-2">你好，我是智巡先锋</h1>
                <p className="text-gray-500 mb-8">上传设备图片，我来帮你检测是否存在异常</p>

                {/* 功能卡片 */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto text-left mb-8">
                  <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                    <div className="w-8 h-8 rounded-full bg-yellow-100 flex items-center justify-center mb-3"><Bot size={16} className="text-yellow-600" /></div>
                    <h3 className="text-sm font-medium text-gray-700 mb-1">智能检测</h3>
                    <p className="text-xs text-gray-500">自动识别设备异常类型</p>
                  </div>
                  <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                    <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center mb-3"><ImagePlus size={16} className="text-blue-600" /></div>
                    <h3 className="text-sm font-medium text-gray-700 mb-1">批量处理</h3>
                    <p className="text-xs text-gray-500">支持多图片同时检测</p>
                  </div>
                  <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                    <div className="w-8 h-8 rounded-full bg-orange-100 flex items-center justify-center mb-3"><Plus size={16} className="text-orange-600" /></div>
                    <h3 className="text-sm font-medium text-gray-700 mb-1">详细报告</h3>
                    <p className="text-xs text-gray-500">提供专业分析建议</p>
                  </div>
                </div>

                <div>
                  <input ref={fileInputRef} type="file" accept="image/*" multiple className="hidden" onChange={(e) => handleFileSelect(e.target.files)} />
                  <div onClick={() => fileInputRef.current?.click()} className="inline-flex items-center gap-2 px-6 py-3 bg-[#10a37f] hover:bg-[#0d8a6a] text-white rounded-lg cursor-pointer text-lg">
                    <ImagePlus size={20} /><span>上传图片开始检测</span>
                  </div>
                </div>
                {uploadedImages.length > 0 && (
                  <div className="mt-6 flex justify-center gap-3 flex-wrap">
                    {uploadedImages.map((img, idx) => (
                      <div key={idx} className="relative group">
                        <img src={img.preview} alt={img.name} className="w-20 h-20 object-cover rounded-lg border border-gray-300" />
                        <button onClick={() => deleteImage(idx)} className="absolute -top-2 -right-2 w-6 h-6 bg-red-500 text-white rounded-full opacity-0 group-hover:opacity-100"><X size={12} /></button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <>
                {messages.map((msg, idx) => (
                  <div key={idx} className={`flex gap-4 py-4 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
                    <div className={`w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center ${msg.role === 'user' ? 'bg-[#10a37f]' : 'bg-gray-100'}`}>
                      {msg.role === 'user' ? <User size={14} className="text-white" /> : <Bot size={14} className="text-gray-600" />}
                    </div>
                    <div className={`flex-1 max-w-[80%] ${msg.role === 'user' ? 'text-right' : ''}`}>
                      <div className={`inline-block px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap ${msg.role === 'user' ? 'bg-[#10a37f] text-white text-left' : 'bg-gray-100 text-gray-800'}`}>
                        {msg.content}
                        {msg.role === 'assistant' && uploadedImages.length > 0 && (() => {
                          const detections = parseDetectionResult(msg.content)
                          if (detections.length > 0) {
                            return (
                              <div className="mt-3 pt-3 border-t border-gray-300">
                                <button
                                  onClick={async () => {
                                    // 对每张图片生成带检测框的图片
                                    for (let i = 0; i < uploadedImages.length; i++) {
                                      const annotatedImage = await drawAndDownload(uploadedImages[i].preview, detections)
                                      const link = document.createElement('a')
                                      link.download = `检测结果_${i + 1}.jpg`
                                      link.href = annotatedImage
                                      link.click()
                                    }
                                  }}
                                  className="px-3 py-1.5 bg-[#10a37f] hover:bg-[#0d8a6a] text-white text-xs rounded-md"
                                >
                                  下载检测结果图片
                                </button>
                              </div>
                            )
                          }
                          return null
                        })()}
                      </div>
                    </div>
                  </div>
                ))}
                {isLoading && (
                  <div className="flex gap-4 py-4">
                    <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center"><Bot size={14} className="text-gray-600" /></div>
                    <div className="inline-flex items-center gap-2 px-4 py-3 rounded-2xl bg-gray-100"><Loader2 size={14} className="text-gray-500" /><span className="text-sm text-gray-500">检测中...</span></div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </>
            )}
          </div>
        </div>

        <div className="p-4 border-t border-gray-200 bg-white">
          <div className="max-w-3xl mx-auto">
            {uploadedImages.length > 0 && (
              <div className="flex gap-2 mb-3 overflow-x-auto">
                {uploadedImages.map((img, idx) => (
                  <div key={idx} className="relative flex-shrink-0">
                    <img src={img.preview} alt={img.name} className="w-12 h-12 object-cover rounded-md border border-gray-300" />
                    <button onClick={() => deleteImage(idx)} className="absolute -top-1.5 -right-1.5 w-5 h-5 bg-red-500 text-white rounded-full"><X size={10} /></button>
                  </div>
                ))}
              </div>
            )}
            <div className="relative bg-gray-50 rounded-lg border border-gray-300 focus-within:border-[#10a37f]">
              <div className="flex items-center">
                {/* 上传图片按钮 */}
                <input ref={chatFileInputRef} type="file" accept="image/*" multiple className="hidden" onChange={(e) => handleFileSelect(e.target.files)} />
                <button onClick={() => chatFileInputRef.current?.click()} disabled={isLoading} className="p-3 hover:bg-gray-200 rounded-l-lg">
                  <ImagePlus size={18} className="text-gray-500" />
                </button>
                <textarea ref={textareaRef} value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={handleKeyDown} placeholder="发送消息..." rows={1}
                  className="flex-1 bg-transparent px-4 py-3 text-sm text-gray-800 placeholder-gray-400 resize-none outline-none max-h-40" disabled={isLoading} />
                <button onClick={sendMessage} disabled={isLoading || (!input.trim() && uploadedImages.length === 0)}
                  className="p-2 mr-1 bg-[#10a37f] hover:bg-[#0d8a6a] disabled:bg-gray-300 rounded-md">
                  {isLoading ? <Loader2 size={14} className="text-white" /> : <Plus size={14} className="rotate-90 text-white" />}
                </button>
              </div>
            </div>
            <p className="text-center text-xs text-gray-400 mt-2">AI 辅助功能，可能存在误差，请核实���使���</p>
          </div>
        </div>
      </main>
    </div>
  )
}