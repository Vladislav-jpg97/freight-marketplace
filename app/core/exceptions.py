"""Доменные исключения: бизнес-ошибки, не привязанные к HTTP."""


class AppError(Exception):
    """Базовое исключение приложения."""


class NotFoundError(AppError):
    """Запрошенный объект не найден."""


class ConflictError(AppError):
    """Действие противоречит текущему состоянию объекта."""
