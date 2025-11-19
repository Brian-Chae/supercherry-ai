"""거래 계정 데이터 재암호화 스크립트

기존에 저장된 거래 계정의 app_key와 app_secret을 
현재 ENCRYPTION_KEY로 재암호화합니다.

사용법:
    python scripts/reencrypt_trading_accounts.py
"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.orm import Session
from app.database import SessionLocal, engine
from app.models.trading_account import TradingAccount
from app.utils.encryption import is_encrypted, encrypt, decrypt
from app.utils.logger import get_logger

logger = get_logger(__name__)


def reencrypt_trading_accounts():
    """모든 거래 계정의 app_key와 app_secret을 재암호화합니다."""
    db: Session = SessionLocal()
    
    try:
        # 모든 거래 계정 조회
        accounts = db.query(TradingAccount).all()
        
        if not accounts:
            logger.info("재암호화할 거래 계정이 없습니다.")
            return
        
        logger.info(f"총 {len(accounts)}개의 거래 계정을 확인합니다.")
        
        reencrypted_count = 0
        skipped_count = 0
        error_count = 0
        
        for account in accounts:
            try:
                needs_reencrypt = False
                
                # app_key 확인
                if account.app_key:
                    if is_encrypted(account.app_key):
                        try:
                            # 복호화 시도 - 성공하면 재암호화 필요 없음
                            decrypt(account.app_key)
                        except Exception:
                            # 복호화 실패 - 재암호화 필요
                            logger.warning(
                                f"거래 계정 {account.id}의 app_key 복호화 실패. "
                                "평문으로 저장되어 있거나 다른 키로 암호화되었습니다."
                            )
                            # 평문으로 간주하고 재암호화
                            needs_reencrypt = True
                    else:
                        # 평문으로 저장됨 - 암호화 필요
                        needs_reencrypt = True
                
                # app_secret 확인
                if account.app_secret:
                    if is_encrypted(account.app_secret):
                        try:
                            # 복호화 시도 - 성공하면 재암호화 필요 없음
                            decrypt(account.app_secret)
                        except Exception:
                            # 복호화 실패 - 재암호화 필요
                            logger.warning(
                                f"거래 계정 {account.id}의 app_secret 복호화 실패. "
                                "평문으로 저장되어 있거나 다른 키로 암호화되었습니다."
                            )
                            needs_reencrypt = True
                    else:
                        # 평문으로 저장됨 - 암호화 필요
                        needs_reencrypt = True
                
                if needs_reencrypt:
                    logger.info(f"거래 계정 {account.id} 재암호화 중...")
                    
                    # 현재 값 가져오기 (평문이거나 복호화 가능한 경우)
                    try:
                        current_key = account.get_app_key()
                        current_secret = account.get_app_secret()
                    except Exception as e:
                        logger.error(
                            f"거래 계정 {account.id}의 값을 가져올 수 없습니다: {e}. "
                            "수동으로 재입력이 필요할 수 있습니다."
                        )
                        error_count += 1
                        continue
                    
                    # 재암호화
                    account.set_app_key(current_key)
                    account.set_app_secret(current_secret)
                    
                    reencrypted_count += 1
                    logger.info(f"거래 계정 {account.id} 재암호화 완료")
                else:
                    skipped_count += 1
                    logger.debug(f"거래 계정 {account.id}는 이미 올바르게 암호화되어 있습니다.")
                    
            except Exception as e:
                logger.error(f"거래 계정 {account.id} 처리 중 오류 발생: {e}", exc_info=True)
                error_count += 1
                continue
        
        # 변경사항 커밋
        if reencrypted_count > 0:
            db.commit()
            logger.info(f"총 {reencrypted_count}개의 거래 계정이 재암호화되었습니다.")
        
        logger.info(
            f"재암호화 완료: {reencrypted_count}개 재암호화, "
            f"{skipped_count}개 건너뜀, {error_count}개 오류"
        )
        
    except Exception as e:
        db.rollback()
        logger.error(f"재암호화 중 오류 발생: {e}", exc_info=True)
        raise
    finally:
        db.close()


if __name__ == "__main__":
    try:
        reencrypt_trading_accounts()
        print("재암호화가 완료되었습니다.")
    except Exception as e:
        print(f"재암호화 실패: {e}")
        sys.exit(1)


