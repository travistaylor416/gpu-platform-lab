"""Placeholder model: sorts data center tickets with keyword rules.

Phase 4 replaces this with a model fine-tuned on a rented GPU. Keep the
predict() interface the same and nothing else in the platform has to change.
"""
import re
from pathlib import Path

KEYWORDS = {
    "gpu": {"gpu", "xid", "nvlink", "ecc", "cuda", "dcgm"},
    "network": {"switch", "port", "link", "bgp", "vlan", "optic", "transceiver", "cable"},
    "power": {"psu", "pdu", "power", "breaker", "ups", "voltage"},
    "storage": {"disk", "nvme", "ssd", "raid", "nfs", "volume"},
    "cooling": {"fan", "temperature", "thermal", "coolant", "leak", "overheating"},
}


class ModelLoadError(RuntimeError):
    """The model could not be loaded, so the app must not start."""


class KeywordModel:
    version = "keyword-v1"

    def predict(self, text: str) -> dict:
        words = set(re.findall(r"[a-z0-9]+", text.lower()))
        hits = {label: len(words & keys) for label, keys in KEYWORDS.items()}
        total = sum(hits.values())
        if total == 0:
            return {"label": "other", "score": 0.0}
        label = max(hits, key=hits.get)
        return {"label": label, "score": round(hits[label] / total, 2)}


def load_model(path: str = "") -> KeywordModel:
    """An empty path uses the built-in model. A missing path fails startup."""
    if path and not Path(path).exists():
        raise ModelLoadError(f"MODEL_PATH does not exist: {path}")
    return KeywordModel()
