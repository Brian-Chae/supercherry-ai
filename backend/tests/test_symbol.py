"""Symbol 모델 및 서비스 테스트"""
import pytest
from sqlalchemy.orm import Session
from app.models.symbol import Symbol
from app.services.symbol_service import SymbolService
from app.schemas.symbol import SymbolCreate
from app.constants import SymbolType


def test_create_symbol(db_session: Session):
    """Symbol 생성 테스트"""
    service = SymbolService(db_session)
    
    symbol_data = SymbolCreate(
        symbol="TEST001",
        name="Test Symbol",
        symbol_type=SymbolType.ETF,
        market="KRX",
        exchange="KRX",
        is_active=True
    )
    
    symbol = service.create_symbol(symbol_data)
    
    assert symbol.symbol == "TEST001"
    assert symbol.name == "Test Symbol"
    assert symbol.symbol_type == SymbolType.ETF
    assert symbol.is_active is True


def test_get_symbol(db_session: Session):
    """Symbol 조회 테스트"""
    service = SymbolService(db_session)
    
    # Symbol 생성
    symbol_data = SymbolCreate(
        symbol="TEST002",
        name="Test Symbol 2",
        symbol_type=SymbolType.ETF,
        market="KRX",
        exchange="KRX"
    )
    service.create_symbol(symbol_data)
    
    # Symbol 조회
    symbol = service.get_symbol("TEST002")
    
    assert symbol is not None
    assert symbol.symbol == "TEST002"
    assert symbol.name == "Test Symbol 2"


def test_list_symbols(db_session: Session):
    """Symbol 목록 조회 테스트"""
    service = SymbolService(db_session)
    
    # 활성 Symbol 목록 조회
    symbols = service.list_symbols(is_active=True)
    
    assert isinstance(symbols, list)
    # 기본 Symbol이 등록되어 있어야 함
    assert len(symbols) >= 2  # KODEX200, KODEX 인버스


def test_get_or_create_symbol(db_session: Session):
    """Symbol 조회 또는 생성 테스트"""
    service = SymbolService(db_session)
    
    symbol_data = SymbolCreate(
        symbol="TEST003",
        name="Test Symbol 3",
        symbol_type=SymbolType.ETF,
        market="KRX",
        exchange="KRX"
    )
    
    # 첫 번째 호출: 생성
    symbol1 = service.get_or_create_symbol(symbol_data)
    assert symbol1.symbol == "TEST003"
    
    # 두 번째 호출: 조회 (생성되지 않음)
    symbol2 = service.get_or_create_symbol(symbol_data)
    assert symbol2.symbol == "TEST003"
    assert symbol1.symbol == symbol2.symbol

