"""Connectors for public official sources.

Each connector downloads, normalizes to :class:`OfficialDocument` and keeps the text.
All network access goes through :class:`PoliteClient`.
"""

from liberty_commons.connectors.document import OfficialDocument
from liberty_commons.connectors.http import (
    PoliteClient,
    Response,
    RobotsDisallowedError,
    TransportError,
)

__all__ = [
    "OfficialDocument",
    "PoliteClient",
    "Response",
    "RobotsDisallowedError",
    "TransportError",
]
