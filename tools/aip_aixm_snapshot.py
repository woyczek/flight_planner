"""Shared pure bounded AIXM scan; consumers retain facts only, never elements.

A trusted reader-owned callback receives a complete member, which is cleared
immediately afterwards. The reader returns only after scan validates the entire
message; callbacks perform no IO and never expose partial state to a caller.
"""
import datetime
import re
import unicodedata
import xml.etree.ElementTree as ET

MAX_FIELD = 128
GML = '{http://www.opengis.net/gml/3.2}'
XLINK = '{http://www.w3.org/1999/xlink}'
XSI = '{http://www.w3.org/2001/XMLSchema-instance}'
VERSIONS = ('http://www.aixm.aero/schema/5.1', 'http://www.aixm.aero/schema/5.1.1')
_TIME = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$')
_XML_ID = re.compile(r'^[A-Za-z_][A-Za-z0-9_.-]{0,119}$')

def scalar(element):
    if element is None or list(element) or element.get(XSI + 'nil', 'false') not in ('false', '0'):
        return None
    value = (element.text or '').strip()
    if len(value) > MAX_FIELD or any(unicodedata.category(c) in ('Cc', 'Cf', 'Cs') for c in value):
        return None
    return value


def single(element, path):
    values = element.findall(path)
    return scalar(values[0]) if len(values) == 1 else None


def optional(element, path):
    values = element.findall(path)
    if not values:
        return None, True
    if len(values) != 1:
        return None, False
    item = values[0]
    if item.get(XSI + 'nil') in ('true', '1'):
        return None, not list(item) and not (item.text or '').strip()
    value = scalar(item)
    return value or None, value is not None


def instant(value):
    if not isinstance(value, str) or not _TIME.fullmatch(value):
        return None
    try:
        datetime.datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        return None
    return value


def scan(text, consume, *, max_chars=32000000, max_nodes=400000, max_depth=40, max_features=20000):
    """Validate the whole message and return its member count, never a partial set."""
    if not callable(consume) or any(type(value) is not int or not 1 <= value <= ceiling for value, ceiling in ((max_chars, 32000000), (max_nodes, 400000), (max_depth, 40), (max_features, 20000))):
        raise ValueError('invalid AIXM scan budget or consumer')
    if not isinstance(text, str) or not text or len(text) > max_chars:
        raise ValueError('AIXM snapshot text bound or type')
    upper = text.upper()
    if '<!DOCTYPE' in upper or '<!ENTITY' in upper:
        raise ValueError('AIXM declarations unsupported')
    del upper
    parser = ET.XMLPullParser(events=('start', 'end'))
    stack = []
    ids = set()
    nodes = features = 0
    ns = member = None
    try:
        for start in range(0, len(text), 65536):
            parser.feed(text[start:start + 65536])
            for event, element in parser.read_events():
                if event == 'start':
                    nodes += 1
                    stack.append(element.tag)
                    if nodes > max_nodes or len(stack) > max_depth:
                        raise ValueError('AIXM XML complexity bound')
                    if len(stack) == 1:
                        version = next((v for v in VERSIONS if element.tag == '{' + v + '/message}AIXMBasicMessage'), None)
                        if version is None:
                            raise ValueError('unsupported AIXM message')
                        ns, member = '{' + version + '}', '{' + version + '/message}hasMember'
                    if len(element.attrib) > 32 or any(len(k) > 256 or len(v) > 4000 for k, v in element.attrib.items()):
                        raise ValueError('AIXM attribute bound')
                    source_id = element.get(GML + 'id')
                    if source_id is not None:
                        if not _XML_ID.fullmatch(source_id) or source_id in ids:
                            raise ValueError('invalid or duplicate AIXM XML identity')
                        ids.add(source_id)
                else:
                    if len(element.text or '') > 4000 or len(element.tail or '') > 4000:
                        raise ValueError('AIXM node text bound')
                    if len(stack) == 2:
                        if element.tag == member:
                            features += 1
                            if features > max_features:
                                raise ValueError('AIXM feature bound')
                            if len(element) != 1:
                                raise ValueError('ambiguous AIXM member')
                            consume(ns, element[0])
                            element[0].clear()
                        elif element.tag != ns + 'messageMetadata':
                            raise ValueError('unsupported AIXM root child')
                        element.clear()
                    stack.pop()
        parser.close()
    except (ET.ParseError, UnicodeError):
        raise ValueError('invalid AIXM XML') from None
    return features
