"""LLM provider configuration: presets, validation, encrypted save and connection tests."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit, urlunsplit

from app.application.ports import (
    LLMConfigRepository,
    LLMConnectionTester,
    SecretCipher,
)
from app.domain.models import (
    ConnectionTestResult,
    EffectiveLLMConfig,
    LLMProvider,
    StoredLLMConfig,
)
from app.domain.timeutil import utc_now


class LLMConfigError(ValueError):
    """A settings value is invalid or cannot be applied."""


@dataclass(frozen=True)
class ProviderPreset:
    provider: LLMProvider
    label: str
    base_url: str
    models: tuple[str, ...]
    default_model: str
    hint: str


PROVIDER_PRESETS: dict[LLMProvider, ProviderPreset] = {
    LLMProvider.OPENAI: ProviderPreset(
        provider=LLMProvider.OPENAI,
        label="ChatGPT / OpenAI",
        base_url="https://api.openai.com/v1",
        models=("gpt-4o-mini", "gpt-4.1-mini", "gpt-4o"),
        default_model="gpt-4o-mini",
        hint="Official OpenAI API. Choose a model your key and project can access.",
    ),
    LLMProvider.DEEPSEEK: ProviderPreset(
        provider=LLMProvider.DEEPSEEK,
        label="DeepSeek",
        base_url="https://api.deepseek.com/v1",
        models=("deepseek-flash", "deepseek-v4-pro", "deepseek-chat", "deepseek-reasoner"),
        default_model="deepseek-flash",
        hint=(
            "OpenAI-compatible endpoint. deepseek-flash is the fast general model; "
            "deepseek-v4-pro and deepseek-chat are also listed."
        ),
    ),
    LLMProvider.CUSTOM: ProviderPreset(
        provider=LLMProvider.CUSTOM,
        label="Custom (OpenAI-compatible)",
        base_url="",
        models=(),
        default_model="",
        hint="Any OpenAI-compatible /v1 endpoint. Base URL and model are required.",
    ),
}

PROVIDER_LIST: tuple[ProviderPreset, ...] = tuple(PROVIDER_PRESETS.values())
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def provider_preset(provider: LLMProvider | str) -> ProviderPreset:
    try:
        key = provider if isinstance(provider, LLMProvider) else LLMProvider(str(provider))
    except ValueError as exc:
        raise LLMConfigError("Choose a provider: ChatGPT / OpenAI, DeepSeek or Custom.") from exc
    return PROVIDER_PRESETS[key]


def provider_label(provider: LLMProvider | str | None) -> str | None:
    if provider is None:
        return None
    try:
        return provider_preset(provider).label
    except LLMConfigError:
        return str(provider)


def validate_provider(value: str) -> LLMProvider:
    try:
        return LLMProvider(value.strip().lower())
    except ValueError as exc:
        raise LLMConfigError("Choose a provider: ChatGPT / OpenAI, DeepSeek or Custom.") from exc


def normalise_base_url(value: str) -> str:
    raw = value.strip()
    if not raw:
        raise LLMConfigError("Base URL is required.")
    parts = urlsplit(raw)
    if parts.scheme not in {"http", "https"}:
        raise LLMConfigError(
            "Base URL must start with https:// (http:// is allowed only for localhost)."
        )
    host = (parts.hostname or "").lower()
    if not host:
        raise LLMConfigError("Base URL must include a host name.")
    if parts.scheme == "http" and host not in _LOCAL_HOSTS:
        raise LLMConfigError("Base URL must use https:// (http:// is allowed only for localhost).")
    if parts.username or parts.password:
        raise LLMConfigError("Base URL must not include a username or password.")
    if parts.query or parts.fragment:
        raise LLMConfigError("Base URL must not include a query string or fragment.")
    path = parts.path.rstrip("/")
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


def infer_provider(base_url: str) -> LLMProvider:
    host = (urlsplit(base_url).hostname or "").lower()
    if host == "api.openai.com" or host.endswith(".openai.com"):
        return LLMProvider.OPENAI
    if "deepseek" in host:
        return LLMProvider.DEEPSEEK
    return LLMProvider.CUSTOM


@dataclass(frozen=True)
class LLMConfigView:
    # Form values (never include the API key)
    form_provider: str
    form_base_url: str
    form_model: str
    # Saved configuration (public metadata only)
    saved_provider: str | None
    saved_provider_label: str | None
    saved_base_url: str | None
    saved_model: str | None
    saved_updated_at: datetime | None
    has_saved_key: bool
    # Environment fallback
    env_configured: bool
    env_provider: str | None
    env_provider_label: str | None
    env_base_url: str | None
    env_model: str | None
    # Effective mode and errors
    mode: str
    mode_llm: bool
    source: str  # settings | environment | none | error
    source_label: str
    key_error: str | None


class LLMConfigService:
    """Manage saved LLM settings encrypted at rest, with environment fallback."""

    def __init__(
        self,
        repository: LLMConfigRepository,
        cipher: SecretCipher | None,
        *,
        env_config: EffectiveLLMConfig | None = None,
        tester: LLMConnectionTester | None = None,
        cipher_error: str | None = None,
        now_fn: Callable[[], datetime] = utc_now,
    ) -> None:
        self.repository = repository
        self.cipher = cipher
        self.env_config = env_config
        self.tester = tester
        self.cipher_error = cipher_error
        self.now_fn = now_fn

    def _require_cipher(self) -> SecretCipher:
        if self.cipher is None:
            raise LLMConfigError(
                self.cipher_error
                or "API key encryption is unavailable. Check APP_SECRET_KEY and reload the app."
            )
        return self.cipher

    def effective(self) -> EffectiveLLMConfig | None:
        """Return the saved config (decrypted) or the environment fallback.

        Raises LLMConfigError when a saved config exists but cannot be decrypted.
        """
        stored = self.repository.get_llm_config()
        if stored is not None:
            cipher = self._require_cipher()
            try:
                api_key = cipher.decrypt(stored.api_key_encrypted)
            except Exception as exc:
                raise LLMConfigError(
                    "Saved API key cannot be decrypted with the current secret key. "
                    "Open Settings, re-enter the API key and save again."
                ) from exc
            return EffectiveLLMConfig(
                provider=stored.provider,
                base_url=stored.base_url,
                model=stored.model,
                api_key=api_key,
                source="settings",
                updated_at=stored.updated_at,
            )
        return self.env_config

    def active_mode(self) -> tuple[str, bool]:
        """Return (label, is_llm) for the mode the pipeline will actually use."""
        try:
            effective = self.effective()
        except LLMConfigError:
            if self.env_config is not None:
                return "LLM analysis", True
            return "Heuristic mode", False
        if effective is None:
            return "Heuristic mode", False
        return "LLM analysis", True

    def view(self) -> LLMConfigView:
        stored = self.repository.get_llm_config()
        env = self.env_config
        key_error: str | None = None

        if stored is not None:
            source = "settings"
            if self.cipher is None:
                key_error = self.cipher_error or (
                    "API key encryption is unavailable. Check APP_SECRET_KEY and reload the app."
                )
            else:
                try:
                    self.cipher.decrypt(stored.api_key_encrypted)
                except Exception:
                    key_error = (
                        "Saved API key cannot be decrypted with the current secret key "
                        "(APP_SECRET_KEY / data/.secret_key). Re-enter the API key and save again."
                    )
            if key_error:
                source = "error"
                if env is not None:
                    mode, mode_llm = "LLM analysis", True
                    source_label = "Saved settings unreadable · using environment (.env)"
                else:
                    mode, mode_llm = "Heuristic mode", False
                    source_label = "Saved settings unreadable · heuristic mode"
            else:
                mode, mode_llm = "LLM analysis", True
                source_label = "Saved in app (encrypted)"
            form_provider = stored.provider.value
            form_base_url = stored.base_url
            form_model = stored.model
        elif env is not None:
            source = "environment"
            mode, mode_llm = "LLM analysis", True
            source_label = "Environment (.env)"
            key_error = None
            form_provider = env.provider.value
            form_base_url = env.base_url
            form_model = env.model
        else:
            source = "none"
            mode, mode_llm = "Heuristic mode", False
            source_label = "Not configured"
            key_error = None
            preset = PROVIDER_PRESETS[LLMProvider.OPENAI]
            form_provider = preset.provider.value
            form_base_url = preset.base_url
            form_model = preset.default_model

        return LLMConfigView(
            form_provider=form_provider,
            form_base_url=form_base_url,
            form_model=form_model,
            saved_provider=stored.provider.value if stored else None,
            saved_provider_label=provider_label(stored.provider) if stored else None,
            saved_base_url=stored.base_url if stored else None,
            saved_model=stored.model if stored else None,
            saved_updated_at=stored.updated_at if stored else None,
            has_saved_key=stored is not None,
            env_configured=env is not None,
            env_provider=env.provider.value if env else None,
            env_provider_label=provider_label(env.provider) if env else None,
            env_base_url=env.base_url if env else None,
            env_model=env.model if env else None,
            mode=mode,
            mode_llm=mode_llm,
            source=source,
            source_label=source_label,
            key_error=key_error,
        )

    def save(self, *, provider: str, base_url: str, model: str, api_key: str) -> LLMConfigView:
        cipher = self._require_cipher()
        provider_enum = validate_provider(provider)
        clean_url = normalise_base_url(base_url)
        clean_model = model.strip()
        if not clean_model:
            raise LLMConfigError("Model is required.")
        clean_key = api_key.strip()
        existing = self.repository.get_llm_config()
        if not clean_key:
            if existing is None:
                raise LLMConfigError("API key is required for the first save.")
            try:
                cipher.decrypt(existing.api_key_encrypted)
            except Exception as exc:
                raise LLMConfigError(
                    "Saved API key cannot be decrypted with the current secret key. "
                    "Re-enter the API key and save again."
                ) from exc
            encrypted_key = existing.api_key_encrypted
        else:
            encrypted_key = cipher.encrypt(clean_key)

        record = StoredLLMConfig(
            provider=provider_enum,
            base_url=clean_url,
            model=clean_model,
            api_key_encrypted=encrypted_key,
            updated_at=self.now_fn(),
        )
        self.repository.save_llm_config(record)
        return self.view()

    def clear(self) -> None:
        self.repository.delete_llm_config()

    def test(
        self, *, provider: str, base_url: str, model: str, api_key: str
    ) -> ConnectionTestResult:
        if self.tester is None:
            return ConnectionTestResult(
                ok=False,
                message="Connection testing is not configured in this environment.",
            )
        try:
            provider_enum = validate_provider(provider)
            clean_url = normalise_base_url(base_url)
            clean_model = model.strip()
            if not clean_model:
                raise LLMConfigError("Model is required.")
            clean_key = api_key.strip()
            if not clean_key:
                stored = self.repository.get_llm_config()
                if stored is None:
                    raise LLMConfigError("API key is required to test the connection.")
                cipher = self._require_cipher()
                try:
                    clean_key = cipher.decrypt(stored.api_key_encrypted)
                except LLMConfigError:
                    raise
                except Exception as exc:
                    raise LLMConfigError(
                        "Saved API key cannot be decrypted with the current secret key. "
                        "Re-enter the API key to test the connection."
                    ) from exc
            effective = EffectiveLLMConfig(
                provider=provider_enum,
                base_url=clean_url,
                model=clean_model,
                api_key=clean_key,
                source="test",
            )
            return self.tester.test(effective)
        except LLMConfigError as exc:
            return ConnectionTestResult(ok=False, message=str(exc))
        except Exception as exc:
            return ConnectionTestResult(
                ok=False,
                message=f"Connection test failed unexpectedly ({type(exc).__name__}).",
            )
