"""
config.py — the one file to edit for themes, model, paths.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Model confirmed as current default (claude-api skill, Nov 2026)
EXTRACT_MODEL = "claude-opus-5-5"
QA_MODEL = "claude-opus-5-5"

API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
if not API_KEY:
    import warnings
    warnings.warn("ANTHROPIC_API_KEY not set — add it to .env before running extract or ask")

INTERVIEWS_DIR = Path("interviews")
OUTPUT_DIR = Path("output")

# Skip bullets with 1-2 words only (labels/tags). Everything else is extracted.
MIN_WORDS = 3

THEMES = [
    "Slow, top-heavy decision-making and approvals",
    "Silos: GNP doesn't show up as one foundation",
    "Change communication and role clarity",
    "Skills and capability gaps",
    "Readiness and resistance to change",
    "Strengths to preserve",
    "What already works",
    "Change vendor",
    "Grantee experience and expectations",
    "Other",
]
