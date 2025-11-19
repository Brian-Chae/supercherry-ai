"""민감 정보 암호화 유틸리티

Fernet을 사용하여 민감한 정보를 암호화/복호화합니다.
암호화 키는 .env 파일의 ENCRYPTION_KEY에서 관리됩니다.
"""
import base64
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from app.config import settings


class EncryptionError(Exception):
    """암호화 관련 에러"""
    pass


def _get_encryption_key() -> bytes:
    """암호화 키를 가져옵니다.
    
    ENCRYPTION_KEY가 설정되어 있으면 사용하고,
    없으면 SECRET_KEY를 기반으로 생성합니다.
    
    Fernet 키는 base64로 인코딩된 문자열이므로, 
    Fernet.generate_key().decode()로 생성된 값을 그대로 사용합니다.
    """
    if settings.ENCRYPTION_KEY:
        # ENCRYPTION_KEY가 설정된 경우
        # Fernet.generate_key()는 base64로 인코딩된 44바이트 bytes를 반환
        # .decode()를 하면 base64 문자열이 됨 (예: "Pcg_5RTEShhr8_5kyFeSDorGPrJrS5rw9oUdBNteks8=")
        # Fernet은 이 base64 인코딩된 bytes를 받아야 함 (디코딩하지 않음!)
        if isinstance(settings.ENCRYPTION_KEY, bytes):
            # 이미 bytes인 경우 - 그대로 사용
            return settings.ENCRYPTION_KEY
        else:
            # 문자열인 경우 - base64 인코딩된 문자열을 bytes로 변환
            # 주의: 디코딩하지 않고 그대로 bytes로 변환해야 함!
            # Fernet 키는 base64로 인코딩된 32바이트 = 44자 문자열
            try:
                # base64 인코딩된 문자열을 그대로 bytes로 변환 (디코딩하지 않음)
                return settings.ENCRYPTION_KEY.encode('utf-8')
            except Exception as e:
                raise EncryptionError(
                    f"Invalid ENCRYPTION_KEY format. "
                    f"It should be a base64-encoded Fernet key. Error: {str(e)}"
                )
    else:
        # SECRET_KEY를 기반으로 키 생성 (개발용)
        if not settings.SECRET_KEY or settings.SECRET_KEY == "dev-secret-key-change-in-production":
            raise EncryptionError(
                "ENCRYPTION_KEY must be set in .env file for encryption. "
                "Generate one using: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        
        # SECRET_KEY를 기반으로 Fernet 키 생성
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'etf_trading_salt',  # 프로덕션에서는 랜덤 salt 사용 권장
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(settings.SECRET_KEY.encode()))
        return key


def _get_fernet() -> Fernet:
    """Fernet 인스턴스를 생성합니다."""
    try:
        key = _get_encryption_key()
        # Fernet 키는 base64로 인코딩된 32바이트 = 44바이트
        # Fernet 클래스는 이 bytes를 직접 받아서 처리
        return Fernet(key)
    except Exception as e:
        raise EncryptionError(f"Failed to initialize encryption: {str(e)}")


def encrypt(plaintext: str) -> str:
    """평문을 암호화합니다.
    
    Args:
        plaintext: 암호화할 평문 문자열
        
    Returns:
        암호화된 문자열 (base64 인코딩)
        
    Raises:
        EncryptionError: 암호화 실패 시
    """
    if not plaintext:
        return ""
    
    try:
        fernet = _get_fernet()
        encrypted = fernet.encrypt(plaintext.encode())
        return encrypted.decode()
    except Exception as e:
        raise EncryptionError(f"Encryption failed: {str(e)}")


def decrypt(ciphertext: str) -> str:
    """암호문을 복호화합니다.
    
    Args:
        ciphertext: 복호화할 암호문 문자열
        
    Returns:
        복호화된 평문 문자열
        
    Raises:
        EncryptionError: 복호화 실패 시
    """
    if not ciphertext:
        return ""
    
    try:
        fernet = _get_fernet()
        decrypted = fernet.decrypt(ciphertext.encode())
        return decrypted.decode()
    except Exception as e:
        # 더 자세한 에러 정보 제공
        error_msg = str(e) if str(e) else type(e).__name__
        raise EncryptionError(f"Decryption failed: {error_msg}")


def is_encrypted(value: str) -> bool:
    """값이 암호화되어 있는지 확인합니다.
    
    Fernet 암호화된 값은 특정 패턴을 가집니다.
    """
    if not value:
        return False
    
    try:
        # base64 디코딩 시도
        decoded = base64.urlsafe_b64decode(value.encode())
        # Fernet 토큰은 최소 57바이트 (32바이트 키 + 16바이트 IV + 최소 9바이트 데이터)
        return len(decoded) >= 57
    except Exception:
        return False

