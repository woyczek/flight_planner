"""Pure RNAV reader for the compact printed layout (contract v1)."""

DECLARATION = {'contract': 'v1', 'cases': ['aip_compact_rnav']}
from aip import pdf_tables

FAMILY = 'compact_rnav'
MAX_PAGES = 200


def identify(texts, profile):
    """Identify the State, ENR heading and amendments printed on every page."""
    return pdf_tables.identify(texts, profile, 'compact', MAX_PAGES)


def read(texts, profile, *, native=None):
    """Read only supplied page texts and optional validated positioned evidence."""
    return pdf_tables.read(texts, profile, 'compact', MAX_PAGES, native)
