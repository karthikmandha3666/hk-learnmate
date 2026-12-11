"""Custom exception hierarchy for HK LearnMate."""


class LearnMateError(Exception):
    """Base exception for all application-level errors."""


class ConfigurationError(LearnMateError):
    """Raised when configuration values or environment settings are invalid."""


class DatabaseError(LearnMateError):
    """Raised when a database connection or operation fails."""


class MigrationError(DatabaseError):
    """Raised when applying a schema migration fails."""


class AIIntegrationError(LearnMateError):
    """Raised when communicating with a local AI runtime fails."""


class OllamaError(AIIntegrationError):
    """Raised when the local Ollama service is unreachable or returns an error."""
