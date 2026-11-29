from langchain_milvus import BM25BuiltInFunction, Milvus
from langchain_ollama import OllamaEmbeddings
from pymilvus import Function, FunctionType

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_store: Milvus | None = None


def get_embeddings() -> OllamaEmbeddings:
    return OllamaEmbeddings(model=settings.embedding.model, base_url=settings.embedding.base_url)


def get_vector_store() -> Milvus:
    """向量字段 + BM25 稀疏字段混合检索，中文分词交给 Milvus 内置分析器。"""
    global _store
    if _store is None:
        _store = Milvus(
            embedding_function=get_embeddings(),
            collection_name=settings.milvus.collection,
            connection_args={"uri": settings.milvus.uri},
            builtin_function=BM25BuiltInFunction(
                output_field_names="sparse",
                analyzer_params={"type": "chinese"},
            ),
            vector_field=["dense", "sparse"],
            auto_id=True,
            drop_old=False,
        )
        logger.info("Milvus 集合已加载", collection=settings.milvus.collection)
    return _store


def build_reranker(query: str) -> Function:
    """调用 dashscope 的 cross-encoder 重排模型，对粗召回结果重新打分。"""
    return Function(
        name="medical_semantic_ranker",
        input_field_names=["text"],
        function_type=FunctionType.RERANK,
        params={
            "reranker": "model",
            "provider": "ali",
            "model_name": settings.rag.rerank_model,
            "queries": [query],
            "max_client_batch_size": 5,
        },
    )


def close_vector_store() -> None:
    global _store
    if _store is not None:
        try:
            _store.client.close()
        except Exception:
            pass
        _store = None
