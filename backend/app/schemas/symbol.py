from pydantic import BaseModel
from datetime import datetime
from app.constants import SymbolType


class SymbolBase(BaseModel):
    symbol: str
    name: str
    symbol_type: SymbolType
    market: str
    exchange: str
    is_active: bool = True


class SymbolCreate(SymbolBase):
    pass


class SymbolUpdate(BaseModel):
    name: str | None = None
    symbol_type: SymbolType | None = None
    market: str | None = None
    exchange: str | None = None
    is_active: bool | None = None


class SymbolResponse(SymbolBase):
    created_at: datetime
    updated_at: datetime | None = None
    
    class Config:
        from_attributes = True

