# 智巡先锋 - Next.js 前端



## 项目结构

```
nextjs-app/
├── src/
│   └── app/
│       ├── layout.tsx      # 根布局
│       ├── page.tsx        # 主页面
│       ├── globals.css     # 全局样式
│       └── api/
│           └── chat/
│               └── route.ts  # API代理
├── package.json
├── tsconfig.json
├── next.config.js
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
cd nextjs-app
npm install
```

### 2. 启动 Next.js 开发服务器

```bash
npm run dev
```

访问 http://localhost:3000

### 3. 启动 Python 后端

```bash
cd ../api
pip install fastapi uvicorn python-multipart
python main.py
```

后端运行在 http://localhost:8000

## 功能

-
- [x] 侧边栏对话列表
- [x] 图片上传（拖拽/点击）
- [x] 用户消息在右，Agent消息在左
- [x] 新建/切换/删除对话
- [x] 图片预览和删除
- [x] 流式加载动画
- [x] 响应式设计

## 环境变量

在 `.env.local` 中配置：

```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 技术栈

- Next.js 14
- React 18
- TypeScript
- Lucide React (图标)
- Framer Motion (动画)
- Axios

## 目录结构

```
/
├── api/                  # Python后端
│   └── main.py
├── data/                 # 数据目录
│   ├── chats.json
│   └── uploads/
├── agent/                # Agent核心
│   ├── vision_anomaly_agent.py
│   └── tools/
├── nextjs-app/           # Next.js前端
│   └── src/
└── utils/                # 工具模块
```