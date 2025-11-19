#!/usr/bin/env python3
"""app_secret 수동 수정 스크립트

복호화 실패한 app_secret을 수동으로 재설정합니다.
"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.trading_account import TradingAccount
from app.utils.encryption import is_encrypted, decrypt, encrypt
from cryptography.fernet import InvalidToken

def fix_app_secret(account_id: int, new_secret: str = None):
    """app_secret을 수정합니다."""
    db: Session = SessionLocal()
    
    try:
        account = db.query(TradingAccount).filter(TradingAccount.id == account_id).first()
        
        if not account:
            print(f"거래 계정 {account_id}를 찾을 수 없습니다.")
            return
        
        print(f"\n[거래 계정 ID: {account.id}]")
        print(f"계좌번호: {account.account_number}")
        print(f"\n현재 app_secret 상태:")
        print(f"  길이: {len(account.app_secret) if account.app_secret else 0}")
        print(f"  암호화 여부: {is_encrypted(account.app_secret) if account.app_secret else False}")
        
        if account.app_secret:
            print(f"  첫 50자: {account.app_secret[:50]}")
            
            # 복호화 시도
            try:
                decrypted = decrypt(account.app_secret)
                print(f"  복호화 성공: {decrypted[:20]}...")
                print("\n✓ app_secret이 정상적으로 복호화됩니다. 수정이 필요하지 않습니다.")
                return
            except Exception as e:
                print(f"  복호화 실패: {e}")
                print(f"  에러 타입: {type(e).__name__}")
        
        # 새로운 secret이 제공되지 않으면 사용자에게 입력 요청
        if not new_secret:
            print("\n⚠ app_secret을 재설정해야 합니다.")
            print("새로운 app_secret을 입력하거나, 기존 값을 평문으로 저장하려면 Enter를 누르세요.")
            user_input = input("새 app_secret (또는 Enter로 건너뛰기): ").strip()
            
            if not user_input:
                print("건너뛰었습니다.")
                return
            
            new_secret = user_input
        
        # 재암호화
        print(f"\n재암호화 중...")
        account.set_app_secret(new_secret)
        
        # 검증
        try:
            test_decrypt = account.get_app_secret()
            print(f"✓ 재암호화 성공!")
            print(f"  검증: {test_decrypt[:20]}...")
        except Exception as e:
            print(f"✗ 재암호화 후 검증 실패: {e}")
            db.rollback()
            return
        
        # 커밋
        db.commit()
        print(f"\n✓ 거래 계정 {account.id}의 app_secret이 성공적으로 업데이트되었습니다.")
        
    except Exception as e:
        db.rollback()
        print(f"\n✗ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='app_secret 수정 스크립트')
    parser.add_argument('account_id', type=int, help='거래 계정 ID')
    parser.add_argument('--secret', type=str, help='새로운 app_secret (선택사항)')
    
    args = parser.parse_args()
    
    try:
        fix_app_secret(args.account_id, args.secret)
        print("\n작업이 완료되었습니다.")
    except Exception as e:
        print(f"\n작업 실패: {e}")
        sys.exit(1)


