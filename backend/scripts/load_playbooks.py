"""
트레이딩 플레이북을 벡터DB에 로드하는 스크립트
"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.services.vector_db import load_playbooks_to_vector_db
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """플레이북 로드"""
    playbooks_dir = project_root / "app" / "data" / "playbooks"
    
    if not playbooks_dir.exists():
        logger.error(f"Playbooks directory not found: {playbooks_dir}")
        return
    
    logger.info(f"Loading playbooks from: {playbooks_dir}")
    
    loaded_count = load_playbooks_to_vector_db(playbooks_dir)
    
    logger.info(f"✅ Loaded {loaded_count} playbook sections to vector DB")


if __name__ == "__main__":
    main()

