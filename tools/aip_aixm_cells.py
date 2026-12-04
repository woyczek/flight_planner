"""Pure bounded AIXM source cells, UUID links and explicit-unit quantities.

No inherited unit, field-specific bearing meaning, file, source dispatch or IO.
The caller supplies a fixed namespace and fixed field names from its layout.
"""
import math
import re
import unicodedata
from aip_aixm_snapshot import scalar, XLINK, XSI

UUID = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
DECIMAL = re.compile(r'^[+-]?[0-9]{1,8}(?:[.][0-9]{1,15})?$')

def reference(element):
    if element is None or list(element) or element.get(XSI + 'nil', 'false') not in ('false', '0') or (element.text or '').strip():
        return None
    if set(element.attrib) - {XLINK + 'href', XLINK + 'title', XLINK + 'type', XSI + 'nil', 'nilReason'} or element.get(XLINK + 'type') not in (None, 'simple'):
        return None
    href = element.get(XLINK + 'href', '')
    return href[9:].lower() if href.startswith('urn:uuid:') and UUID.fullmatch(href[9:]) else None


def cell(part, ns, field):
    values = part.findall(ns + field)
    if not values:
        return {'value': None, 'uom': None, 'nilReason': None}
    if len(values) != 1:
        raise ValueError('ambiguous indication cell')
    element = values[0]
    uom = element.get('uom')
    nil_reason = element.get('nilReason')
    if set(element.attrib) - {'uom', 'nilReason', XSI + 'nil'} or nil_reason is not None and (len(nil_reason) > 128 or any(unicodedata.category(c) in ('Cc', 'Cf', 'Cs') for c in nil_reason)):
        raise ValueError('unsupported indication cell attribute')
    if uom is not None and (len(uom) > 16 or not all(32 <= ord(c) < 127 for c in uom)):
        raise ValueError('invalid indication unit cell')
    if element.get(XLINK + 'href') is not None or element.get(XSI + 'type') is not None:
        raise ValueError('linked or retyped indication cell')
    if element.get(XSI + 'nil') in ('true', '1'):
        if list(element) or (element.text or '').strip():
            raise ValueError('contradictory indication nil cell')
        return {'value': None, 'uom': uom, 'nilReason': nil_reason}
    value = scalar(element)
    if value is None or value and nil_reason is not None:
        raise ValueError('invalid or contradictory indication scalar cell')
    return {'value': value or None, 'uom': uom, 'nilReason': nil_reason}


def number(cell):
    value = cell['value']
    if value is None or not DECIMAL.fullmatch(value):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def measure(cell, field, units, low, high, unread):
    if cell['value'] is None:
        return None
    value = number(cell)
    if value is None:
        unread.append(field + '-value')
        return None
    if cell['uom'] not in units:
        unread.append(field + '-unit')
        return None
    value *= units[cell['uom']]
    if not low <= value <= high:
        unread.append(field + '-value')
        return None
    return round(value, 9)


