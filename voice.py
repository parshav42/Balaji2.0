"""Compatibility entry point for the original Linux voice interface."""

import sys

from balaji import voice as implementation

if __name__ == "__main__":
    implementation.main()
else:
    sys.modules[__name__] = implementation
