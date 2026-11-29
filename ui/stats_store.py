"""Lightweight JSON persistence for SETU impact stats and user feedback."""
import json
import os

DEFAULT_STATS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "runtime_stats.json"
)

DEFAULT_STATS = {
    "users_helped": 1247,
    "total_benefits": 8530000,
    "feedback": {},
}


def load_stats(path: str = DEFAULT_STATS_PATH) -> dict:
    """Load persisted impact stats and feedback from disk."""
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {
                "users_helped": int(data.get("users_helped", DEFAULT_STATS["users_helped"])),
                "total_benefits": int(data.get("total_benefits", DEFAULT_STATS["total_benefits"])),
                "feedback": dict(data.get("feedback", {})),
            }
    except Exception:
        pass
    return {
        "users_helped": DEFAULT_STATS["users_helped"],
        "total_benefits": DEFAULT_STATS["total_benefits"],
        "feedback": {},
    }


def save_stats(users_helped: int, total_benefits: int, feedback: dict, path: str = DEFAULT_STATS_PATH) -> None:
    """Persist impact stats and feedback to disk."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "users_helped": users_helped,
                    "total_benefits": total_benefits,
                    "feedback": {str(k): v for k, v in feedback.items()},
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
    except Exception:
        pass
