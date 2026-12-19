class SmartDeskError(Exception):
    """Base exception for all SmartDesk application errors."""
    pass


class ResourceNotFoundError(SmartDeskError):
    pass


class AuthenticationError(SmartDeskError):
    pass


class PermissionDeniedError(SmartDeskError):
    pass


class ValidationError(SmartDeskError):
    pass


class RateLimitError(SmartDeskError):
    pass


class ServiceUnavailableError(SmartDeskError):
    pass


class ServiceTimeoutError(SmartDeskError):
    pass


class IntegrationError(SmartDeskError):
    pass