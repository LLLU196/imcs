class ApplicationError(Exception):
    """业务异常基类，统一由全局异常处理器转换成响应。"""

    code: str = "INTERNAL_ERROR"
    status_code: int = 400
    message: str = "请求处理失败"

    def __init__(self, message: str | None = None, *, code: str | None = None):
        self.message = message or self.message
        if code:
            self.code = code
        super().__init__(self.message)


class NotFoundError(ApplicationError):
    code = "NOT_FOUND"
    status_code = 404
    message = "资源不存在"


class PermissionDeniedError(ApplicationError):
    code = "PERMISSION_DENIED"
    status_code = 403
    message = "没有操作权限"


class AuthenticationError(ApplicationError):
    code = "UNAUTHORIZED"
    status_code = 401
    message = "登录状态已失效，请重新登录"


class BusinessError(ApplicationError):
    code = "BUSINESS_ERROR"
    status_code = 422
    message = "业务校验未通过"


class ExternalServiceError(ApplicationError):
    code = "EXTERNAL_SERVICE_ERROR"
    status_code = 502
    message = "外部服务调用失败"
