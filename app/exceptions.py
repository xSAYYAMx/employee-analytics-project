"""Application-specific exceptions."""

class ApplicationError(Exception):
    """Base exception for the application layer."""

class ConfigurationError(ApplicationError):
    """Raised when database configuration is incomplete."""

class DatabaseOperationError(ApplicationError):
    """Raised when a database operation fails."""

class ValidationError(ApplicationError, ValueError):
    """Raised when an entity contains invalid data."""
