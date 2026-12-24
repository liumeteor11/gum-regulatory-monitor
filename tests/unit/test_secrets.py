"""Fernet secret box: roundtrip, key file lifecycle and error handling."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from app.config import Settings
from app.infrastructure.secrets import FernetSecretBox, SecretBoxError


def test_encrypt_decrypt_roundtrip_hides_plaintext() -> None:
    box = FernetSecretBox.from_key(Fernet.generate_key())
    token = box.encrypt("sk-secret-123456")
    assert token != "sk-secret-123456"
    assert "sk-secret" not in token
    assert box.decrypt(token) == "sk-secret-123456"


def test_wrong_key_cannot_decrypt() -> None:
    box = FernetSecretBox.from_key(Fernet.generate_key())
    other = FernetSecretBox.from_key(Fernet.generate_key())
    token = box.encrypt("sk-secret")
    with pytest.raises(SecretBoxError, match="Could not decrypt"):
        other.decrypt(token)


def test_generated_local_key_file_is_created_and_reused(tmp_path: Path) -> None:
    settings = Settings(secret_key_path=tmp_path / "nested" / ".secret_key")
    first = FernetSecretBox.from_settings(settings)
    assert settings.secret_key_path.exists()
    token = first.encrypt("sk-persisted")
    second = FernetSecretBox.from_settings(settings)
    assert second.decrypt(token) == "sk-persisted"


def test_app_secret_key_takes_precedence_over_file(tmp_path: Path) -> None:
    key = Fernet.generate_key().decode("ascii")
    settings = Settings(app_secret_key=key, secret_key_path=tmp_path / "unused.key")
    box = FernetSecretBox.from_settings(settings)
    assert not settings.secret_key_path.exists()
    assert box.decrypt(box.encrypt("sk-env")) == "sk-env"


def test_invalid_env_key_has_actionable_message() -> None:
    with pytest.raises(SecretBoxError, match="APP_SECRET_KEY is not a valid Fernet key"):
        FernetSecretBox.from_settings(Settings(app_secret_key="not-a-fernet-key"))


def test_invalid_file_key_has_actionable_message(tmp_path: Path) -> None:
    path = tmp_path / ".secret_key"
    path.write_text("not-a-key", encoding="utf-8")
    with pytest.raises(SecretBoxError, match="not a valid Fernet key"):
        FernetSecretBox.from_settings(Settings(secret_key_path=path))


def test_empty_secret_is_rejected() -> None:
    box = FernetSecretBox.from_key(Fernet.generate_key())
    with pytest.raises(SecretBoxError, match="empty secret"):
        box.encrypt("")
