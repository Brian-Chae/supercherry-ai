"""벡터DB 서비스 (Qdrant)

트레이딩 플레이북 문서를 벡터DB에 저장하고 검색합니다.
"""
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from qdrant_client.http import models
from sentence_transformers import SentenceTransformer
from app.config import settings

logger = logging.getLogger(__name__)


class VectorDBService:
    """Qdrant 벡터DB 서비스"""
    
    def __init__(self):
        self.client = None
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.embedding_model = None
        self.embedding_dim = None
        self._initialized = False
        self._init_error = None
    
    def _initialize(self):
        """지연 초기화 - 실제 사용 시점에 모델 로드"""
        if self._initialized:
            return
        
        try:
            # Qdrant 클라이언트 초기화
            self.client = QdrantClient(
                url=settings.QDRANT_URL,
                api_key=settings.QDRANT_API_KEY if settings.QDRANT_API_KEY else None
            )
            
            # Embedding 모델 로드 (지연 초기화)
            logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
            try:
                import torch
                import os
                
                # 환경 변수 설정으로 메타 텐서 문제 방지
                # CUDA를 완전히 비활성화하여 CPU만 사용하도록 강제
                os.environ['CUDA_VISIBLE_DEVICES'] = ''  # GPU 비활성화
                os.environ['TRANSFORMERS_NO_ADVISORY_WARNINGS'] = '1'
                os.environ['TRANSFORMERS_OFFLINE'] = '0'
                
                # PyTorch가 CPU만 사용하도록 강제
                # 이렇게 하면 SentenceTransformer가 GPU를 감지하지 못하고 CPU만 사용
                if 'CUDA_VISIBLE_DEVICES' not in os.environ or os.environ['CUDA_VISIBLE_DEVICES'] == '':
                    # CUDA가 비활성화된 상태에서 모델 로드
                    logger.info("CUDA disabled, loading model on CPU only")
                
                logger.info("Loading model without device parameter to avoid meta tensor issue")
                
                # device 파라미터 없이 모델 로드
                # CUDA_VISIBLE_DEVICES를 비워두면 SentenceTransformer가 GPU를 감지하지 못하고 CPU만 사용
                self.embedding_model = SentenceTransformer(
                    settings.EMBEDDING_MODEL,
                    device='cpu'  # 명시적으로 CPU 지정
                )
                
                self.embedding_dim = self.embedding_model.get_sentence_embedding_dimension()
                logger.info(f"Model loaded successfully. Embedding dimension: {self.embedding_dim}")
            except Exception as model_error:
                logger.error(f"Failed to load embedding model: {model_error}")
                import traceback
                logger.error(traceback.format_exc())
                
                # 모델 로드 실패 시에도 서버는 계속 실행되도록 함
                # RAG 기능 없이도 LLM은 작동 가능
                self.embedding_model = None
                self.embedding_dim = 384  # 기본 차원
                logger.warning("Embedding model not available. RAG features will be disabled.")
                logger.warning("LLM functionality will still work, but without RAG context from playbooks.")
            
            # 컬렉션 초기화
            self._ensure_collection()
            
            self._initialized = True
            logger.info("VectorDBService initialized successfully")
        except Exception as e:
            self._init_error = str(e)
            logger.warning(f"Failed to initialize VectorDBService: {e}")
            logger.warning("Vector DB features will be disabled. Please ensure Qdrant is running and dependencies are installed correctly.")
            # 초기화 실패해도 서버는 계속 실행되도록 함
    
    def _ensure_collection(self):
        """컬렉션이 없으면 생성"""
        try:
            collections = self.client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name not in collection_names:
                logger.info(f"Creating Qdrant collection: {self.collection_name}")
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.embedding_dim,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Collection {self.collection_name} created successfully")
            else:
                logger.info(f"Collection {self.collection_name} already exists")
        except Exception as e:
            logger.warning(f"Failed to connect to Qdrant: {e}. Vector DB features will be disabled.")
            logger.warning("Please ensure Qdrant is running: docker run -p 6333:6333 qdrant/qdrant")
            # Qdrant가 없어도 서버는 시작되도록 예외를 발생시키지 않음
            # 대신 search/add 메서드에서 빈 결과 반환
    
    def embed_text(self, text: str) -> List[float]:
        """텍스트를 벡터로 변환"""
        if not self._initialized:
            self._initialize()
        
        if not self.embedding_model:
            logger.warning("Embedding model not available. Returning empty embedding.")
            return [0.0] * 384  # 기본 차원 (모델에 따라 다를 수 있음)
        
        try:
            embedding = self.embedding_model.encode(text, normalize_embeddings=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Failed to embed text: {e}")
            return [0.0] * 384
    
    def _string_to_id(self, document_id: str) -> int:
        """문자열 ID를 정수 ID로 변환 (Qdrant 요구사항)"""
        import hashlib
        # 문자열을 해시하여 정수로 변환
        hash_obj = hashlib.md5(document_id.encode())
        # 해시의 처음 8바이트를 정수로 변환 (부호 없는 정수)
        return int(hash_obj.hexdigest()[:16], 16) % (2**63)  # 64비트 정수 범위
    
    def add_document(
        self,
        document_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """문서를 벡터DB에 추가"""
        if not self._initialized:
            self._initialize()
        
        if not self.client or not self.embedding_model:
            logger.warning(f"Cannot add document {document_id}: VectorDB not initialized")
            return False
        
        try:
            embedding = self.embed_text(text)
            
            # 문자열 ID를 정수로 변환
            point_id = self._string_to_id(document_id)
            
            point = PointStruct(
                id=point_id,
                vector=embedding,
                payload={
                    "text": text,
                    "document_id": document_id,  # 원본 ID는 payload에 저장
                    **(metadata or {})
                }
            )
            
            self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            logger.info(f"Document {document_id} (ID: {point_id}) added to vector DB")
            return True
        except Exception as e:
            logger.warning(f"Failed to add document {document_id} (Qdrant may not be running): {e}")
            return False
    
    def search(
        self,
        query: str,
        limit: int = 5,
        score_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """유사한 문서 검색"""
        if not self._initialized:
            self._initialize()
        
        if not self.client or not self.embedding_model:
            logger.warning("Cannot search: VectorDB not initialized")
            return []
        
        try:
            query_vector = self.embed_text(query)
            
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold
            )
            
            return [
                {
                    "id": result.id,
                    "score": result.score,
                    "text": result.payload.get("text", ""),
                    "metadata": {k: v for k, v in result.payload.items() if k != "text"}
                }
                for result in results
            ]
        except Exception as e:
            logger.warning(f"Vector DB search failed (Qdrant may not be running): {e}")
            return []
    
    def delete_document(self, document_id: str) -> bool:
        """문서 삭제"""
        if not self._initialized:
            self._initialize()
        
        if not self.client:
            logger.warning(f"Cannot delete document {document_id}: VectorDB not initialized")
            return False
        
        try:
            # 문자열 ID를 정수로 변환
            point_id = self._string_to_id(document_id)
            
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.PointIdsList(
                    points=[point_id]
                )
            )
            logger.info(f"Document {document_id} (ID: {point_id}) deleted from vector DB")
            return True
        except Exception as e:
            logger.error(f"Failed to delete document {document_id}: {e}")
            return False
    
    def get_collection_info(self) -> Dict[str, Any]:
        """컬렉션 정보 조회"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": info.config.params.vectors.size,
                "points_count": info.points_count,
                "vectors_count": info.vectors_count
            }
        except Exception as e:
            logger.error(f"Failed to get collection info: {e}")
            return {}


def load_playbooks_to_vector_db(playbooks_dir: Path) -> int:
    """플레이북 문서를 벡터DB에 로드"""
    vector_db = VectorDBService()
    loaded_count = 0
    
    for file_path in playbooks_dir.glob("*.md"):
        if file_path.name == "README.md":
            continue
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            # 문서 ID는 파일명 기반
            document_id = file_path.stem
            
            # 메타데이터
            metadata = {
                "filename": file_path.name,
                "type": "playbook"
            }
            
            # 문서를 섹션별로 나누어 저장 (더 정확한 검색을 위해)
            sections = content.split("\n## ")
            for i, section in enumerate(sections):
                if not section.strip():
                    continue
                
                # 섹션 제목 추출
                lines = section.split("\n")
                section_title = lines[0] if lines else "Introduction"
                
                # 섹션 내용
                section_content = "\n".join(lines[1:]) if len(lines) > 1 else section
                
                # 섹션 ID
                section_id = f"{document_id}_section_{i}"
                
                # 전체 텍스트 (제목 + 내용)
                full_text = f"## {section_title}\n{section_content}"
                
                # 메타데이터에 섹션 정보 추가
                section_metadata = {
                    **metadata,
                    "section_title": section_title,
                    "section_index": i
                }
                
                if vector_db.add_document(section_id, full_text, section_metadata):
                    loaded_count += 1
            
            logger.info(f"Loaded playbook: {file_path.name}")
            
        except Exception as e:
            logger.error(f"Failed to load playbook {file_path.name}: {e}")
            continue
    
    return loaded_count

