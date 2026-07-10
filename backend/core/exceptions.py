# backend/core/exceptions.py

from backend.core.error_codes import ErrorCodes


class BusinessException(Exception):
    """业务异常基类"""

    def __init__(self, error_code: int, message: str):
        self.error_code = error_code
        self.message = message
        super().__init__(message)


class AuthException(BusinessException):
    """认证异常"""
    pass


class ValidationException(BusinessException):
    """校验异常"""
    pass


class GraphException(BusinessException):
    """Graph 执行异常"""
    pass


class MCPException(BusinessException):
    """MCP 调用异常"""
    pass


class MCPToolNotFoundError(MCPException):
    """MCP Tool 未找到"""
    pass


class MCPTimeoutError(MCPException):
    """MCP 调用超时"""
    pass


class MCPCircuitOpenError(MCPException):
    """熔断器打开"""
    pass


class MCPRateLimitError(MCPException):
    """触发限流"""
    pass


class MCPPermissionDeniedError(MCPException):
    """权限不足"""
    pass


class NotFoundException(BusinessException):
    """资源不存在"""
    pass


class DuplicateException(BusinessException):
    """数据重复"""
    pass
