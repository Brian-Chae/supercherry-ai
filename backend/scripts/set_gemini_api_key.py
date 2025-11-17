"""
Gemini API Key를 데이터베이스에 설정하는 스크립트
"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import SessionLocal
from app.services.system_settings_service import SystemSettingsService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Gemini API Key 설정"""
    # 사용자가 제공한 API Key
    api_key = "AIzaSyARx82zWTp4lgdg_JrJiKbLha-cNSh5axM"
    model = "gemini-1.5-pro"
    
    db = SessionLocal()
    try:
        settings_service = SystemSettingsService(db)
        
        # API Key 설정
        settings_service.set_gemini_api_key(api_key)
        logger.info("✅ Gemini API Key 설정 완료")
        
        # 모델 설정
        settings_service.set_gemini_model(model)
        logger.info(f"✅ Gemini 모델 설정 완료: {model}")
        
        # 확인
        saved_key = settings_service.get_gemini_api_key()
        saved_model = settings_service.get_gemini_model()
        
        if saved_key:
            key_preview = f"{saved_key[:8]}...{saved_key[-4:]}" if len(saved_key) > 8 else "***"
            logger.info(f"📋 저장된 설정:")
            logger.info(f"   API Key: {key_preview}")
            logger.info(f"   Model: {saved_model}")
        else:
            logger.warning("⚠️  API Key가 저장되지 않았습니다.")
            
    except Exception as e:
        logger.error(f"❌ 오류 발생: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

