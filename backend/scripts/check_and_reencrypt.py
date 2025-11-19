#!/usr/bin/env python3
"""거래 계정 데이터 확인 및 재암호화 스크립트

기존에 저장된 거래 계정의 app_key와 app_secret을 확인하고,
필요시 현재 ENCRYPTION_KEY로 재암호화합니다.

사용법:
    python scripts/check_and_reencrypt.py
"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.trading_account import TradingAccount
from app.utils.encryption import is_encrypted, encrypt, decrypt
from app.utils.logger import get_logger

logger = get_logger(__name__)


def check_and_reencrypt():
    """모든 거래 계정의 app_key와 app_secret을 확인하고 재암호화합니다."""
    db: Session = SessionLocal()
    
    try:
        # 모든 거래 계정 조회
        accounts = db.query(TradingAccount).all()
        
        if not accounts:
            print("재암호화할 거래 계정이 없습니다.")
            return
        
        print(f"\n총 {len(accounts)}개의 거래 계정을 확인합니다.\n")
        print("=" * 80)
        
        reencrypted_count = 0
        skipped_count = 0
        error_count = 0
        
        for account in accounts:
            print(f"\n[거래 계정 ID: {account.id}]")
            print(f"  계좌번호: {account.account_number}")
            print(f"  사용자 ID: {account.user_id}")
            print(f"  활성 상태: {account.is_active}")
            
            needs_reencrypt = False
            app_key_status = ""
            app_secret_status = ""
            
            # app_key 확인
            if account.app_key:
                if is_encrypted(account.app_key):
                    try:
                        # 복호화 시도
                        decrypted_key = decrypt(account.app_key)
                        app_key_status = "✓ 암호화됨 (복호화 성공)"
                        print(f"  app_key: {app_key_status}")
                    except Exception as e:
                        # 복호화 실패
                        app_key_status = f"✗ 암호화됨 (복호화 실패: {str(e)[:50]})"
                        print(f"  app_key: {app_key_status}")
                        needs_reencrypt = True
                else:
                    # 평문으로 저장됨
                    app_key_status = "⚠ 평문으로 저장됨 (암호화 필요)"
                    print(f"  app_key: {app_key_status}")
                    needs_reencrypt = True
            else:
                app_key_status = "⚠ 비어있음"
                print(f"  app_key: {app_key_status}")
            
            # app_secret 확인
            if account.app_secret:
                if is_encrypted(account.app_secret):
                    try:
                        # 복호화 시도
                        decrypted_secret = decrypt(account.app_secret)
                        app_secret_status = "✓ 암호화됨 (복호화 성공)"
                        print(f"  app_secret: {app_secret_status}")
                    except Exception as e:
                        # 복호화 실패
                        app_secret_status = f"✗ 암호화됨 (복호화 실패: {str(e)[:50]})"
                        print(f"  app_secret: {app_secret_status}")
                        needs_reencrypt = True
                else:
                    # 평문으로 저장됨
                    app_secret_status = "⚠ 평문으로 저장됨 (암호화 필요)"
                    print(f"  app_secret: {app_secret_status}")
                    needs_reencrypt = True
            else:
                app_secret_status = "⚠ 비어있음"
                print(f"  app_secret: {app_secret_status}")
            
            if needs_reencrypt:
                print(f"\n  → 재암호화 필요!")
                
                try:
                    # 현재 값 가져오기
                    current_key = ""
                    current_secret = ""
                    
                    # app_key 처리
                    if account.app_key:
                        if is_encrypted(account.app_key):
                            try:
                                current_key = decrypt(account.app_key)
                            except:
                                # 복호화 실패 - 평문으로 간주
                                current_key = account.app_key
                        else:
                            current_key = account.app_key
                    
                    # app_secret 처리
                    if account.app_secret:
                        if is_encrypted(account.app_secret):
                            try:
                                current_secret = decrypt(account.app_secret)
                            except:
                                # 복호화 실패 - 평문으로 간주
                                current_secret = account.app_secret
                        else:
                            current_secret = account.app_secret
                    
                    # 재암호화
                    if current_key:
                        account.set_app_key(current_key)
                        print(f"    app_key 재암호화 완료")
                    
                    if current_secret:
                        account.set_app_secret(current_secret)
                        print(f"    app_secret 재암호화 완료")
                    
                    reencrypted_count += 1
                    print(f"  ✓ 거래 계정 {account.id} 재암호화 완료")
                    
                except Exception as e:
                    error_count += 1
                    print(f"  ✗ 거래 계정 {account.id} 재암호화 실패: {e}")
                    logger.error(f"거래 계정 {account.id} 재암호화 실패: {e}", exc_info=True)
            else:
                skipped_count += 1
                print(f"  → 이미 올바르게 암호화되어 있습니다.")
            
            print("-" * 80)
        
        # 변경사항 커밋
        if reencrypted_count > 0:
            db.commit()
            print(f"\n✓ 총 {reencrypted_count}개의 거래 계정이 재암호화되었습니다.")
        else:
            print(f"\n→ 재암호화가 필요한 계정이 없습니다.")
        
        print(f"\n요약:")
        print(f"  - 재암호화: {reencrypted_count}개")
        print(f"  - 건너뜀: {skipped_count}개")
        print(f"  - 오류: {error_count}개")
        print("=" * 80)
        
    except Exception as e:
        db.rollback()
        print(f"\n✗ 오류 발생: {e}")
        logger.error(f"재암호화 중 오류 발생: {e}", exc_info=True)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    try:
        check_and_reencrypt()
        print("\n작업이 완료되었습니다.")
    except Exception as e:
        print(f"\n작업 실패: {e}")
        sys.exit(1)


