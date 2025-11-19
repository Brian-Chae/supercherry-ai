"""애플리케이션 상수 및 Enum 정의

매직 넘버와 문자열을 상수화하여 코드 가독성과 유지보수성을 향상시킵니다.
"""
from enum import Enum


class OrderType(str, Enum):
    """주문 타입"""
    BUY = "BUY"
    SELL = "SELL"


class OrderMethod(str, Enum):
    """주문 방법"""
    MARKET = "MARKET"  # 시장가
    LIMIT = "LIMIT"    # 지정가


class OrderStatus(str, Enum):
    """주문 상태"""
    PENDING = "PENDING"      # 대기 중
    EXECUTED = "EXECUTED"    # 체결 완료
    CANCELLED = "CANCELLED"  # 취소됨
    PARTIAL = "PARTIAL"      # 부분 체결


class KISOrderTypeCode(str, Enum):
    """한국투자증권 API 주문 타입 코드"""
    SELL = "01"  # 매도
    BUY = "02"   # 매수


class KISOrderMethodCode(str, Enum):
    """한국투자증권 API 주문 방법 코드"""
    LIMIT = "00"   # 지정가
    MARKET = "01"  # 시장가


class KISTRID(str, Enum):
    """한국투자증권 API TR_ID 상수"""
    # 현재가 조회
    CURRENT_PRICE = "FHKST01010100"
    
    # 계좌 잔고 조회
    BALANCE = "TTTC8434R"
    
    # 주문
    ORDER_BUY = "TTTC0802U"   # 현금 매수 주문
    ORDER_SELL = "TTTC0801U"  # 현금 매도 주문
    
    # 뉴스
    NEWS = "NEWS001"


class MarketCode(str, Enum):
    """시장 코드"""
    STOCK = "J"    # 주식
    KOSDAQ = "Q"   # 코스닥


class Timeframe(str, Enum):
    """캔들 타임프레임"""
    ONE_MIN = "1m"
    FIVE_MIN = "5m"
    FIFTEEN_MIN = "15m"
    ONE_HOUR = "1h"
    FOUR_HOUR = "4h"
    ONE_DAY = "1d"
    ONE_WEEK = "1w"


class SymbolType(str, Enum):
    """심볼 타입"""
    ETF = "ETF"
    CRYPTO = "CRYPTO"
    STOCK = "STOCK"
    INDEX = "INDEX"


# Timeframe별 메타데이터 (수집 주기, 해석 방법)
TIMEFRAME_CONFIG = {
    Timeframe.ONE_MIN: {
        "collection_interval": 60,
        "description": "1분봉",
        "seconds": 60
    },
    Timeframe.FIVE_MIN: {
        "collection_interval": 300,
        "description": "5분봉",
        "seconds": 300
    },
    Timeframe.FIFTEEN_MIN: {
        "collection_interval": 900,
        "description": "15분봉",
        "seconds": 900
    },
    Timeframe.ONE_HOUR: {
        "collection_interval": 3600,
        "description": "1시간봉",
        "seconds": 3600
    },
    Timeframe.FOUR_HOUR: {
        "collection_interval": 14400,
        "description": "4시간봉",
        "seconds": 14400
    },
    Timeframe.ONE_DAY: {
        "collection_interval": 86400,
        "description": "일봉",
        "seconds": 86400
    },
    Timeframe.ONE_WEEK: {
        "collection_interval": 604800,
        "description": "주봉",
        "seconds": 604800
    },
}

# Timeframe별 시장 구조 분석 설정
# validity_days: 유효 기간 (일 단위), None이면 제한 없음
# validity_candles: 유효 기간 (캔들 개수), None이면 제한 없음
# lookback: 스윙 포인트 식별 시 양쪽으로 확인할 캔들 개수
TIMEFRAME_ANALYSIS_CONFIG = {
    Timeframe.ONE_MIN: {
        "validity_days": 1,  # 1일
        "validity_candles": 1440,  # 1일 = 1440분
        "lookback": 3,
        "description": "1분봉 분석 설정"
    },
    Timeframe.FIVE_MIN: {
        "validity_days": 3,  # 3일
        "validity_candles": 864,  # 3일 = 4320분 / 5분 = 864개
        "lookback": 4,
        "description": "5분봉 분석 설정"
    },
    Timeframe.FIFTEEN_MIN: {
        "validity_days": 7,  # 7일
        "validity_candles": 672,  # 7일 = 10080분 / 15분 = 672개
        "lookback": 5,
        "description": "15분봉 분석 설정"
    },
    Timeframe.ONE_HOUR: {
        "validity_days": 14,  # 14일
        "validity_candles": 336,  # 14일 = 336시간
        "lookback": 6,
        "description": "1시간봉 분석 설정"
    },
    Timeframe.FOUR_HOUR: {
        "validity_days": 30,  # 30일
        "validity_candles": 180,  # 30일 = 720시간 / 4시간 = 180개
        "lookback": 8,
        "description": "4시간봉 분석 설정"
    },
    Timeframe.ONE_DAY: {
        "validity_days": 60,  # 60일
        "validity_candles": 60,  # 60일 = 60개
        "lookback": 10,
        "description": "일봉 분석 설정"
    },
    Timeframe.ONE_WEEK: {
        "validity_days": 365,  # 52주 = 약 365일
        "validity_candles": 52,  # 52주 = 52개
        "lookback": 5,
        "description": "주봉 분석 설정"
    },
}


# 제한값 상수
class Limits:
    """애플리케이션 제한값 상수"""
    # 주문 관련
    MAX_ORDER_QUANTITY = 1_000_000  # 최대 주문 수량 (주)
    MAX_ORDER_PRICE = 100_000_000   # 최대 주문 가격 (원)
    
    # 사용자 관련
    MIN_USERNAME_LENGTH = 3
    MAX_USERNAME_LENGTH = 50
    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128
    
    # 계좌 관련
    MIN_ACCOUNT_NUMBER_LENGTH = 8
    MAX_ACCOUNT_NUMBER_LENGTH = 12
    
    # 페이징 관련
    DEFAULT_PAGE_SIZE = 100
    MAX_PAGE_SIZE = 1000
    
    # 캔들 조회 관련
    DEFAULT_CANDLE_LIMIT = 1000
    MAX_CANDLE_LIMIT = 10000


# ETF 심볼 상수
class ETFSymbols:
    """ETF 심볼 코드 상수"""
    KODEX_200 = "069500"  # KODEX 200
    KODEX_INVERSE = "114800"  # KODEX 200 인버스


# 장 마감 시간 상수
MARKET_CLOSE_HOUR = 15  # 장 마감 시간 (시)
MARKET_CLOSE_MINUTE = 30  # 장 마감 시간 (분)
