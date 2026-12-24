"""Reads, from the TEXT of FuelPhaseMonitor.lua, how the script builds its journal header (case MSFS-01): the fixed list, METRIC_COLUMNS with their 4th flag
(min_/max_/sd_ columns), the position names, ENGINE_COLUMNS and the two last names, plus the version, the timings and the phases. A small reader of that one
construction, not a Lua parser: it raises ValueError when the script no longer has the shape it expects. Standard library only."""
import re


def _find(pattern, text, what, flags=0):
    m = re.search(pattern, text, flags)
    if m is None:
        raise ValueError('FuelPhaseMonitor.lua: ' + what + ' not found (the script changed shape?)')
    return m


def parse(text):
    """{ header, metric, engine, version, timing, phases }; `metric` is a list of (key, name, digits, flag), `engine` of (key, name, digits)."""
    version = _find(r'local VERSION = "([^"]+)"', text, 'VERSION').group(1)
    timing = [int(x) for x in _find(r'local SAMPLE_SEC, WINDOW_SEC, MAX_GAP_SEC = (\d+), (\d+), (\d+)', text, 'the timings').groups()]
    phases = re.findall(r'"(\w+)"', _find(r'local PHASES = \{([^}]*)\}', text, 'PHASES').group(1))
    metric_block = _find(r'local METRIC_COLUMNS = \{(.*?)\n\}', text, 'METRIC_COLUMNS', re.S).group(1)
    metric = [(k, n, int(d), f == 'true') for k, n, d, f in re.findall(r'\{"(\w+)", "(\w+)", (\d+)(?:, (true))?\}', metric_block)]
    engine_block = _find(r'local ENGINE_COLUMNS = \{(.*?)\n\}', text, 'ENGINE_COLUMNS', re.S).group(1)
    engine = [(k, n, int(d)) for k, n, d in re.findall(r'\{"(\w+)", "(\w+)", (\d+)\}', engine_block)]
    fixed = re.findall(r'"([^"]+)"', _find(r'local header = \{([^}]*)\}', text, 'the fixed header list').group(1))
    prefixes = re.findall(r'"([^"]+)"', _find(r'for _, prefix in ipairs\(\{([^}]*)\}\)', text, 'the min/max/sd prefixes').group(1))
    position = re.findall(r'"([^"]+)"', _find(r'for _, name in ipairs\(\{("start_altitude[^}]*)\}\) do header', text, 'the position names').group(1))
    last = re.findall(r'"([^"]+)"', _find(r'header\[#header \+ 1\], header\[#header \+ 2\] = ([^\n]*)', text, 'the two last names').group(1))
    if not (metric and engine and fixed and prefixes and position and len(last) == 2):
        raise ValueError('FuelPhaseMonitor.lua: a part of the header construction is empty')
    header = list(fixed)
    for _key, name, _digits, flag in metric:
        header.append('mean_' + name)
        if flag:
            header += [p + name for p in prefixes]
    header += position
    header += [name for _key, name, _digits in engine]
    header += last
    return {'header': header, 'metric': metric, 'engine': engine, 'version': version, 'timing': timing, 'phases': phases}
