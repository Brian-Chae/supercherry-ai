from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.trading_account import TradingAccount
from app.api.dependencies import get_current_user
from app.services.system_settings_service import SystemSettingsService
from app.services.batch_collector import get_batch_collector
from app.schemas.system_settings import (
    DataCollectionSettingsResponse,
    SystemSettingsUpdate,
    SystemSettingsResponse,
    GeminiAPIKeyUpdate,
    GeminiAPIKeyResponse,
    DailyAnalysisScheduleResponse,
    DailyAnalysisScheduleUpdate
)
from app.services.daily_analysis_scheduler import get_daily_analysis_scheduler

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/status")
def get_system_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """시스템 상태 조회"""
    # 활성 거래 계정 수
    active_accounts = db.query(TradingAccount).filter(
        TradingAccount.user_id == current_user.id,
        TradingAccount.is_active == True
    ).count()
    
    # API 연결 상태 (간단한 체크)
    api_status = "connected" if active_accounts > 0 else "disconnected"
    
    return {
        "api_status": api_status,
        "active_accounts": active_accounts,
        "user_id": current_user.id
    }


@router.get("/data-collection", response_model=DataCollectionSettingsResponse)
def get_data_collection_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """데이터 수집 설정 조회"""
    settings_service = SystemSettingsService(db)
    enabled = settings_service.get_data_collection_enabled()
    
    collector = get_batch_collector()
    status_str = "running" if collector.is_running else "stopped"
    
    # 등록된 작업 수
    registered_jobs = len(collector.scheduler.get_jobs())
    
    return DataCollectionSettingsResponse(
        enabled=enabled,
        status=status_str,
        last_collection_time=None,  # TODO: 마지막 수집 시간 저장 기능 추가
        registered_jobs=registered_jobs
    )


@router.put("/data-collection", response_model=DataCollectionSettingsResponse)
def update_data_collection_settings(
    settings_update: SystemSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """데이터 수집 설정 업데이트 (ON/OFF)"""
    settings_service = SystemSettingsService(db)
    settings_service.set_data_collection_enabled(settings_update.value)
    
    # 배치 수집기 시작/중지
    collector = get_batch_collector()
    
    if settings_update.value:
        # 시작
        if not collector.is_running:
            try:
                collector.start()
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to start batch collector: {str(e)}"
                )
    else:
        # 중지
        if collector.is_running:
            collector.stop()
    
    # 현재 상태 반환
    status_str = "running" if collector.is_running else "stopped"
    registered_jobs = len(collector.scheduler.get_jobs())
    
    return DataCollectionSettingsResponse(
        enabled=settings_update.value,
        status=status_str,
        last_collection_time=None,
        registered_jobs=registered_jobs
    )


@router.get("/gemini-api-key", response_model=GeminiAPIKeyResponse)
def get_gemini_api_key(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Gemini API Key 설정 조회"""
    settings_service = SystemSettingsService(db)
    api_key = settings_service.get_gemini_api_key()
    model = settings_service.get_gemini_model()
    
    # 보안상 실제 Key는 반환하지 않고, 설정 여부와 미리보기만 반환
    key_preview = None
    if api_key:
        if len(api_key) > 8:
            key_preview = f"{api_key[:8]}...{api_key[-4:]}"
        else:
            key_preview = "***"
    
    return GeminiAPIKeyResponse(
        api_key_set=api_key is not None and len(api_key) > 0,
        model=model,
        key_preview=key_preview
    )


@router.put("/gemini-api-key", response_model=GeminiAPIKeyResponse)
def update_gemini_api_key(
    key_update: GeminiAPIKeyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Gemini API Key 설정 업데이트"""
    settings_service = SystemSettingsService(db)
    
    # API Key 저장
    settings_service.set_gemini_api_key(key_update.api_key)
    
    # 모델명도 업데이트 (제공된 경우)
    if key_update.model:
        settings_service.set_gemini_model(key_update.model)
    
    model = settings_service.get_gemini_model()
    
    # 보안상 실제 Key는 반환하지 않고, 미리보기만 반환
    key_preview = None
    if key_update.api_key:
        if len(key_update.api_key) > 8:
            key_preview = f"{key_update.api_key[:8]}...{key_update.api_key[-4:]}"
        else:
            key_preview = "***"
    
    return GeminiAPIKeyResponse(
        api_key_set=True,
        model=model,
        key_preview=key_preview
    )


@router.get("/daily-analysis-schedule", response_model=DailyAnalysisScheduleResponse)
def get_daily_analysis_schedule(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """일일 분석 스케줄 시간 조회"""
    settings_service = SystemSettingsService(db)
    hour = settings_service.get_daily_analysis_schedule_hour()
    minute = settings_service.get_daily_analysis_schedule_minute()
    
    scheduler = get_daily_analysis_scheduler()
    
    return DailyAnalysisScheduleResponse(
        hour=hour,
        minute=minute,
        is_running=scheduler.is_running
    )


@router.put("/daily-analysis-schedule", response_model=DailyAnalysisScheduleResponse)
def update_daily_analysis_schedule(
    schedule_update: DailyAnalysisScheduleUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """일일 분석 스케줄 시간 설정"""
    settings_service = SystemSettingsService(db)
    
    # 시간 설정 저장
    settings_service.set_daily_analysis_schedule_hour(schedule_update.hour)
    settings_service.set_daily_analysis_schedule_minute(schedule_update.minute)
    
    # 스케줄러 업데이트
    scheduler = get_daily_analysis_scheduler()
    if scheduler.is_running:
        scheduler._update_schedule()
    
    return DailyAnalysisScheduleResponse(
        hour=schedule_update.hour,
        minute=schedule_update.minute,
        is_running=scheduler.is_running
    )

