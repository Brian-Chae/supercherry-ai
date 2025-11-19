from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class SystemSettingsResponse(BaseModel):
    """시스템 설정 응답 스키마"""
    id: int
    key: str
    value_type: str
    value: Any
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda dt: dt.isoformat()
        }


class SystemSettingsUpdate(BaseModel):
    """시스템 설정 업데이트"""
    value: bool  # 데이터 수집 활성화 여부


class DataCollectionSettingsResponse(BaseModel):
    """데이터 수집 설정 응답"""
    enabled: bool
    status: str
    last_collection_time: Optional[datetime]
    registered_jobs: int


class GeminiAPIKeyUpdate(BaseModel):
    """Gemini API Key 업데이트"""
    api_key: str
    model: Optional[str] = None  # 선택적 모델명 변경


class GeminiAPIKeyResponse(BaseModel):
    """Gemini API Key 응답"""
    api_key_set: bool  # API Key가 설정되어 있는지 여부 (보안상 실제 Key는 반환하지 않음)
    model: str
    key_preview: Optional[str] = None  # 마스킹된 Key 미리보기 (예: "AIzaSy...xxxx")


class DailyAnalysisScheduleUpdate(BaseModel):
    """일일 분석 스케줄 시간 업데이트"""
    hour: int  # 0-23
    minute: int  # 0-59


class DailyAnalysisScheduleResponse(BaseModel):
    """일일 분석 스케줄 시간 응답"""
    hour: int
    minute: int
    is_running: bool  # 스케줄러 실행 여부
