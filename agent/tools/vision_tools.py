import base64
from langchain_core.tools import tool
from openai import OpenAI
from utils.config_handler import agent_conf
from utils.prompt_loader import load_vision_prompt, load_vision_detailed_prompt
import os
from rag.rag_service import RagSummarizeService
from utils.prompt_loader import load_rag_prompt
rag = RagSummarizeService()def get_vlm_client():
    """获取VLM客户端"""
    return OpenAI(
        api_key=os.getenv("DASHSCOPE_API_KEY") or agent_conf.get("dashscope_api_key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

# def get_vlm_client():
#     """调用自己的模型"""
#     return OpenAI(
#         api_key="EMPTY",
#         base_url="http://192.168.11.37:8000/v1",
#     )


def encode_image(image_path: str) -> str:
    """将本地图片转换为base64编码"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')


def build_image_url(image_path: str) -> str:
    """构建图片的data URL"""
    ext = image_path.lower().split('.')[-1]
    if ext in ['jpg', 'jpeg']:
        mime_type = 'image/jpeg'
    elif ext == 'png':
        mime_type = 'image/png'
    elif ext == 'gif':
        mime_type = 'image/gif'
    elif ext == 'webp':
        mime_type = 'image/webp'
    else:
        mime_type = 'image/jpeg'

    base64_image = encode_image(image_path)
    return f"data:{mime_type};base64,{base64_image}"


@tool(description="对输入的图像进行异常检测，输出异常类别。返回类别名称（如\"均压环-锈蚀\"）或\"正常\"。")
def detect_anomaly(image_path: str) -> str:
    """
    使用Qwen-VL模型对图像进行异常检测。

    参数:
        image_path: 图像文件的本地路径

    返回:
        异常类别名称（如"均压环-锈蚀"）或"正常"
    """
    client = get_vlm_client()
    model_name = agent_conf.get("vlm_model_name", "qwen-vl-ocr-latest")
    image_url = build_image_url(image_path)
    system_prompt = load_vision_prompt()

    prompt = system_prompt



    completion = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_url}},
                    {"type": "text", "text": prompt},
                ],
            },
        ],
    )

    return completion.choices[0].message.content.strip()


@tool(description="对输入的图像进行详细分析，输出完整的检测报告")
def detect_anomaly_with_report(image_path: str) -> str:
    """
    使用Qwen-VL模型对图像进行详细异常分析，返回完整报告。

    参数:
        image_path: 图像文件的本地路径

    返回:
        包含异常类型、置信度、详细描述的分析报告
    """
    client = get_vlm_client()
    model_name = agent_conf.get("vlm_model_name", "qwen-vl-ocr-latest")
    image_url = build_image_url(image_path)

    system_prompt = load_vision_detailed_prompt()

    prompt = system_prompt

    completion = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_url}},
                    {"type": "text", "text": prompt},
                ],
            },
        ],
    )

    return completion.choices[0].message.content


@tool(description="针对图像进行自由问答，可以回答任何关于图像内容的问题")
def visual_qa(image_path: str, question: str) -> str:
    """
    使用Qwen-VL模型对图像进行自由问答，结合RAG检索参考资料。

    参数:
        image_path: 图像文件的本地路径
        question: 用户的问题

    返回:
        对问题的回答
    """
    client = get_vlm_client()
    model_name = agent_conf.get("vlm_model_name", "qwen-vl-ocr-latest")
    image_url = build_image_url(image_path)

    # 检索RAG参考资料（参考rag_service.py的实现）
    # context_docs = rag.retrieve_docs(question)
    # context = ""
    # counter = 0
    # for doc in context_docs:
    #     counter += 1
    #     context += f"【参考资料{counter}】：{doc.page_content} | 元数据：{doc.metadata}\n"
    #
    # # 如果没有检索到资料，直接用问题询问
    # if not context:
    #     prompt_text = question
    # else:
    #     # 使用prompt.txt中的模板格式
    #     prompt_template = load_rag_prompt()
    #     prompt_text = prompt_template.format(input=question, context=context)

    completion = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_url}},
                    {"type": "text", "text": question},
                ],
            },
        ],
    )

    return completion.choices[0].message.content


@tool(description="批量检测多张图像中的异常")
def batch_detect_anomaly(image_paths: list[str]) -> str:
    """
    批量对多张图像进行异常检测。

    参数:
        image_paths: 图像文件路径的列表

    返回:
        每张图像的检测结果
    """
    results = []
    for image_path in image_paths:
        result = detect_anomaly.invoke(image_path)
        results.append(result)
    return "\n".join(results)
