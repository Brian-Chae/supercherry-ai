from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from app.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.models.symbol import Symbol
from app.schemas.symbol import SymbolCreate, SymbolUpdate, SymbolResponse
from app.services.symbol_service import SymbolService
from app.constants import SymbolType
from app.exceptions import NotFoundError

router = APIRouter(prefix="/api/symbols", tags=["symbols"])


@router.get("", response_model=List[SymbolResponse])
def list_symbols(
    symbol_type: Optional[SymbolType] = Query(None, description="심볼 타입 필터"),
    is_active: Optional[bool] = Query(None, description="활성화 여부 필터"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Symbol 목록 조회"""
    service = SymbolService(db)
    symbols = service.list_symbols(symbol_type=symbol_type, is_active=is_active)
    return symbols


@router.post("", response_model=SymbolResponse, status_code=status.HTTP_201_CREATED)
def create_symbol(
    symbol_data: SymbolCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Symbol 등록"""
    service = SymbolService(db)
    
    # 중복 확인
    existing = service.get_symbol(symbol_data.symbol)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Symbol {symbol_data.symbol} already exists"
        )
    
    symbol = service.create_symbol(symbol_data)
    return symbol


@router.get("/{symbol}", response_model=SymbolResponse)
def get_symbol(
    symbol: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Symbol 상세 조회"""
    service = SymbolService(db)
    symbol_obj = service.get_symbol(symbol)
    
    if not symbol_obj:
        raise NotFoundError("Symbol")
    
    return symbol_obj


@router.put("/{symbol}", response_model=SymbolResponse)
def update_symbol(
    symbol: str,
    symbol_data: SymbolUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Symbol 수정"""
    service = SymbolService(db)
    symbol_obj = service.update_symbol(symbol, symbol_data)
    
    if not symbol_obj:
        raise NotFoundError("Symbol")
    
    return symbol_obj

