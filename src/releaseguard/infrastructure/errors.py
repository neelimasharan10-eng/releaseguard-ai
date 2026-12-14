"""Application-specific errors."""


class ReleaseGuardError(Exception):
    """Base error for predictable failure modes."""


class SpecNotFoundError(ReleaseGuardError):
    """Release specification file missing."""


class SpecValidationError(ReleaseGuardError):
    """Release specification failed schema validation."""