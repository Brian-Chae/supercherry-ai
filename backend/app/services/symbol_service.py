from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.symbol import Symbol
from app.constants import SymbolType
from app.schemas.symbol import SymbolCreate, SymbolUpdate


class SymbolService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_symbol(self, symbol: str) -> Optional[Symbol]:
        """Symbol 조회"""
        return self.db.query(Symbol).filter(Symbol.symbol == symbol).first()
    
    def create_symbol(self, symbol_data: SymbolCreate) -> Symbol:
        """Symbol 생성"""
        symbol = Symbol(**symbol_data.model_dump())
        self.db.add(symbol)
        self.db.commit()
        self.db.refresh(symbol)
        return symbol
    
    def get_or_create_symbol(self, symbol_data: SymbolCreate) -> Symbol:
        """Symbol 조회 또는 생성"""
        symbol = self.get_symbol(symbol_data.symbol)
        if symbol:
            return symbol
        return self.create_symbol(symbol_data)
    
    def list_symbols(
        self,
        symbol_type: Optional[SymbolType] = None,
        is_active: Optional[bool] = None
    ) -> List[Symbol]:
        """Symbol 목록 조회"""
        query = self.db.query(Symbol)
        
        if symbol_type:
            query = query.filter(Symbol.symbol_type == symbol_type)
        
        if is_active is not None:
            query = query.filter(Symbol.is_active == is_active)
        
        return query.all()
    
    def update_symbol(self, symbol: str, symbol_data: SymbolUpdate) -> Optional[Symbol]:
        """Symbol 수정"""
        symbol_obj = self.get_symbol(symbol)
        if not symbol_obj:
            return None
        
        update_data = symbol_data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(symbol_obj, key, value)
        
        self.db.commit()
        self.db.refresh(symbol_obj)
        return symbol_obj
    
    def initialize_default_symbols(self) -> List[Symbol]:
        """기본 Symbol 자동 등록"""
        default_symbols = [
            SymbolCreate(
                symbol="069500",
                name="KODEX 200",
                symbol_type=SymbolType.ETF,
                market="KRX",
                exchange="KRX",
                is_active=True
            ),
            SymbolCreate(
                symbol="114800",
                name="KODEX 인버스",
                symbol_type=SymbolType.ETF,
                market="KRX",
                exchange="KRX",
                is_active=True
            ),
        ]
        
        created_symbols = []
        for symbol_data in default_symbols:
            symbol = self.get_or_create_symbol(symbol_data)
            created_symbols.append(symbol)
        
        return created_symbols

