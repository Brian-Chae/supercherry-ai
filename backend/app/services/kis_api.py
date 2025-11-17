import httpx
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from app.config import settings
from app.models.kis_token import KISToken
from app.models.trading_account import TradingAccount
from app.constants import Timeframe
import hashlib
import base64
import json
import logging

logger = logging.getLogger(__name__)


class KISAPIClient:
    def __init__(self, trading_account: TradingAccount, db: Session):
        self.trading_account = trading_account
        self.db = db
        self.base_url = settings.KIS_BASE_URL
        
        # TradingAccount의 app_key/app_secret이 있으면 사용, 없으면 .env 값 사용
        self.app_key = trading_account.app_key or settings.KIS_APP_KEY
        self.app_secret = trading_account.app_secret or settings.KIS_APP_SECRET
        
        # 둘 다 없으면 에러
        if not self.app_key or not self.app_secret:
            raise ValueError(
                "KIS API 인증 정보가 없습니다. "
                "TradingAccount에 app_key/app_secret을 설정하거나 "
                ".env 파일에 KIS_APP_KEY/KIS_APP_SECRET을 설정해주세요."
            )
    
    @staticmethod
    def _parse_account_number(account_number: str) -> tuple[str, str]:
        """계좌번호를 CANO와 ACNT_PRDT_CD로 파싱
        
        Args:
            account_number: 계좌번호 (8자리 또는 10자리 이상)
        
        Returns:
            (cano, acnt_prdt_cd) 튜플
        """
        account_number = account_number.strip()
        if len(account_number) < 8:
            raise ValueError(f"Invalid account number length: {len(account_number)}. Expected at least 8 characters.")
        
        # 계좌번호를 CANO(앞 8자리)와 ACNT_PRDT_CD(뒤 2자리)로 분리
        # 8자리: CANO=전체, ACNT_PRDT_CD="01" (기본값)
        # 10자리 이상: CANO=앞8자리, ACNT_PRDT_CD=뒤2자리
        if len(account_number) == 8:
            cano = account_number
            acnt_prdt_cd = "01"  # 기본값
        elif len(account_number) >= 10:
            cano = account_number[:8]
            acnt_prdt_cd = account_number[8:10]
        else:
            # 9자리인 경우 (드물지만)
            cano = account_number[:8]
            acnt_prdt_cd = account_number[8:] if len(account_number) > 8 else "01"
        
        return cano, acnt_prdt_cd
    
    def _get_or_refresh_token(self) -> str:
        """토큰을 가져오거나 갱신합니다."""
        # DB에서 최신 토큰 조회
        kis_token = self.db.query(KISToken).filter(
            KISToken.trading_account_id == self.trading_account.id
        ).order_by(KISToken.issued_at.desc()).first()
        
        # 토큰이 있고 유효한지 확인
        if kis_token:
            issued_time = kis_token.issued_at
            expires_at = issued_time + timedelta(seconds=kis_token.expires_in)
            now = datetime.now(timezone.utc)
            
            # 만료 5분 전이면 갱신
            if now < expires_at - timedelta(minutes=5):
                return kis_token.access_token
        
        # 새 토큰 발급
        return self._issue_new_token()
    
    def _issue_new_token(self) -> str:
        """새로운 Access Token을 발급합니다."""
        url = f"{self.base_url}/oauth2/tokenP"
        
        headers = {
            "content-type": "application/json"
        }
        
        data = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        
        try:
            with httpx.Client() as client:
                response = client.post(url, headers=headers, json=data)
                
                # 응답 상태 확인
                if response.status_code != 200:
                    error_text = response.text
                    logger.error(f"KIS API token request failed: {response.status_code} - {error_text}")
                    
                    # JSON 응답 파싱 시도
                    try:
                        error_data = response.json()
                        error_description = error_data.get("error_description", error_data.get("message", "Unknown error"))
                        error_code = error_data.get("error_code", "")
                        
                        if error_code == "EGW00103":
                            error_msg = f"유효하지 않은 AppKey입니다. (에러 코드: {error_code})"
                        else:
                            error_msg = f"{error_description} (에러 코드: {error_code})" if error_code else error_description
                        
                        raise Exception(
                            f"KIS API 인증 실패: {error_msg}. "
                            f"app_key와 app_secret을 확인해주세요."
                        )
                    except (json.JSONDecodeError, ValueError):
                        # JSON 파싱 실패 시 원본 텍스트 사용
                        raise Exception(
                            f"KIS API 토큰 발급 실패: {response.status_code} - {error_text}. "
                            f"app_key와 app_secret을 확인해주세요."
                        )
                
                token_data = response.json()
                
                # 응답에 에러가 있는지 확인
                if "access_token" not in token_data:
                    error_msg = token_data.get("error_description") or token_data.get("message", "Unknown error")
                    error_code = token_data.get("error_code", "")
                    logger.error(f"KIS API token response error: {token_data}")
                    raise Exception(
                        f"KIS API 토큰 응답 오류: {error_msg}" + 
                        (f" (에러 코드: {error_code})" if error_code else "")
                    )
            
            # DB에 토큰 저장
            kis_token = KISToken(
                trading_account_id=self.trading_account.id,
                access_token=token_data["access_token"],
                token_type=token_data.get("token_type", "Bearer"),
                expires_in=token_data.get("expires_in", 86400)
            )
            self.db.add(kis_token)
            self.db.commit()
            
            logger.info(f"KIS API token issued successfully for trading_account_id={self.trading_account.id}")
            return token_data["access_token"]
            
        except httpx.HTTPStatusError as e:
            error_text = e.response.text if e.response else "No response"
            logger.error(f"HTTP error during token issuance: {e.response.status_code} - {error_text}")
            raise Exception(
                f"KIS API token request failed: {e.response.status_code} - {error_text}. "
                f"Please verify your app_key and app_secret are correct."
            )
        except httpx.RequestError as e:
            logger.error(f"Request error during token issuance: {str(e)}")
            raise Exception(f"Failed to connect to KIS API: {str(e)}")
        except Exception as e:
            logger.exception(f"Unexpected error during token issuance: {e}")
            raise
    
    def _generate_hashkey(self, data: Dict[str, Any]) -> str:
        """해시키를 생성합니다."""
        data_str = json.dumps(data, separators=(',', ':'))
        hash_input = data_str.encode('utf-8')
        hash_output = hashlib.sha256(hash_input).digest()
        hashkey = base64.b64encode(hash_output).decode('utf-8')
        return hashkey
    
    def _get_headers(self, tr_id: str, use_hash: bool = False, hash_data: Optional[Dict] = None) -> Dict[str, str]:
        """API 요청 헤더를 생성합니다."""
        access_token = self._get_or_refresh_token()
        
        headers = {
            "content-type": "application/json",
            "authorization": f"Bearer {access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": tr_id
        }
        
        if use_hash and hash_data:
            headers["hashkey"] = self._generate_hashkey(hash_data)
        
        return headers
    
    def get_current_price(self, symbol: str, market_code: str = "J") -> Dict[str, Any]:
        """현재가를 조회합니다."""
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
        tr_id = "FHKST01010100"
        
        params = {
            "FID_COND_MRKT_DIV_CODE": market_code,  # J: 주식, Q: 코스닥
            "FID_INPUT_ISCD": symbol
        }
        
        headers = self._get_headers(tr_id)
        
        with httpx.Client() as client:
            response = client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()
    
    def get_balance(self, account_number: str) -> Dict[str, Any]:
        """계좌 잔고를 조회합니다."""
        # 계좌번호 파싱
        cano, acnt_prdt_cd = self._parse_account_number(account_number)
        
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/inquire-balance"
        tr_id = "TTTC8434R"  # 주식 잔고조회
        
        params = {
            "CANO": cano,
            "ACNT_PRDT_CD": acnt_prdt_cd,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "01",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": ""
        }
        
        headers = self._get_headers(tr_id, use_hash=True, hash_data=params)
        
        try:
            with httpx.Client() as client:
                response = client.get(url, headers=headers, params=params)
                response.raise_for_status()
                result = response.json()
                
                # KIS API 응답 에러 확인
                if result.get("rt_cd") != "0":
                    error_msg = result.get("msg1", "Unknown error")
                    raise Exception(f"KIS API error: {error_msg} (rt_cd: {result.get('rt_cd')})")
                
                return result
        except httpx.HTTPStatusError as e:
            raise Exception(f"HTTP error: {e.response.status_code} - {e.response.text}")
        except httpx.RequestError as e:
            raise Exception(f"Request error: {str(e)}")
    
    def place_order(
        self,
        account_number: str,
        symbol: str,
        order_type: str,  # "01": 매도, "02": 매수
        quantity: int,
        price: Optional[int] = None,
        order_method: str = "00"  # "00": 지정가, "01": 시장가
    ) -> Dict[str, Any]:
        """주문을 실행합니다."""
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/order-cash"
        tr_id = "TTTC0802U"  # 주식 현금 매수 주문
        
        if order_type == "SELL":
            tr_id = "TTTC0801U"  # 주식 현금 매도 주문
            order_type_code = "01"
        else:
            order_type_code = "02"
        
        # 계좌번호 파싱
        cano, acnt_prdt_cd = self._parse_account_number(account_number)
        
        data = {
            "CANO": cano,
            "ACNT_PRDT_CD": acnt_prdt_cd,
            "PDNO": symbol,
            "ORD_DVSN": order_method,  # "00": 지정가, "01": 시장가
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(price) if price else "0"
        }
        
        headers = self._get_headers(tr_id, use_hash=True, hash_data=data)
        
        with httpx.Client() as client:
            response = client.post(url, headers=headers, json=data)
            response.raise_for_status()
            return response.json()
    
    def get_news(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """뉴스를 조회합니다."""
        # 한국투자증권 API의 뉴스 엔드포인트 사용
        # 실제 API 문서에 따라 구현 필요
        url = f"{self.base_url}/uapi/news"
        tr_id = "NEWS001"
        
        params = {}
        if symbol:
            params["symbol"] = symbol
        
        headers = self._get_headers(tr_id)
        
        with httpx.Client() as client:
            response = client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()
    
    def get_candles(
        self,
        symbol: str,
        timeframe: Timeframe,
        count: int = 100,
        market_code: str = "J",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """캔들 데이터를 조회합니다.
        
        Args:
            symbol: 종목 코드 (예: "069500")
            timeframe: 타임프레임 (1m, 5m, 15m, 1h, 1d 등)
            count: 조회할 캔들 개수 (기본값: 100)
            market_code: 시장 코드 (J: 주식, Q: 코스닥)
            start_date: 조회 시작일 (일봉만 지원, Optional)
            end_date: 조회 종료일 (일봉만 지원, Optional)
        
        Returns:
            OHLCV 데이터 리스트
            [
                {
                    "timestamp": datetime,
                    "open": float,
                    "high": float,
                    "low": float,
                    "close": float,
                    "volume": float
                },
                ...
            ]
        """
        # KIS API 분봉 차트 조회
        # 일봉은 다른 TR_ID 사용, 분봉은 FHKST03010200 사용
        if timeframe == Timeframe.ONE_DAY:
            # 일봉 차트 조회
            tr_id = "FHKST03010100"
            url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"
            
            # 날짜 범위 파라미터 설정
            date_1 = ""  # 조회 시작일 (YYYYMMDD)
            date_2 = ""  # 조회 종료일 (YYYYMMDD)
            
            if start_date:
                # datetime을 YYYYMMDD 형식으로 변환
                kst_start = start_date.astimezone(timezone(timedelta(hours=9)))
                date_1 = kst_start.strftime("%Y%m%d")
            
            if end_date:
                # datetime을 YYYYMMDD 형식으로 변환
                kst_end = end_date.astimezone(timezone(timedelta(hours=9)))
                date_2 = kst_end.strftime("%Y%m%d")
            
            params = {
                "FID_COND_MRKT_DIV_CODE": market_code,
                "FID_INPUT_ISCD": symbol,
                "FID_INPUT_DATE_1": date_1,  # 조회 시작일 (비어있으면 최신, YYYYMMDD 형식)
                "FID_INPUT_DATE_2": date_2,  # 조회 종료일 (비어있으면 최신, YYYYMMDD 형식)
                "FID_PERIOD_DIV_CODE": "D",  # 일봉
                "FID_ORG_ADJ_PRC": "0",  # 수정주가 여부 (0: 미수정, 1: 수정)
            }
        else:
            # 분봉 차트 조회 (주식당일분봉조회)
            # API 문서: https://apiportal.koreainvestment.com/apiservice-apiservice?/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice
            # TR_ID: FHKST03010200
            # 주의: 당일 분봉 데이터만 제공됩니다. (전일자 분봉 미제공)
            tr_id = "FHKST03010200"
            url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice"
            
            # Timeframe을 KIS API 분봉 코드로 변환
            # FID_ETC_CLS_CODE: 분봉 주기 코드 (추정)
            timeframe_map = {
                Timeframe.ONE_MIN: "01",      # 1분봉
                Timeframe.FIVE_MIN: "05",     # 5분봉
                Timeframe.FIFTEEN_MIN: "15",  # 15분봉
                Timeframe.ONE_HOUR: "60",     # 60분봉
            }
            
            # 분봉 주기 코드
            etc_cls_code = timeframe_map.get(timeframe, "05")  # 기본값: 5분봉
            
            # 현재 시간을 HHMMSS 형식으로 변환
            # FID_INPUT_HOUR_1: 입력 시간1 (10자리 또는 6자리)
            # 예시: 오전 10시에 113000 입력 시에 오전 10시~11시30분 사이의 데이터 조회
            # API 문서에는 10자리라고 명시되어 있지만, 예시는 6자리(HHMMSS) 형식
            # 일단 6자리 형식으로 시도 (실패 시 10자리로 재시도 가능)
            now = datetime.now(timezone.utc)
            # 한국 시간대 (UTC+9)로 변환
            kst_now = now.astimezone(timezone(timedelta(hours=9)))
            current_time_str = kst_now.strftime("%H%M%S")  # HHMMSS (6자리)
            
            # KIS API 분봉 차트 필수 파라미터
            params = {
                "FID_COND_MRKT_DIV_CODE": market_code,  # J:KRX, NX:NXT, UN:통합
                "FID_INPUT_ISCD": symbol,               # 종목코드 (12자리)
                "FID_INPUT_HOUR_1": current_time_str,   # 입력 시간1 (10자리)
                "FID_PW_DATA_INCU_YN": "Y",            # 과거 데이터 포함 여부 (Y/N)
                "FID_ETC_CLS_CODE": etc_cls_code,       # 기타 구분 코드 (분봉 주기)
            }
            
            # 1분봉은 당일 데이터만 제공되므로 제한적일 수 있음
            if timeframe == Timeframe.ONE_MIN:
                logger.info(
                    f"1분봉({symbol}) 조회: 당일 분봉 데이터만 제공됩니다. "
                    f"장 시작 전이면 빈 결과가 반환될 수 있습니다."
                )
        
        # 분봉 차트 조회는 hashkey가 필요할 수 있음
        # GET 요청이지만 파라미터를 body로 보내거나 hashkey를 추가해야 할 수 있음
        # 먼저 hashkey 없이 시도, 실패하면 hashkey 추가
        headers = self._get_headers(tr_id)
        
        # 디버깅: 요청 정보 로깅
        logger.info(f"KIS API request for {symbol} {timeframe.value}:")
        logger.info(f"  URL: {url}")
        logger.info(f"  TR_ID: {tr_id}")
        logger.info(f"  Params: {params}")
        logger.info(f"  Headers keys: {list(headers.keys())}")
        
        try:
            with httpx.Client() as client:
                # 먼저 hashkey 없이 시도
                response = client.get(url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                
                # 빈 응답이면 hashkey를 추가해서 재시도
                if not data.get("rt_cd") and not data.get("msg_cd") and not data.get("msg1") and not data.get("output") and not data.get("output2"):
                    logger.info("Empty response detected, retrying with hashkey...")
                    # hashkey 추가하여 재시도
                    headers_with_hash = self._get_headers(tr_id, use_hash=True, hash_data=params)
                    response = client.get(url, headers=headers_with_hash, params=params)
                    response.raise_for_status()
                    data = response.json()
                    logger.info(f"Retry response: {data}")
                    
                    # hashkey 추가해도 빈 응답이면 TR_ID나 파라미터 문제일 가능성 높음
                    if not data.get("rt_cd") and not data.get("msg_cd") and not data.get("msg1") and not data.get("output") and not data.get("output2"):
                        logger.warning(
                            f"KIS API 분봉 차트 조회 실패: TR_ID {tr_id}가 올바르지 않거나 "
                            f"파라미터 형식이 잘못되었을 수 있습니다. "
                            f"KIS API 문서를 확인하거나 다른 TR_ID를 시도해보세요."
                        )
                
                # 디버깅: 전체 응답 로깅
                logger.info(f"KIS API response status: {response.status_code}")
                logger.info(f"KIS API response for {symbol} {timeframe.value}: {data}")
                
                # 응답 파싱 및 변환
                rt_cd = data.get("rt_cd")
                
                # 빈 응답 체크 (rt_cd, msg_cd, msg1가 모두 비어있는 경우)
                if not rt_cd and not data.get("msg_cd") and not data.get("msg1"):
                    # 빈 응답은 API가 해당 TR_ID를 지원하지 않거나 파라미터 오류일 수 있음
                    error_msg = (
                        f"KIS API 빈 응답: TR_ID {tr_id}가 지원되지 않거나 파라미터가 잘못되었을 수 있습니다. "
                        f"응답: {data}"
                    )
                    logger.error(f"KIS API empty response for {symbol} {timeframe.value}: {error_msg}")
                    raise Exception(error_msg)
                
                if rt_cd and rt_cd != "0":
                    msg1 = data.get("msg1", data.get("msg", "Unknown error"))
                    msg_cd = data.get("msg_cd", data.get("msg_cd", ""))
                    error_msg = f"KIS API 에러 (rt_cd: {rt_cd}, msg_cd: {msg_cd}): {msg1}"
                    logger.error(f"KIS API error for {symbol} {timeframe.value}: {error_msg}")
                    logger.error(f"Full response: {data}")
                    raise Exception(error_msg)
                
                # output2 또는 output 확인
                output = data.get("output2") or data.get("output", [])
                if not output:
                    # 빈 리스트가 아닌 경우도 체크 (None 등)
                    if output is None:
                        error_msg = (
                            f"KIS API 응답에 output 데이터가 없습니다. "
                            f"TR_ID {tr_id}가 올바른지 확인하세요. 응답: {data}"
                        )
                        logger.error(f"KIS API no output for {symbol} {timeframe.value}: {error_msg}")
                        raise Exception(error_msg)
                    logger.warning(f"No output data for {symbol} {timeframe.value}")
                    return []
                
                candles = []
                
                for item in output[:count]:  # 요청한 개수만큼만
                    try:
                        # 일봉과 분봉의 응답 형식이 다름
                        if timeframe == Timeframe.ONE_DAY:
                            # 일봉 차트 응답 형식
                            # output2 필드: stck_bsop_date (영업일자 8자리), 시간 정보 없음
                            stck_bsop_date = item.get("stck_bsop_date", "")
                            
                            # 타임스탬프 파싱 (일봉은 날짜만 있음, 장 마감 시간 15:30:00으로 설정)
                            if stck_bsop_date:
                                # stck_bsop_date: YYYYMMDD (8자리)
                                timestamp = datetime.strptime(stck_bsop_date, "%Y%m%d")
                                # 장 마감 시간 15:30:00으로 설정
                                timestamp = timestamp.replace(hour=15, minute=30, second=0)
                                # 한국 시간대 (UTC+9)로 설정
                                timestamp = timestamp.replace(tzinfo=timezone(timedelta(hours=9)))
                            else:
                                timestamp = datetime.now(timezone(timedelta(hours=9)))
                            
                            # 일봉 API 필드명
                            candle = {
                                "timestamp": timestamp,
                                "open": float(item.get("stck_oprc", 0)),      # 주식 시가
                                "high": float(item.get("stck_hgpr", 0)),      # 주식 최고가
                                "low": float(item.get("stck_lwpr", 0)),       # 주식 최저가
                                "close": float(item.get("stck_clpr", 0)),     # 주식 종가 (일봉은 stck_clpr 사용)
                                "volume": float(item.get("acml_vol", 0)),     # 누적 거래량 (일봉은 acml_vol 사용)
                            }
                        else:
                            # 분봉 차트 응답 형식 (주식당일분봉조회)
                            # output2 필드: stck_bsop_date (영업일자 8자리), stck_cntg_hour (체결시간 6자리)
                            stck_bsop_date = item.get("stck_bsop_date", "")
                            stck_cntg_hour = item.get("stck_cntg_hour", "")
                            
                            # 타임스탬프 파싱
                            if stck_bsop_date and stck_cntg_hour:
                                # stck_bsop_date: YYYYMMDD (8자리)
                                # stck_cntg_hour: HHMMSS (6자리)
                                timestamp_str = stck_bsop_date + stck_cntg_hour
                                timestamp = datetime.strptime(timestamp_str, "%Y%m%d%H%M%S")
                                # 한국 시간대 (UTC+9)로 가정
                                timestamp = timestamp.replace(tzinfo=timezone(timedelta(hours=9)))
                            else:
                                timestamp = datetime.now(timezone(timedelta(hours=9)))
                            
                            # 분봉 API 필드명
                            candle = {
                                "timestamp": timestamp,
                                "open": float(item.get("stck_oprc", 0)),      # 주식 시가
                                "high": float(item.get("stck_hgpr", 0)),      # 주식 최고가
                                "low": float(item.get("stck_lwpr", 0)),       # 주식 최저가
                                "close": float(item.get("stck_prpr", 0)),     # 주식 현재가 (종가, 분봉은 stck_prpr 사용)
                                "volume": float(item.get("cntg_vol", 0)),     # 체결 거래량 (분봉은 cntg_vol 사용)
                            }
                        
                        candles.append(candle)
                    except (ValueError, KeyError, TypeError) as parse_error:
                        logger.warning(
                            f"Failed to parse candle data for {symbol} {timeframe.value}: "
                            f"{parse_error}. Item: {item}"
                        )
                        continue
                
                return candles
        except httpx.HTTPStatusError as e:
            error_msg = f"HTTP {e.response.status_code}: {e.response.text[:200]}"
            logger.error(f"HTTP error for {symbol} {timeframe.value}: {error_msg}")
            raise Exception(f"캔들 데이터 조회 실패: {error_msg}")
        except httpx.RequestError as e:
            error_msg = f"Request error: {str(e)}"
            logger.error(f"Request error for {symbol} {timeframe.value}: {error_msg}")
            raise Exception(f"캔들 데이터 조회 실패: {error_msg}")
        except Exception as e:
            # 기타 예외
            error_msg = f"{type(e).__name__}: {str(e)}"
            logger.error(f"Unexpected error for {symbol} {timeframe.value}: {error_msg}", exc_info=True)
            raise Exception(f"캔들 데이터 조회 실패: {error_msg}")

