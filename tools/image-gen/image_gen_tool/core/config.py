"""API key management (reads/writes ~/.gamescout/config.yaml > api_keys.<service>)."""

import os
import sys
from pathlib import Path

import yaml

CONFIG_DIR = Path.home() / ".gamescout"
CONFIG_FILE = CONFIG_DIR / "config.yaml"

# Mapping of service names to environment variable names
ENV_VAR_MAPPING = {
    "openai": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "sketchfab": "SKETCHFAB_API_KEY",
    "freesound": "FREESOUND_API_KEY",
    "turbosquid": "TURBOSQUID_API_KEY",
    "cgtrader": "CGTRADER_API_KEY",
}


def get_api_key(service: str) -> str | None:
    """
    Get API key for a service.

    Checks environment variables first, then falls back to config file.

    Args:
        service: Service name (openai, sketchfab, freesound, etc.)

    Returns:
        API key if found, None otherwise
    """
    service_lower = service.lower()

    # Check environment variable first
    env_var = ENV_VAR_MAPPING.get(service_lower, f"{service.upper()}_API_KEY")
    env_value = os.environ.get(env_var)
    if env_value:
        return env_value

    # Fall back to config file
    config = _load_config()
    if config and "api_keys" in config:
        return config["api_keys"].get(service_lower)

    return None


def set_api_key(service: str, key: str) -> None:
    """
    Save API key to config file.

    Args:
        service: Service name (openai, sketchfab, freesound, etc.)
        key: API key value
    """
    service_lower = service.lower()

    # Ensure config directory exists
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    # Load existing config or create new
    config = _load_config() or {}

    # Initialize api_keys section if needed
    if "api_keys" not in config:
        config["api_keys"] = {}

    # Set the key
    config["api_keys"][service_lower] = key

    # Save config
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            yaml.dump(config, f, default_flow_style=False)
    except (OSError, IOError) as e:
        print(f"Error saving config to {CONFIG_FILE}: {e}", file=sys.stderr)
        raise


def remove_api_key(service: str) -> bool:
    """
    Remove API key from config file.

    Args:
        service: Service name to remove

    Returns:
        True if key was removed, False if it didn't exist
    """
    service_lower = service.lower()

    config = _load_config()
    if not config or "api_keys" not in config:
        return False

    if service_lower not in config["api_keys"]:
        return False

    del config["api_keys"][service_lower]

    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            yaml.dump(config, f, default_flow_style=False)
        return True
    except (OSError, IOError) as e:
        print(f"Error saving config to {CONFIG_FILE}: {e}", file=sys.stderr)
        return False


def list_configured_services() -> list[str]:
    """
    List all services with configured API keys.

    Returns:
        List of service names
    """
    services = []

    # Check environment variables
    for service, env_var in ENV_VAR_MAPPING.items():
        if os.environ.get(env_var):
            services.append(service)

    # Check config file
    config = _load_config()
    if config and "api_keys" in config:
        for service in config["api_keys"]:
            if service not in services:
                services.append(service)

    return sorted(services)


def _load_config() -> dict | None:
    """
    Load configuration from config file.

    Returns:
        Config dictionary or None if file doesn't exist or is invalid
    """
    if not CONFIG_FILE.exists():
        return None

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            return config if isinstance(config, dict) else None
    except (yaml.YAMLError, OSError, IOError) as e:
        print(f"Error loading config from {CONFIG_FILE}: {e}", file=sys.stderr)
        return None


def get_cache_dir() -> Path:
    """
    Get the cache directory path, creating it if necessary.

    Returns:
        Path to cache directory
    """
    cache_dir = Path.home() / ".cache" / "gamescout"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def get_config_dir() -> Path:
    """
    Get the config directory path, creating it if necessary.

    Returns:
        Path to config directory
    """
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    return CONFIG_DIR
