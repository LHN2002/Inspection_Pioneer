from abc import ABC, abstractmethod
from typing import Optional

from langchain_core.embeddings import embeddings, Embeddings
from langchain_community.chat_models.tongyi import BaseChatModel, ChatTongyi
from utils.config_handler import agent_conf
from langchain_community.embeddings import DashScopeEmbeddings
import os

class BaseModelFactory(ABC):
    @abstractmethod
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        pass


class ChatModelFactory(BaseModelFactory):
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        return ChatTongyi(
            dashscope_api_key=os.getenv("DASHSCOPE_API_KEY") or agent_conf.get("dashscope_api_key"),
            model=agent_conf["chat_model_name"]
        )



class EmbeddingsFactory(BaseModelFactory):
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        return DashScopeEmbeddings(
            dashscope_api_key=os.getenv("DASHSCOPE_API_KEY") or agent_conf.get("dashscope_api_key"),
            model=agent_conf["embedding_model_name"]
        )




chat_model = ChatModelFactory().generator()
embedding_model = EmbeddingsFactory().generator()
