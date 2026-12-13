"""Pure RNAV reader for the symbol printed layout (contract v1)."""

DECLARATION = {'contract': 'v1', 'cases': ['aip_symbol_rnav']}
from aip import pdf_tables

FAMILY = 'symbol_rnav'
MAX_PAGES = 600


def identify(texts, profile):
    """Identify the State, ENR heading and amendments printed on every page."""
    return pdf_tables.identify(texts, profile, 'symbol', MAX_PAGES)


def read(texts, profile, *, native=None):
    """Read only supplied page texts and optional validated positioned evidence."""
    return pdf_tables.read(texts, profile, 'symbol', MAX_PAGES, native)
