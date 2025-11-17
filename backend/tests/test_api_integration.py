"""API 통합 테스트"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.database import SessionLocal
from app.models.user import User
from app.models.trading_account import TradingAccount
from app.models.symbol import Symbol
from app.services.auth_service import create_user, get_user_by_username
from app.schemas.user import UserCreate
from app.constants import SymbolType, Timeframe
import bcrypt

client = TestClient(app)


@pytest.fixture(scope="function")
def test_user(db_session: Session):
    """테스트용 사용자 생성"""
    # 기존 사용자 삭제
    db_session.query(User).filter(User.username == "testuser").delete()
    db_session.commit()
    
    # 새 사용자 생성
    user_data = UserCreate(
        email="test@example.com",
        username="testuser",
        password="testpassword123"
    )
    user = create_user(db_session, user_data)
    db_session.commit()
    return user


@pytest.fixture(scope="function")
def auth_headers(test_user):
    """인증 헤더 생성"""
    # 로그인
    response = client.post(
        "/api/auth/login",
        data={"username": "testuser", "password": "testpassword123"}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def test_symbol(db_session: Session):
    """테스트용 Symbol 생성"""
    symbol = Symbol(
        symbol="TEST001",
        name="Test Symbol",
        symbol_type=SymbolType.ETF,
        market="KRX",
        exchange="KRX",
        is_active=True
    )
    db_session.add(symbol)
    db_session.commit()
    return symbol


def test_health_check():
    """헬스 체크 테스트"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_symbols(auth_headers, test_symbol):
    """Symbol 목록 조회 API 테스트"""
    response = client.get("/api/symbols/", headers=auth_headers)
    assert response.status_code == 200
    symbols = response.json()
    assert isinstance(symbols, list)
    assert len(symbols) > 0


def test_get_symbol(auth_headers, test_symbol):
    """특정 Symbol 조회 API 테스트"""
    response = client.get(f"/api/symbols/{test_symbol.symbol}", headers=auth_headers)
    assert response.status_code == 200
    symbol = response.json()
    assert symbol["symbol"] == test_symbol.symbol
    assert symbol["name"] == test_symbol.name


def test_get_candles_no_data(auth_headers, test_symbol):
    """캔들 데이터 조회 API 테스트 (데이터 없음)"""
    response = client.get(
        f"/api/market/candles/{test_symbol.symbol}",
        headers=auth_headers,
        params={"timeframe": "5m", "limit": 10}
    )
    assert response.status_code == 200
    data = response.json()
    assert "candles" in data
    assert isinstance(data["candles"], list)


def test_get_trading_accounts(auth_headers, test_user, db_session: Session):
    """거래 계정 목록 조회 API 테스트"""
    # 테스트용 거래 계정 생성
    trading_account = TradingAccount(
        user_id=test_user.id,
        account_number="12345678",
        app_key="test_key",
        app_secret="test_secret",
        is_active=True
    )
    db_session.add(trading_account)
    db_session.commit()
    
    response = client.get("/api/trading-account", headers=auth_headers)
    assert response.status_code == 200
    accounts = response.json()
    assert isinstance(accounts, list)
    assert len(accounts) > 0

