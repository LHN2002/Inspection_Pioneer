import logging
import os
import time
from utils.path_tool import get_abs_path

# 日志保存根目录

LOG_ROOT = get_abs_path("logs")

os.makedirs(LOG_ROOT, exist_ok=True)

# 日志的格式配置
DEFAULT_LOG_FORMAT = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
)


def get_logger(
        name: str = "agent",
        console_level: int = logging.INFO,
        file_level: int = logging.DEBUG,
        log_file=None,
) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    #避免重复添加Handler
    if logger.handlers:
        return logger

    # 控制台
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(DEFAULT_LOG_FORMAT)
    logger.addHandler(console_handler)

    #文件Handler
    if not log_file:
        current_time = time.strftime("%Y-%m-%d", time.localtime(time.time()))
        log_file = os.path.join(LOG_ROOT,f"{name}_{current_time}.log")
        file_hander = logging.FileHandler(log_file,encoding="utf-8")
        file_hander.setLevel(file_level)
        file_hander.setFormatter(DEFAULT_LOG_FORMAT)
        logger.addHandler(file_hander)
        return logger

#快捷获取日志器

logger = get_logger()

if __name__ == '__main__':
    logging.info("信息日志")
    logging.error("错误日志")
    logging.warning("警告日志")
    logging.debug("调试日志")



