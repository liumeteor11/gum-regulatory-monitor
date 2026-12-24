"""Encryption-at-rest for API keys saved through the Settings page."""

from __future__ import annotations

import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from app.config import Settings


class SecretBoxError(RuntimeError):
    """The secret could not be encrypted/decrypted or the key is unusable."""


def _invalid_env_key_message() -> str:
    return (
        "APP_SECRET_KEY is not a valid Fernet key. Generate one with: "
        'python -c "from cryptography.fernet import Fernet; '
        'print(Fernet.generate_key().decode())"'
    )


def _invalid_file_key_message(path: Path) -> str:
    return (
        f"The secret key file at {path} is not a valid Fernet key. "
        "Delete it to generate a new one, or fix SECRET_KEY_PATH."
    )


class FernetSecretBox:
    """Fernet (AES-128-CBC + HMAC) wrapper implementing the SecretCipher port."""

    def __init__(self, key: bytes) -> None:
        try:
            self._fernet = Fernet(key)
        except Exception as exc:
            raise SecretBoxError(
                "The configured encryption key is not a valid Fernet key."
            ) from exc

    @classmethod
    def from_key(cls, key: bytes) -> FernetSecretBox:
        try:
            return cls(key)
        except SecretBoxError:
            raise SecretBoxError(_invalid_env_key_message()) from None

    @classmethod
    def from_file(cls, path: Path) -> FernetSecretBox:
        try:
            return cls(path.read_bytes().strip())
        except SecretBoxError:
            raise SecretBoxError(_invalid_file_key_message(path)) from None

    @classmethod
    def from_settings(cls, settings: Settings) -> FernetSecretBox:
        """Use APP_SECRET_KEY if set; otherwise load or create the local key file."""
        if settings.app_secret_key:
            return cls.from_key(settings.app_secret_key.strip().encode("utf-8"))
        path = settings.secret_key_path
        if path.exists():
            return cls.from_file(path)
        key = Fernet.generate_key()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(key)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        return cls(key)

    def encrypt(self, plaintext: str) -> str:
        if not plaintext:
            raise SecretBoxError("Cannot encrypt an empty secret.")
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")

    def decrypt(self, token: str) -> str:
        try:
            return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError, TypeError):
            raise SecretBoxError(
                "Could not decrypt the saved API key with the current secret key."
            ) from None
