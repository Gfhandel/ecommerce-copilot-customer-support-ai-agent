from typing import List
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.knowledge_base import ingestion, retriever
from app.modules.knowledge_base.repository import KnowledgeBaseRepository
from app.modules.knowledge_base.schemas import (
    DocumentUploadResponse,
    KnowledgeDocDTO,
    SearchChunkDTO,
)


class KnowledgeBaseService:
    """Domain service for knowledge base documents, ingestion, and search."""

    def __init__(self, repo: KnowledgeBaseRepository) -> None:
        self.repo = repo

    async def list_documents(self) -> List[KnowledgeDocDTO]:
        active_version = await self.repo.get_active_version()
        chunks = await self.repo.list_active_chunks(version=active_version)

        seen_docs: dict[str, KnowledgeDocDTO] = {}
        for c in chunks:
            if c.document_id not in seen_docs:
                seen_docs[c.document_id] = KnowledgeDocDTO(
                    id=c.document_id,
                    title=c.title,
                    version=c.version,
                    preview=c.content[:140] + "..." if len(c.content) > 140 else c.content,
                )
        return list(seen_docs.values())

    async def upload_document(
        self,
        document_id: str,
        title: str,
        content: str,
    ) -> DocumentUploadResponse:
        return await ingestion.ingest_document_atomic(
            document_id=document_id,
            title=title,
            content=content,
        )

    async def search(self, query: str, top_k: int = 5) -> List[SearchChunkDTO]:
        return await retriever.hybrid_search(query=query, top_k=top_k)


def get_kb_service(session: AsyncSession = Depends(get_db)) -> KnowledgeBaseService:
    """FastAPI dependency wiring AsyncSession -> KnowledgeBaseRepository -> KnowledgeBaseService."""
    return KnowledgeBaseService(KnowledgeBaseRepository(session))
