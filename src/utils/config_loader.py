from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(ROOT_DIR / ".env")


def load_yaml(relative_path: str) -> dict[str, Any]:
    path = ROOT_DIR / relative_path
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


@lru_cache(maxsize=1)
def get_settings() -> dict[str, Any]:
    settings = load_yaml("config/settings.yaml")
    settings.setdefault("app", {})
    settings.setdefault("sync", {})
    settings.setdefault("account", {})
    settings.setdefault("scheduler", {})
    return settings


@lru_cache(maxsize=1)
def get_feishu_config() -> dict[str, Any]:
    config = load_yaml("config/feishu.yaml")
    config["app_id"] = os.getenv("FEISHU_APP_ID", config.get("app_id", ""))
    config["app_secret"] = os.getenv("FEISHU_APP_SECRET", config.get("app_secret", ""))
    config["app_token"] = os.getenv("FEISHU_APP_TOKEN", config.get("app_token", ""))
    config.setdefault("tables", {})
    return config


@lru_cache(maxsize=1)
def get_obsidian_config() -> dict[str, Any]:
    return load_yaml("config/obsidian.yaml")


@lru_cache(maxsize=1)
def get_ai_config() -> dict[str, Any]:
    config = load_yaml("config/ai.yaml").get("ai", {})
    config["provider"] = os.getenv("AI_PROVIDER", config.get("provider", "openai"))
    config["api_key"] = os.getenv("AI_API_KEY", config.get("api_key", ""))
    config["base_url"] = os.getenv("AI_BASE_URL", config.get("base_url", "https://api.openai.com/v1"))
    config["model"] = os.getenv("AI_MODEL", config.get("model", "gpt-4.1-mini"))
    return config


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///data/app.db")


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default)
