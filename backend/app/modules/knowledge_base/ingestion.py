import hashlib
import re
from typing import Dict, List
from fastembed import TextEmbedding

from app.core.config import settings
from app.core.database import get_session
from app.modules.knowledge_base.models import KBChunk
from app.modules.knowledge_base.repository import KnowledgeBaseRepository
from app.modules.knowledge_base.schemas import DocumentUploadResponse

_embedding_model: TextEmbedding | None = None


def get_embedding_model() -> TextEmbedding:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = TextEmbedding(model_name=settings.EMBEDDING_MODEL_NAME)
    return _embedding_model


def chunk_text(text: str, max_chunk_chars: int = 500) -> List[str]:
    """Split text into semantically cohesive paragraph-based chunks."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks = []
    
    current_chunk = ""
    for para in paragraphs:
        if len(current_chunk) + len(para) + 2 <= max_chunk_chars:
            current_chunk = f"{current_chunk}\n\n{para}".strip()
        else:
            if current_chunk:
                chunks.append(current_chunk)
            if len(para) > max_chunk_chars:
                sentences = re.split(r"(?<=[.!?])\s+", para)
                sub_chunk = ""
                for s in sentences:
                    if len(sub_chunk) + len(s) + 1 <= max_chunk_chars:
                        sub_chunk = f"{sub_chunk} {s}".strip()
                    else:
                        if sub_chunk:
                            chunks.append(sub_chunk)
                        sub_chunk = s
                if sub_chunk:
                    chunks.append(sub_chunk)
                current_chunk = ""
            else:
                current_chunk = para
                
    if current_chunk:
        chunks.append(current_chunk)
        
    return chunks if chunks else [text.strip()]


async def ingest_document_atomic(
    document_id: str,
    title: str,
    content: str,
) -> DocumentUploadResponse:
    """Atomic ingestion with chunk SHA-256 deduplication and zero-downtime version swap."""
    from datetime import datetime, timezone

    async with get_session() as session:
        repo = KnowledgeBaseRepository(session)
        active_ver_rec = await repo.get_active_version_record()
        current_version = active_ver_rec.active_version if active_ver_rec else "v1"

        version_num = int(current_version.replace("v", "")) if current_version.startswith("v") else 1
        new_version = f"v{version_num + 1}"

        existing_chunks = await repo.list_all_chunks()

        hash_to_embedding: Dict[str, List[float]] = {}
        for chunk in existing_chunks:
            if chunk.chunk_hash and chunk.embedding is not None:
                hash_to_embedding[chunk.chunk_hash] = chunk.embedding

        chunks = chunk_text(content)
        new_records: List[KBChunk] = []
        texts_to_embed: List[str] = []
        indices_needing_embed: List[int] = []

        reused_count = 0
        new_embed_count = 0

        await repo.upsert_document(document_id=document_id, title=title)
        now = datetime.now(timezone.utc)

        for idx, chunk_text_content in enumerate(chunks):
            c_hash = hashlib.sha256(chunk_text_content.encode("utf-8")).hexdigest()
            chunk_id = f"{document_id}_{new_version}_c{idx:02d}"

            cached_emb = hash_to_embedding.get(c_hash)
            if cached_emb is not None:
                reused_count += 1
                record = KBChunk(
                    id=chunk_id,
                    document_id=document_id,
                    title=title,
                    content=chunk_text_content,
                    version=new_version,
                    chunk_hash=c_hash,
                    embedding=cached_emb,
                    created_at=now,
                )
            else:
                new_embed_count += 1
                record = KBChunk(
                    id=chunk_id,
                    document_id=document_id,
                    title=title,
                    content=chunk_text_content,
                    version=new_version,
                    chunk_hash=c_hash,
                    embedding=None,
                    created_at=now,
                )
                texts_to_embed.append(chunk_text_content)
                indices_needing_embed.append(idx)

            new_records.append(record)

        if texts_to_embed:
            model = get_embedding_model()
            generated_embeddings = list(model.embed(texts_to_embed))
            for local_idx, emb in enumerate(generated_embeddings):
                rec_idx = indices_needing_embed[local_idx]
                emb_list = [float(x) for x in emb]
                new_records[rec_idx].embedding = emb_list
                hash_to_embedding[new_records[rec_idx].chunk_hash] = emb_list

        await repo.save_version_with_chunks(
            new_version=new_version,
            chunks=new_records,
            active_ver_rec=active_ver_rec,
        )

        return DocumentUploadResponse(
            document_id=document_id,
            version=new_version,
            chunks_created=len(new_records),
            reused_embeddings=reused_count,
            new_embeddings=new_embed_count,
            active_version=new_version,
            message=f"Document '{title}' atomically ingested into version {new_version}.",
        )
