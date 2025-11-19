"""시스템 설정 서비스"""
from typing import Optional, Any
from sqlalchemy.orm import Session
from app.models.system_settings import SystemSettings


class SystemSettingsService:
    """시스템 설정 관리 서비스"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """설정 값 조회"""
        setting = self.db.query(SystemSettings).filter(
            SystemSettings.key == key
        ).first()
        
        if setting:
            return setting.get_value()
        return default
    
    def set_setting(self, key: str, value: Any, value_type: str = "boolean", description: Optional[str] = None) -> SystemSettings:
        """설정 값 저장/업데이트"""
        setting = self.db.query(SystemSettings).filter(
            SystemSettings.key == key
        ).first()
        
        if setting:
            setting.set_value(value)
            if description:
                setting.description = description
        else:
            setting = SystemSettings(
                key=key,
                value_type=value_type,
                description=description
            )
            setting.set_value(value)
            self.db.add(setting)
        
        self.db.commit()
        self.db.refresh(setting)
        return setting
    
    def get_data_collection_enabled(self) -> bool:
        """데이터 수집 활성화 여부 조회"""
        return self.get_setting("data_collection_enabled", default=False)
    
    def set_data_collection_enabled(self, enabled: bool) -> SystemSettings:
        """데이터 수집 활성화 여부 설정"""
        return self.set_setting(
            key="data_collection_enabled",
            value=enabled,
            value_type="boolean",
            description="배치 데이터 수집기 자동 실행 여부"
        )
    
    def get_gemini_api_key(self) -> Optional[str]:
        """Gemini API Key 조회"""
        return self.get_setting("gemini_api_key", default=None)
    
    def set_gemini_api_key(self, api_key: str) -> SystemSettings:
        """Gemini API Key 설정"""
        return self.set_setting(
            key="gemini_api_key",
            value=api_key,
            value_type="string",
            description="Google Gemini API Key"
        )
    
    def get_gemini_model(self) -> str:
        """Gemini 모델명 조회"""
        return self.get_setting("gemini_model", default="gemini-2.5-pro")
    
    def set_gemini_model(self, model: str) -> SystemSettings:
        """Gemini 모델명 설정"""
        return self.set_setting(
            key="gemini_model",
            value=model,
            value_type="string",
            description="Google Gemini 모델명 (gemini-2.5-pro, gemini-2.5-flash 등)"
        )
    
    def get_daily_analysis_schedule_hour(self) -> int:
        """일일 분석 스케줄 시간(시) 조회"""
        return self.get_setting("daily_analysis_schedule_hour", default=18)
    
    def set_daily_analysis_schedule_hour(self, hour: int) -> SystemSettings:
        """일일 분석 스케줄 시간(시) 설정"""
        if not (0 <= hour <= 23):
            raise ValueError("시간은 0-23 사이의 값이어야 합니다.")
        return self.set_setting(
            key="daily_analysis_schedule_hour",
            value=hour,
            value_type="integer",
            description="일일 분석 자동 실행 시간(시) - 기본값: 18"
        )
    
    def get_daily_analysis_schedule_minute(self) -> int:
        """일일 분석 스케줄 시간(분) 조회"""
        return self.get_setting("daily_analysis_schedule_minute", default=0)
    
    def set_daily_analysis_schedule_minute(self, minute: int) -> SystemSettings:
        """일일 분석 스케줄 시간(분) 설정"""
        if not (0 <= minute <= 59):
            raise ValueError("분은 0-59 사이의 값이어야 합니다.")
        return self.set_setting(
            key="daily_analysis_schedule_minute",
            value=minute,
            value_type="integer",
            description="일일 분석 자동 실행 시간(분) - 기본값: 0"
        )

