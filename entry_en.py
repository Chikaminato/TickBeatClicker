"""English-edition entry point for TICK / BEAT Clicker v1.0.1."""

from __future__ import annotations

import os

os.environ["TICKBEAT_LANG"] = "en"

from core.i18n import set_lang

set_lang("en")

from main import main

if __name__ == "__main__":
    raise SystemExit(main())
