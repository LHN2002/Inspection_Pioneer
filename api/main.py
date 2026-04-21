


"""
FastAPI后端服务 - 为Vision Agent提供HTTP API
"""
import os
import sys

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

import shutil
import json
from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from agent.vision_anomaly_agent import VisionAnomalyAgent
from utils.db_handler import save_detection_record

app = FastAPI(title="智巡先锋视觉异常检测API")

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化Agent
agent = VisionAnomalyAgent()

# 上传文件目录
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "data", "api_uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


# 数据模型
class DetectRequest(BaseModel):
    """检测请求"""
    mode: str = "classify"  # classify, detailed, batch, free_qa
    query: Optional[str] = None


class DetectResponse(BaseModel):
    """检测响应"""
    code: int
    message: str
    data: dict


def save_upload_file(upload_file: UploadFile) -> str:
    """保存上传的文件"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    filename = f"{timestamp}_{upload_file.filename}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    with open(filepath, "wb") as f:
        shutil.copyfileobj(upload_file.file, f)

    return filepath


def auto_detect_mode(prompt: str) -> str:
    """根据用户输入的prompt自动判断检测模式"""
    prompt_lower = prompt.lower()
    # detailed_keywords = ["详细", "框", "标注", "位置", "坐标", "画出来", "标出来", "检测框", "bounding box"]
    # #free_qa_keywords = ["是不是", "有没有", "是否", "为什么", "怎么", "什么", "?", "？", "哪里", "多少", "请告诉我"]
    # if any(kw in prompt_lower for kw in detailed_keywords):
    #     return "detailed"
    #
    # classify_keywords = ["分类", "类别", "类型", "识别", "是什么异常", "异常类型"]
    # if any(kw in prompt_lower for kw in classify_keywords):
    #     return "classify"

    return "free_qa"


@app.get("/")
async def root():
    """根路径"""
    return {"message": "智巡先锋视觉异常检测API", "version": "1.0.0"}


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/api/detect")
async def detect(
    files: List[UploadFile] = File(...),
    mode: str = Form("classify"),
    query: str = Form("")
):
    """
    图像异常检测接口

    参数:
        files: 上传的图像文件（支持多张）
        mode: 检测模式 classify(分类)/detailed(详细)/batch(批量)/free_qa(问答)
        query: 用户问题（free_qa模式使用）
    """
    if not files:
        raise HTTPException(status_code=400, detail="请上传图片")

    # 保存上传的文件
    image_paths = []
    for file in files:
        filepath = save_upload_file(file)
        image_paths.append(filepath)

    # 自动判断模式
    if not mode or mode == "auto":
        mode = auto_detect_mode(query) if query else "detailed"

    # 执行检测
    try:
        result = agent.detect(image_paths, mode=mode, query=query)

        return {
            "code": 200,
            "message": "success",
            "data": {
                "mode": mode,
                "result": result,
                "images": [os.path.basename(p) for p in image_paths]
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat(
    message: str = Form(""),
    files: List[UploadFile] = File(None),
    mode: str = Form("auto"),
    chat_history: str = Form("")
):
    """
    对话接口（支持图片+文字）

    参数:
        message: 用户消息（可选）
        files: 上传的图像文件（可选）
        mode: 检测模式 auto/classify/detailed/batch/free_qa
        chat_history: 历史对话（JSON字符串）
    """
    print(f"[API] 收到请求 - message: '{message}', mode: '{mode}', files: {files}")

    # 处理历史对话
    history = []
    if chat_history:
        try:
            history = json.loads(chat_history)
        except:
            pass

    # 保存上传的图片
    image_paths = []
    if files:
        print(f"[API] 收到 {len(files)} 个文件")
        for file in files:
            if file.filename:
                filepath = save_upload_file(file)
                print(f"[API] 保存文件: {filepath}")
                image_paths.append(filepath)

    print(f"[API] image_paths: {image_paths}")

    # 自动判断模式
    if mode == "auto":
        mode = auto_detect_mode(message)
        print(f"[API] 自动模式: {mode}")

    # 执行检测或问答
    if image_paths:
        result = agent.detect(image_paths, mode=mode, query=message)
    else:
        result = "请先上传待检测的图片。"

    return {
        "code": 200,
        "message": "success",
        "data": {
            "reply": result,
            "images": [os.path.basename(p) for p in image_paths]
        }
    }


# 对话历史文件API
CHATS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "chats.json")


@app.get("/api/chats")
async def get_chats():
    """获取对话历史"""
    if os.path.exists(CHATS_FILE):
        try:
            with open(CHATS_FILE, "r", encoding="utf-8") as f:
                return JSONResponse(content=json.load(f))
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)
    return JSONResponse([])


@app.post("/api/chats")
async def save_chats(request: Request):
    """保存对话历史"""
    try:
        data = await request.json()
        os.makedirs(os.path.dirname(CHATS_FILE), exist_ok=True)
        with open(CHATS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return {"success": True}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)