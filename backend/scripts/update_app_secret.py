#!/usr/bin/env python3
"""app_secret 업데이트 스크립트

실제 KIS API app_secret으로 업데이트합니다.

사용법:
    # 환경 변수로 전달
    APP_SECRET="your-secret" python scripts/update_app_secret.py 1
    
    # 또는 스크립트 내에서 직접 수정
"""
import sys
import os
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.trading_account import TradingAccount


def update_app_secret(account_id: int, new_secret: str):
    """app_secret을 업데이트합니다."""
    if not new_secret:
        print("✗ app_secret이 제공되지 않았습니다.")
        print("  환경 변수 APP_SECRET을 설정하거나 스크립트를 수정하세요.")
        return False
    
    db: Session = SessionLocal()
    
    try:
        account = db.query(TradingAccount).filter(TradingAccount.id == account_id).first()
        
        if not account:
            print(f"✗ 거래 계정 {account_id}를 찾을 수 없습니다.")
            return False
        
        print(f"\n[거래 계정 ID: {account_id}]")
        print(f"계좌번호: {account.account_number}")
        print(f"\napp_secret 업데이트 중...")
        
        # 업데이트
        account.set_app_secret(new_secret)
        
        # 검증
        try:
            test_secret = account.get_app_secret()
            if test_secret == new_secret:
                print(f"✓ app_secret이 성공적으로 업데이트되었습니다!")
                print(f"  검증: {test_secret[:20]}...")
            else:
                print(f"✗ 검증 실패: 값이 일치하지 않습니다.")
                db.rollback()
                return False
        except Exception as e:
            print(f"✗ 업데이트 후 검증 실패: {e}")
            db.rollback()
            return False
        
        # 커밋
        db.commit()
        print(f"\n✓ 거래 계정 {account_id}의 app_secret이 성공적으로 업데이트되었습니다.")
        return True
        
    except Exception as e:
        db.rollback()
        print(f"\n✗ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python scripts/update_app_secret.py <account_id> [app_secret]")
        print("  또는: APP_SECRET='your-secret' python scripts/update_app_secret.py <account_id>")
        sys.exit(1)
    
    account_id = int(sys.argv[1])
    
    # app_secret 가져오기
    if len(sys.argv) >= 3:
        new_secret = sys.argv[2]
    else:
        new_secret = os.getenv("APP_SECRET", "")
    
    if not new_secret:
        print("✗ app_secret이 제공되지 않았습니다.")
        print("\n다음 중 하나의 방법으로 제공하세요:")
        print("  1. 환경 변수: APP_SECRET='your-secret' python scripts/update_app_secret.py 1")
        print("  2. 인자로 전달: python scripts/update_app_secret.py 1 'your-secret'")
        print("  3. 스크립트를 수정하여 직접 입력")
        sys.exit(1)
    
    success = update_app_secret(account_id, new_secret)
    sys.exit(0 if success else 1)


