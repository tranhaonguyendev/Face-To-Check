import json
from functools import lru_cache
from pathlib import Path


CONFIG_PATH = Path(__file__).resolve().parents[2] / "env" / "config.json"


@lru_cache(maxsize=1)
def load_config():
    with CONFIG_PATH.open(encoding="utf-8") as config_file:
        return json.load(config_file)
