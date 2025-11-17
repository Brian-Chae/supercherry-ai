"""Pytest 설정 및 픽스처"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.config import settings


# 테스트용 데이터베이스 URL (실제 DB 사용 - 테스트 후 정리)
TEST_DATABASE_URL = settings.DATABASE_URL

# 테스트용 엔진 및 세션
test_engine = create_engine(TEST_DATABASE_URL)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    """테스트용 데이터베이스 세션 픽스처"""
    # 테이블 생성
    Base.metadata.create_all(bind=test_engine)
    
    # 세션 생성
    session = TestSessionLocal()
    
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        # 테이블 삭제 (선택적 - 테스트 간 격리를 위해)
        # Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def db():
    """get_db() 의존성 대체용 픽스처"""
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
