"""Custom application exceptions with user-friendly messages."""


class AppError(Exception):
    """Base application error carrying an HTTP status code and user-friendly message."""

    def __init__(self, message: str, status_code: int = 400, detail: str | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.detail = detail or message


class DocumentValidationError(AppError):
    """Raised when an uploaded file is empty, corrupt, encrypted, or unsupported."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message=message, status_code=status_code)


class DocumentExtractionError(AppError):
    """Raised when text cannot be extracted from a valid document."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message=message, status_code=status_code)


class AIServiceError(AppError):
    """Raised when the AI provider fails or returns invalid output."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message=message, status_code=status_code)
