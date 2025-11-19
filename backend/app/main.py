from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base
from app.api import auth, market, order, balance, news, strategy, system, trading_account, kis_test, symbol, llm, realtime
import logging

logger = logging.getLogger(__name__)

# 데이터베이스 테이블 생성 (연결 실패 시 무시)
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
except Exception as e:
    logger.warning(f"Failed to create database tables: {e}. Please ensure PostgreSQL is running and DATABASE_URL is correct.")

app = FastAPI(
    title="ETF 자동매매 시스템",
    description="한국투자증권 API를 이용한 ETF 자동매매 시스템",
    version="1.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API 라우터 등록
app.include_router(auth.router)
app.include_router(market.router)
app.include_router(order.router)
app.include_router(balance.router)
app.include_router(news.router)
app.include_router(strategy.router)
app.include_router(system.router)
app.include_router(trading_account.router)
app.include_router(symbol.router)
app.include_router(llm.router)
app.include_router(realtime.router)
app.include_router(kis_test.router)  # KIS API 테스트용


@app.get("/")
def root():
    return {"message": "ETF 자동매매 시스템 API"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.on_event("startup")
async def startup_event():
    """애플리케이션 시작 시 실행"""
    try:
        from app.services.batch_collector import get_batch_collector
        from app.database import get_db_session
        from app.services.system_settings_service import SystemSettingsService
        
        # DB에서 설정 조회
        with get_db_session() as db:
            settings_service = SystemSettingsService(db)
            enabled = settings_service.get_data_collection_enabled()
            
            if enabled:
                logger.info("Starting batch collector (enabled in DB settings)...")
            batch_collector = get_batch_collector()
            if enabled:
                batch_collector.start()
                logger.info("Batch collector started")
            else:
                logger.info("Batch collector is disabled in settings")
    except ImportError as e:
        logger.warning(f"Failed to import batch_collector: {e}. Data collection will be disabled.")
    except Exception as e:
        logger.warning(f"Failed to start batch collector: {e}. Data collection will be disabled.")
    
    # 일일 분석 스케줄러 시작
    try:
        from app.services.daily_analysis_scheduler import get_daily_analysis_scheduler
        
        logger.info("Starting daily analysis scheduler...")
        scheduler = get_daily_analysis_scheduler()
        scheduler.start()
        logger.info("Daily analysis scheduler started")
    except ImportError as e:
        logger.warning(f"Failed to import daily_analysis_scheduler: {e}. Daily analysis will be disabled.")
    except Exception as e:
        logger.warning(f"Failed to start daily analysis scheduler: {e}. Daily analysis will be disabled.")


@app.on_event("shutdown")
async def shutdown_event():
    """애플리케이션 종료 시 실행"""
    try:
        from app.services.batch_collector import get_batch_collector
        logger.info("Stopping batch collector...")
        batch_collector = get_batch_collector()
        if batch_collector.is_running:
            batch_collector.stop()
            logger.info("Batch collector stopped")
    except ImportError:
        pass  # 이미 import되지 않았으므로 무시
    except Exception as e:
        logger.warning(f"Error stopping batch collector: {e}")
    
    # 일일 분석 스케줄러 중지
    try:
        from app.services.daily_analysis_scheduler import get_daily_analysis_scheduler
        logger.info("Stopping daily analysis scheduler...")
        scheduler = get_daily_analysis_scheduler()
        if scheduler.is_running:
            scheduler.stop()
            logger.info("Daily analysis scheduler stopped")
    except ImportError:
        pass  # 이미 import되지 않았으므로 무시
    except Exception as e:
        logger.warning(f"Error stopping daily analysis scheduler: {e}")

