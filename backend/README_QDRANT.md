# Qdrant 벡터DB 설정 가이드

## Qdrant 설치 및 실행

### Docker를 사용한 실행 (권장)

```bash
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

### 로컬 설치

```bash
# macOS
brew install qdrant

# 또는 직접 다운로드
# https://github.com/qdrant/qdrant/releases
```

## 설정

`.env` 파일에 다음 설정을 추가할 수 있습니다 (선택사항):

```env
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=  # 필요시 설정
QDRANT_COLLECTION_NAME=trading_playbooks
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

## 플레이북 로드

Qdrant가 실행된 후 플레이북을 벡터DB에 로드:

```bash
cd backend
poetry run python scripts/load_playbooks.py
```

## 확인

Qdrant Web UI에서 확인:
- http://localhost:6333/dashboard

## 주의사항

- Qdrant가 실행되지 않아도 서버는 정상적으로 시작됩니다.
- 단, RAG 기능은 사용할 수 없습니다.
- Qdrant 연결 실패 시 경고 메시지만 출력하고 계속 진행합니다.

