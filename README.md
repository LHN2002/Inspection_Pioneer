# Inspection_Pioneer

视觉异常检测 Agent，基于 LangGraph + LangChain + Qwen-VL 的电厂设备检测系统。

## 项目结构

```
Inspection_Pioneer/
├── agent/          # Agent 核心逻辑
│   └── tools/      # LangChain 工具
├── api/            # FastAPI 接口
├── model/          # 模型工厂
├── rag/            # RAG 服务
├── utils/          # 工具函数
├── config/         # 配置文件
├── prompts/        # 提示词模板
└── nextjs-app/     # 前端
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置

复制 `config/agent.yml` 并配置你的 API Key：

```yaml
dashscope_api_key: YOUR_API_KEY_HERE
```

### 3. 运行

```bash
python -m api.main
```

## 功能

- 图像异常分类检测
- 详细检测报告生成
- 批量图像检测
- 自由问答

## 技术栈

- LangGraph / LangChain
- Qwen-VL
- FastAPI
- Next.js
