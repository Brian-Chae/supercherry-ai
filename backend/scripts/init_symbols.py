"""기본 Symbol 데이터 초기화 스크립트

사용법:
    python -m app.scripts.init_symbols
    또는
    cd backend && python scripts/init_symbols.py
"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import SessionLocal
from app.services.symbol_service import SymbolService


def main():
    """기본 Symbol 등록"""
    db = SessionLocal()
    try:
        service = SymbolService(db)
        symbols = service.initialize_default_symbols()
        
        print(f"기본 Symbol {len(symbols)}개 등록 완료:")
        for symbol in symbols:
            print(f"  - {symbol.symbol}: {symbol.name} ({symbol.symbol_type.value})")
    except Exception as e:
        print(f"에러 발생: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

