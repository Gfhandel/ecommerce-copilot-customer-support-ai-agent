from typing import List
from fastapi import APIRouter, Depends
from app.core.deps import ERPDeps, get_erp_deps
from app.core.exceptions import RBACPermissionDenied
from app.modules.knowledge_base.schemas import (
    DocumentUploadRequest,
    DocumentUploadResponse,
    KnowledgeDocDTO,
    SearchChunkDTO,
)
from app.modules.knowledge_base.service import KnowledgeBaseService, get_kb_service

router = APIRouter(prefix="/documents", tags=["Knowledge Base"], dependencies=[Depends(get_erp_deps)])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    payload: DocumentUploadRequest,
    deps: ERPDeps = Depends(get_erp_deps),
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to upload knowledge base documents.")
    return await service.upload_document(
        document_id=payload.document_id,
        title=payload.title,
        content=payload.content,
    )


@router.get("", response_model=List[KnowledgeDocDTO])
async def list_documents(
    deps: ERPDeps = Depends(get_erp_deps),
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    return await service.list_documents()


@router.get("/search", response_model=List[SearchChunkDTO])
async def search_documents(
    query: str,
    deps: ERPDeps = Depends(get_erp_deps),
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    return await service.search(query=query, top_k=5)
