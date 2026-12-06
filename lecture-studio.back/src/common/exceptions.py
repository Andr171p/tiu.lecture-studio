class AppError(Exception):
    code: str = "app_error"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        if code is not None:
            self.code = code


class NotFoundError(AppError):
    code = "not_found"


class ForbiddenError(AppError):
    code = "forbidden"


class ConflictError(AppError):
    code = "conflict"


class UnauthorizedError(AppError):
    code = "unauthorized"


class ValidationAppError(AppError):
    code = "validation_error"
