"""
基于LangGraph的视觉异常检测Agent
使用Qwen-VL模型进行电厂设备异常检测
"""
import shutil
import os
from datetime import datetime
from typing import Literal
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, END
from agent.tools.vision_tools import detect_anomaly, detect_anomaly_with_report, batch_detect_anomaly, visual_qa
from utils.config_handler import agent_conf
from utils.logger_handler import logger
from utils.db_handler import HISTORY_IMAGES_DIR, save_detection_record

class AnomalyDetectionState(TypedDict):
    """异常检测状态"""
    images: list[str]
    results: list[str]
    mode: Literal["classify", "detailed", "batch", "free_qa"]
    query: str
    final_result: str
    db_results: list[str]
    filenames: list[str]


class FreeQAState(TypedDict):
    """自由问答状态"""
    images: list[str]
    query: str
    response: str


def create_vision_agent():
    """创建视觉异常检测Agent工厂函数"""
    return VisionAnomalyAgent()


class VisionAnomalyAgent:
    """基于LangGraph的视觉异常检测Agent"""

    def __init__(self):
        self.graph = self._build_detection_graph()
        self.qa_graph = self._build_free_qa_graph()
        self.mode = agent_conf.get("vision_mode", "classify")
        os.makedirs(HISTORY_IMAGES_DIR, exist_ok=True)

    def _copy_to_history(self, image_path: str) -> tuple[str, str]:
        """复制图片到历史记录目录"""
        import hashlib

        original_filename = os.path.basename(image_path)

        with open(image_path, 'rb') as f:
            file_hash = hashlib.md5(f.read()).hexdigest()

        existing_files = os.listdir(HISTORY_IMAGES_DIR) if os.path.exists(HISTORY_IMAGES_DIR) else []
        for existing_file in existing_files:
            existing_path = os.path.join(HISTORY_IMAGES_DIR, existing_file)
            if os.path.isfile(existing_path):
                try:
                    with open(existing_path, 'rb') as f:
                        existing_hash = hashlib.md5(f.read()).hexdigest()
                    if existing_hash == file_hash:
                        logger.info(f"[history] 图片已存在，跳过复制: {existing_path}")
                        return existing_path, original_filename
                except Exception:
                    continue

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = os.path.splitext(original_filename)[1]
        new_filename = f"{timestamp}_{original_filename}"
        new_path = os.path.join(HISTORY_IMAGES_DIR, new_filename)

        shutil.copy2(image_path, new_path)
        logger.info(f"[history] 图片已保存到: {new_path}")
        return new_path, original_filename

    def _build_detection_graph(self) -> StateGraph:
        """构建异常检测工作流"""
        workflow = StateGraph(AnomalyDetectionState)

        workflow.add_node("classify_mode", self._classify_mode_node)
        workflow.add_node("classify", self._classify_node)
        workflow.add_node("detailed", self._detailed_node)
        workflow.add_node("batch", self._batch_node)
        workflow.add_node("aggregate_results", self._aggregate_results_node)

        workflow.set_entry_point("classify_mode")

        workflow.add_conditional_edges(
            "classify_mode",
            self._route_by_mode,
            {
                "classify": "classify",
                "detailed": "detailed",
                "batch": "batch",
                "free_qa": "aggregate_results",
            }
        )

        workflow.add_edge("classify", "aggregate_results")
        workflow.add_edge("detailed", "aggregate_results")
        workflow.add_edge("batch", "aggregate_results")
        workflow.add_edge("aggregate_results", END)

        return workflow.compile()

    def _build_free_qa_graph(self) -> StateGraph:
        """构建自由问答工作流（ReAct风格）"""
        qa_workflow = StateGraph(FreeQAState)

        qa_workflow.add_node("reason", self._free_qa_reason_node)
        qa_workflow.add_node("aggregate", self._free_qa_aggregate_node)

        qa_workflow.set_entry_point("reason")
        qa_workflow.add_edge("reason", "aggregate")
        qa_workflow.add_edge("aggregate", END)

        return qa_workflow.compile()

    def _classify_mode_node(self, state: AnomalyDetectionState) -> dict:
        """分类检测模式节点"""
        logger.info(f"[classify_mode] 收到图像数量: {len(state['images'])}, 请求模式: {state.get('mode')}")

        mode = state.get('mode', 'classify')

        # 只有明确指定batch模式或者没有指定具体模式时才用batch
        if mode not in ['classify', 'detailed', 'batch', 'free_qa']:
            mode = "classify"
        # 多图片时，如果原模式是classify才用batch，否则保持原模式
        if len(state['images']) > 1 and mode == 'classify':
            mode = "batch"

        logger.info(f"[classify_mode] 选择的模式: {mode}")
        return {"mode": mode}

    def _route_by_mode(self, state: AnomalyDetectionState) -> str:
        """根据模式路由"""
        return state.get("mode", "classify")

    def _classify_node(self, state: AnomalyDetectionState) -> dict:
        """分类检测节点 - 输出异常类别"""
        logger.info(f"[classify] 开始分类检测")

        results = []
        for image_path in state["images"]:
            try:
                result = detect_anomaly.invoke(image_path)
                results.append(result)
                logger.info(f"[classify] {image_path}: {result}")
            except Exception as e:
                logger.error(f"[classify] 检测失败 {image_path}: {str(e)}")
                results.append("检测失败")

        return {"results": results}

    def _detailed_node(self, state: AnomalyDetectionState) -> dict:
        """详细检测节点"""
        logger.info(f"[detailed] 开始详细检测，共 {len(state['images'])} 张图像")

        display_results = []  # 前端展示用（带文件名）
        db_results = []       # 数据库存储用（不带文件名）
        for image_path in state["images"]:
            try:
                result = detect_anomaly_with_report.invoke(image_path)
                # 清理结果中的换行符
                result = result.replace("\n", " ").replace("\r", " ")
            except Exception as e:
                logger.error(f"[detailed] 检测失败 {image_path}: {str(e)}")
                result = "检测失败"
            filename = os.path.basename(image_path)
            display_results.append(f"{filename}：{result}")
            db_results.append(result)

        return {
            "results": ["\n".join(display_results)],
            "db_results": db_results,
            "filenames": [os.path.basename(p) for p in state["images"]]
        }

    def _batch_node(self, state: AnomalyDetectionState) -> dict:
        """批量检测节点"""
        logger.info(f"[batch] 开始批量检测，共 {len(state['images'])} 张图像，模式: {state['mode']}")

        try:
            display_results = []  # 前端展示用（带文件名）
            db_results = []       # 数据库存储用（不带文件名）
            for image_path in state["images"]:
                if state["mode"] == "detailed":
                    result = detect_anomaly_with_report.invoke(image_path)
                else:
                    result = detect_anomaly.invoke(image_path)
                # 清理结果中的换行符，确保格式统一
                result = result.replace("\n", " ").replace("\r", " ")
                filename = os.path.basename(image_path)
                display_results.append(f"{filename}：{result}")
                db_results.append(result)
            return {
                "results": ["\n".join(display_results)],
                "db_results": db_results,
                "filenames": [os.path.basename(p) for p in state["images"]]
            }
        except Exception as e:
            logger.error(f"[batch] 批量检测失败: {str(e)}")
            return {"results": [f"批量检测失败: {str(e)}"]}

    def _aggregate_results_node(self, state: AnomalyDetectionState) -> dict:
        """聚合结果节点"""
        logger.info(f"[aggregate_results] 聚合 {len(state['results'])} 条结果")

        if not state['results']:
            return {"final_result": "未检测到任何结果"}

        if len(state['results']) == 1:
            final_result = state['results'][0]
        else:
            final_result = "\n---\n".join(state['results'])

        # 传递数据库结果和文件名
        return {
            "final_result": final_result,
            "db_results": state.get("db_results", [final_result]),
            "filenames": state.get("filenames", [])
        }

    def _free_qa_reason_node(self, state: FreeQAState) -> dict:
        """自由问答：推理并调用VLM回答"""
        query = state.get("query", "")
        images = state.get("images", [])

        logger.info(f"[free_qa/reason] 分析问题: {query}")

        if not images:
            return {"response": "请先上传图片"}

        try:
            response = visual_qa.invoke({
                "image_path": images[0],
                "question": query
            })
            return {"response": response}
        except Exception as e:
            logger.error(f"[free_qa] 问答失败: {str(e)}")
            return {"response": f"问答失败: {str(e)}"}

    def _free_qa_aggregate_node(self, state: FreeQAState) -> dict:
        """自由问答：聚合节点"""
        return {"response": state.get("response", "已完成问答")}

    def detect(self, image_paths: list[str], mode: Literal["classify", "detailed", "batch", "free_qa"] = None, query: str = None) -> str:
        """
        执行异常检测

        参数:
            image_paths: 图像文件路径列表
            mode: 检测模式 - classify(分类)/detailed(详细)/batch(批量)/free_qa(自由问答)
            query: 用户的问题/查询

        返回:
            检测结果
        """
        if mode is None:
            mode = self.mode

        # 复制图片到历史目录并记录
        history_paths = []
        for image_path in image_paths:
            try:
                new_path, original_filename = self._copy_to_history(image_path)
                history_paths.append((new_path, original_filename))
            except Exception as e:
                logger.error(f"[history] 保存历史图片失败 {image_path}: {str(e)}")
                history_paths.append((image_path, os.path.basename(image_path)))

        # 自由问答模式
        if mode == "free_qa":
            if not query:
                return "请输入您的问题"

            try:
                result = visual_qa.invoke({
                    "image_path": image_paths[0],
                    "question": query
                })
                final_result = result
            except Exception as e:
                logger.error(f"[free_qa] 问答失败: {str(e)}")
                final_result = f"问答失败: {str(e)}"

            for (history_path, original_filename) in history_paths:
                try:
                    save_detection_record(history_path, original_filename, final_result, mode)
                except Exception as e:
                    logger.error(f"[history] 保存检测记录失败: {str(e)}")

            return final_result

        # 检测模式
        initial_state = AnomalyDetectionState(
            images=image_paths,
            results=[],
            mode=mode,
            query=query or "",
            final_result="",
            db_results=[],
            filenames=[]
        )

        result = self.graph.invoke(initial_state)
        final_result = result.get("final_result", "")
        db_results = result.get("db_results", [])
        filenames = result.get("filenames", [])

        # 保存每个图片的结果到数据库（不保存文件名）
        for i, (history_path, original_filename) in enumerate(history_paths):
            try:
                # 优先使用 db_results 中的纯结果，如果没有则用 final_result
                if i < len(db_results):
                    db_result = db_results[i]
                else:
                    db_result = final_result
                save_detection_record(history_path, original_filename, db_result, mode)
            except Exception as e:
                logger.error(f"[history] 保存检测记录失败: {str(e)}")

        return final_result

    def detect_single(self, image_path: str, mode: Literal["classify", "detailed"] = "classify") -> str:
        """检测单张图像"""
        return self.detect([image_path], mode=mode)

    def execute_stream(self, query: str, image_paths: list[str] = None):
        """流式执行接口（兼容现有接口）"""
        if image_paths is None or len(image_paths) == 0:
            yield "请提供要检测的图像路径。"
            return

        result = self.detect(image_paths, query=query)
        yield result


# 便捷函数
def classify_detect(image_path: str) -> str:
    """分类检测单张图像"""
    agent = VisionAnomalyAgent()
    return agent.detect([image_path], mode="classify")


def detailed_detect(image_path: str) -> str:
    """详细检测单张图像"""
    agent = VisionAnomalyAgent()
    return agent.detect([image_path], mode="detailed")


def batch_detect(image_paths: list[str]) -> str:
    """批量检测多张图像"""
    agent = VisionAnomalyAgent()
    return agent.detect(image_paths, mode="batch")


if __name__ == '__main__':
    agent = VisionAnomalyAgent()

    print("=== 分类检测测试 ===")
    result = agent.detect([r"test.jpg"], mode="classify")
    print(result)
