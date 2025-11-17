"""시스템 설정 모델

시스템 전역 설정을 저장합니다 (배치 수집기 활성화 여부 등).
"""
from sqlalchemy import Column, Integer, Boolean, DateTime, String, JSON
from sqlalchemy.sql import func
from app.database import Base


class SystemSettings(Base):
    """시스템 설정 테이블
    
    단일 레코드로 관리되며, key-value 형태로 설정을 저장합니다.
    """
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, nullable=False, index=True)  # 설정 키 (예: "data_collection_enabled")
    value = Column(String, nullable=True)  # 설정 값 (JSON 문자열 또는 단순 문자열)
    value_type = Column(String, default="boolean")  # value 타입: boolean, string, integer, json
    description = Column(String, nullable=True)  # 설정 설명
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def get_value(self):
        """타입에 맞게 값을 변환하여 반환"""
        if self.value is None:
            return None
        
        if self.value_type == "boolean":
            return self.value.lower() in ("true", "1", "yes", "on")
        elif self.value_type == "integer":
            return int(self.value)
        elif self.value_type == "json":
            import json
            return json.loads(self.value)
        else:
            return self.value
    
    def set_value(self, value):
        """값을 설정 (타입에 맞게 변환)"""
        if self.value_type == "boolean":
            self.value = "true" if value else "false"
        elif self.value_type == "integer":
            self.value = str(value)
        elif self.value_type == "json":
            import json
            self.value = json.dumps(value)
        else:
            self.value = str(value)

