"""JSON 직렬화 유틸리티 함수"""
from typing import Any
from datetime import datetime


def json_serialize_datetime(obj: Any) -> Any:
    """datetime 객체를 JSON 직렬화 가능한 형식으로 변환
    
    datetime 객체를 ISO 형식 문자열로 변환하고, 딕셔너리와 리스트를 재귀적으로 처리합니다.
    
    Args:
        obj: 직렬화할 객체 (datetime, dict, list, 또는 기타 타입)
    
    Returns:
        직렬화된 객체 (datetime은 ISO 형식 문자열로 변환됨)
    
    Examples:
        >>> from datetime import datetime
        >>> json_serialize_datetime(datetime(2024, 1, 1, 12, 0, 0))
        '2024-01-01T12:00:00'
        
        >>> json_serialize_datetime({"date": datetime.now(), "value": 100})
        {'date': '2024-01-01T12:00:00', 'value': 100}
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: json_serialize_datetime(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [json_serialize_datetime(item) for item in obj]
    else:
        return obj

