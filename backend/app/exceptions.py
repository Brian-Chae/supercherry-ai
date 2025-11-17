"""커스텀 예외 클래스"""
from fastapi import HTTPException, status


class BaseAppException(HTTPException):
    """애플리케이션 기본 예외"""
    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        super().__init__(status_code=status_code, detail=message)
        self.message = message


class NotFoundError(BaseAppException):
    """리소스를 찾을 수 없을 때 발생하는 예외"""
    def __init__(self, resource: str):
        message = f"{resource} not found"
        super().__init__(message, status_code=status.HTTP_404_NOT_FOUND)
        self.resource = resource


class ValidationError(BaseAppException):
    """검증 오류 예외"""
    def __init__(self, message: str):
        super().__init__(message, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)


class AuthenticationError(BaseAppException):
    """인증 오류 예외"""
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, status_code=status.HTTP_401_UNAUTHORIZED)


class AuthorizationError(BaseAppException):
    """권한 오류 예외"""
    def __init__(self, message: str = "Authorization failed"):
        super().__init__(message, status_code=status.HTTP_403_FORBIDDEN)


class KISAPIError(BaseAppException):
    """KIS API 오류 예외"""
    def __init__(self, message: str):
        super().__init__(message, status_code=status.HTTP_502_BAD_GATEWAY)


class DatabaseError(BaseAppException):
    """데이터베이스 오류 예외"""
    def __init__(self, message: str = "Database error"):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ConfigurationError(BaseAppException):
    """설정 오류 예외"""
    def __init__(self, message: str = "Configuration error"):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
