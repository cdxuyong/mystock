"""Configuration loading with backward-compatible INI support."""
import configparser
from pathlib import Path

def load_stock_pool(path: str | Path = "config.ini") -> dict[str, str]:
    # strict=False is needed because the existing config repeats cron_expression.
    config = configparser.ConfigParser(strict=False)
    config.read(path, encoding="utf-8-sig")
    if not config.has_section("stocks"):
        return {}
    return {code.strip(): name.strip() for code, name in config.items("stocks")
            if code.strip() and name.strip()}
