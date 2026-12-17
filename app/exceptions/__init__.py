class BotDomainError(Exception):
    """Base exception for domain-level errors."""


class UnauthorizedAdminError(BotDomainError):
    """Raised when a non-admin attempts an admin operation."""


class InvalidPhoneNumberError(BotDomainError):
    """Raised when a phone number fails Uzbek validation."""


class ContactOwnershipError(BotDomainError):
    """Raised when a shared Telegram contact belongs to another user."""


class ChannelAlreadyExistsError(BotDomainError):
    """Raised when attempting to add a duplicate channel."""


class ChannelNotFoundError(BotDomainError):
    """Raised when a target channel does not exist."""


class UserNotFoundError(BotDomainError):
    """Raised when a target user does not exist."""


class ValidationError(BotDomainError):
    """Raised when input validation fails."""
