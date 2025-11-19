from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import logging
from datetime import datetime
from app.database import get_db
from app.models.user import User
from app.models.trading_account import TradingAccount
from app.models.balance import Balance
from app.schemas.balance import BalanceResponse
from app.api.dependencies import get_current_user
from app.services.kis_api import KISAPIClient

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/balance", tags=["balance"])


@router.get("", response_model=list[BalanceResponse])
def get_balance(
    trading_account_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """계좌 잔고 조회"""
    # 거래 계정 확인
    trading_account = db.query(TradingAccount).filter(
        TradingAccount.id == trading_account_id,
        TradingAccount.user_id == current_user.id,
        TradingAccount.is_active == True
    ).first()
    
    if not trading_account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trading account not found"
        )
    
    try:
        client = KISAPIClient(trading_account, db)
        result = client.get_balance(trading_account.account_number)
        
        # KIS API 응답 확인
        if result.get("rt_cd") != "0":
            error_msg = result.get("msg1", "Unknown error")
            logger.error(f"KIS API error: {error_msg}, response: {result}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"KIS API error: {error_msg}"
            )
        
        # 결과를 BalanceResponse 모델로 변환
        balances = []
        snapshot_time = datetime.now()

        if "output1" in result:
            for idx, item in enumerate(result["output1"]):
                try:
                    # Pydantic 응답 모델 직접 생성
                    balance = BalanceResponse(
                        id=idx,  # 임시 ID (실시간 조회이므로 DB 저장 안 함)
                        symbol=item.get("pdno", ""),
                        quantity=int(item.get("hldg_qty", 0)) if item.get("hldg_qty") else 0,
                        average_price=float(item.get("pchs_avg_pric", 0)) if item.get("pchs_avg_pric") else 0.0,
                        current_price=float(item.get("prpr", 0)) if item.get("prpr") else None,
                        total_value=float(item.get("evlu_amt", 0)) if item.get("evlu_amt") else None,
                        profit_loss=float(item.get("evlu_pfls_amt", 0)) if item.get("evlu_pfls_amt") else None,
                        profit_loss_rate=float(item.get("evlu_pfls_rt", 0)) if item.get("evlu_pfls_rt") else None,
                        snapshot_at=snapshot_time
                    )
                    balances.append(balance)
                except (ValueError, TypeError) as e:
                    logger.warning(f"Failed to parse balance item: {item}, error: {e}")
                    continue

        return balances
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Failed to get balance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get balance: {str(e)}"
        )

