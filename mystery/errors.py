class AppError(Exception):
    """An error safe to show to the player. `fields` maps form fields to messages."""

    def __init__(self, message: str, status: int = 400, fields: dict[str, str] | None = None, code: str = "bad_request"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.fields = fields or {}
        self.code = code


class NotFound(AppError):
    def __init__(self, message: str = "Not found."):
        super().__init__(message, 404, code="not_found")


class Unauthorized(AppError):
    def __init__(self, message: str = "Please log in."):
        super().__init__(message, 401, code="unauthorized")


class Conflict(AppError):
    def __init__(self, message: str, code: str = "conflict", fields: dict[str, str] | None = None):
        super().__init__(message, 409, fields=fields, code=code)
