from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings

engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI 의존성 주입용 데이터베이스 세션 생성기"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """데이터베이스 세션 컨텍스트 매니저
    
    스케줄러나 배치 작업에서 사용하는 세션 관리자입니다.
    자동으로 커밋/롤백을 처리하고 예외 발생 시 롤백을 보장합니다.
    
    Usage:
        with get_db_session() as db:
            # 작업 수행
            pass
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

