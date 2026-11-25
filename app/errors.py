"""Fachliche Fehler, die als JSON {"error": "..."} an das Frontend gehen."""


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def not_found(what: str = "Eintrag") -> ApiError:
    return ApiError(f"{what} nicht gefunden.", 404)
