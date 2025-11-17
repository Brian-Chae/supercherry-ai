# ETF 자동매매 시스템 백엔드

한국투자증권 API를 이용한 ETF 자동매매 시스템의 백엔드 서버입니다.

## 설치 및 실행

### Poetry 사용 (권장)

```bash
# 의존성 설치
poetry install

# 서버 실행
poetry run uvicorn app.main:app --reload
```

### 기존 venv 사용

```bash
# 가상환경 활성화
source venv/bin/activate

# 의존성 설치
pip install -r requirements.txt

# 서버 실행
uvicorn app.main:app --reload
```

## 환경 변수

`.env` 파일을 생성하여 다음 변수들을 설정하세요:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/etf_trading
SECRET_KEY=your-secret-key-here
KIS_APP_KEY=your-app-key
KIS_APP_SECRET=your-app-secret
```

## 데이터베이스 마이그레이션

```bash
# 마이그레이션 생성 (모델 변경 시)
alembic revision --autogenerate -m "description"

# 마이그레이션 실행
alembic upgrade head

# 마이그레이션 되돌리기
alembic downgrade -1
```

## 기본 Symbol 초기화

```bash
# 기본 Symbol 등록 (KODEX200, KODEX 인버스)
cd backend
python scripts/init_symbols.py
```

## API 문서

서버 실행 후 `http://localhost:8000/docs`에서 Swagger UI를 통해 API 문서를 확인할 수 있습니다.

## Phase 1 Week 1 완료 기능

- ✅ Symbol 및 Candle 데이터 모델
- ✅ Timeframe 및 SymbolType Enum
- ✅ KIS API 캔들 데이터 조회
- ✅ 유연한 캔들 데이터 조회 API (최신 N개, 특정일 기준, 기간 조회)
- ✅ 배치 데이터 수집기 (APScheduler)
- ✅ Symbol 관리 API

