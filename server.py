"""Compatibility import for uvicorn server:app."""

import sys

from balaji import server as implementation

sys.modules[__name__] = implementation
