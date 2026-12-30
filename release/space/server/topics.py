"""One broad topic per delivered reply. Store only daily integer counters."""
import json
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

# Ties prefer a specific setting over a general question about deciding.
RULES = {
    "work": "boss career colleague colleagues coworker coworkers deadline employee employer interview job jobs manager meeting office project promotion salary teammate teammates team work workplace",
    "relationships": "apologize apology boyfriend brother child children dad daughter dating family father friend friends friendship girlfriend husband marriage mom mother parents partner relationship roommate sibling sister son spouse wife",
    "learning": "class college course exam exams guitar homework learn learning practice practicing school skill skills student study studying teacher university",
    "habits": "discipline distracted distractions exercise finish focus goals habit habits motivation organize overwhelmed plan planning productivity procrastinate procrastinating procrastination routine schedule time",
    "conflict": "agree angry argument argue blame boundaries boundary complaint confrontation conflict criticism criticize debate defend disagree disagreement fight forgive insult negotiate refuse rumor unfair",
    "confidence": "afraid anxious anxiety brave confidence confident courage doubt embarrassed failure fear insecure nervous regret rejection scared shame trust worried worry",
    "decisions": "change choice choices choose choosing decide decision dilemma leave move opportunity option options patience patient priority quit risk stay timing wait",
}
WORDS = {k: frozenset(v.split()) for k, v in RULES.items()}
TOPICS = tuple(RULES) + ("other",)

def classify(text):
    tokens = set(re.findall(r"[a-z]+", text.lower().replace("co-worker", "coworker")))
    scores = {key: len(words & tokens) for key, words in WORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "other"

def record(text, path=Path("topics.json"), today=None):
    """Caller holds the same lock as generation. Never serialize arbitrary keys."""
    today = today or datetime.now(timezone.utc).date()
    days = {}
    if path.exists():
        for day, bucket in json.loads(path.read_text()).items():
            if 0 <= (today - date.fromisoformat(day)).days < 30:
                days[date.fromisoformat(day).isoformat()] = {
                    k: v for k, v in bucket.items() if k in TOPICS and type(v) is int and v > 0
                }
    counts = days.setdefault(today.isoformat(), {})
    key = classify(text)
    counts[key] = counts.get(key, 0) + 1
    tmp = path.with_suffix(".new")
    tmp.write_text(json.dumps(days, separators=(",", ":")))
    tmp.chmod(0o600)
    os.replace(tmp, path)
