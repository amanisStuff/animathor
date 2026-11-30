"""Compatibility shim: the canonical brushpath model is in models.brushpaths.

The module filename is kept only for external imports written against older
releases. New code should import ``models.brushpaths``.
"""
from models.brushpaths import *  # noqa: F401,F403
from models import brushpaths as _brushpaths  # noqa: F401
