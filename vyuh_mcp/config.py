"""Configuration: environment only, no files or defaults with secrets."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class VyuhMcpConfig:
    base_url: str
    api_token: str


def load_config(env=None) -> VyuhMcpConfig:
    """Read VYUH_MAILER_BASE_URL / VYUH_MAILER_API_TOKEN from the environment."""
    env = os.environ if env is None else env
    base_url = (env.get("VYUH_MAILER_BASE_URL") or "https://vyuh.us").rstrip("/")
    api_token = (env.get("VYUH_MAILER_API_TOKEN") or "").strip()
    if not api_token:
        raise RuntimeError(
            "VYUH_MAILER_API_TOKEN is not set; create one on the Settings "
            "page of the Vyuh web app while signed in")
    return VyuhMcpConfig(base_url=base_url, api_token=api_token)
