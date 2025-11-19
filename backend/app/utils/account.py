"""
계좌번호 처리 유틸리티 함수
"""
import re
from typing import Tuple


def normalize_account_number(account_number: str) -> str:
    """
    계좌번호를 정규화합니다.
    하이픈이나 공백을 제거하고 숫자만 추출합니다.
    
    Args:
        account_number: 계좌번호 (예: "12345678-01" 또는 "1234567801")
    
    Returns:
        정규화된 계좌번호 (예: "1234567801")
    
    Examples:
        >>> normalize_account_number("12345678-01")
        "1234567801"
        >>> normalize_account_number("1234567801")
        "1234567801"
    """
    if not account_number:
        raise ValueError("Account number cannot be empty")
    
    # 하이픈과 공백 제거
    normalized = re.sub(r'[-\s]', '', account_number)
    
    # 숫자만 남기기
    normalized = re.sub(r'[^\d]', '', normalized)
    
    if not normalized:
        raise ValueError("Account number must contain at least one digit")
    
    return normalized


def split_account_number(account_number: str) -> Tuple[str, str]:
    """
    계좌번호를 CANO(8자리)와 ACNT_PRDT_CD(2자리)로 분리합니다.
    
    Args:
        account_number: 정규화된 계좌번호 (10자리 숫자)
    
    Returns:
        (CANO, ACNT_PRDT_CD) 튜플
    
    Raises:
        ValueError: 계좌번호가 10자리가 아닌 경우
    
    Examples:
        >>> split_account_number("1234567801")
        ("12345678", "01")
    """
    normalized = normalize_account_number(account_number)
    
    if len(normalized) < 10:
        raise ValueError(f"Account number must be at least 10 digits, got {len(normalized)}")
    
    # 앞 8자리와 나머지로 분리
    cano = normalized[:8]
    acnt_prdt_cd = normalized[8:10] if len(normalized) >= 10 else normalized[8:]
    
    return cano, acnt_prdt_cd


