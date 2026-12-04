"""Cumulative finite JSON-tree budget for pure author fact readers."""
import json


def encoded(value):
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError('invalid fact JSON') from None


class _Fact:
    __slots__ = ('_data', 'size', 'owner', 'attached')
    def __init__(self, data, size, owner):
        self._data, self.size, self.owner, self.attached = data, size, owner, False


class Budget:
    """One read, including discarded intermediate facts; no shared-child credit."""
    def __init__(self, limit):
        if type(limit) is not int or not 1 <= limit <= 16000000:
            raise ValueError('invalid fact budget')
        self.limit, self.used = limit, 0

    def _value(self, value):
        if not isinstance(value, _Fact):
            return value, 0
        if value.owner is not self or value.attached:
            raise ValueError('fact subtree reused or belongs to another budget')
        value.attached = True
        return value._data, value.size

    def _keep(self, data, credit):
        text = encoded(data)
        size = len(text)
        if size < credit:
            raise ValueError('invalid fact subtree size')
        self.used += size - credit
        if self.used > self.limit:
            raise ValueError('retained fact JSON bound')
        # Freeze the retained JSON against mutation through the caller's inputs.
        return _Fact(json.loads(text), size, self)

    def object(self, values):
        if not isinstance(values, dict) or any(not isinstance(k, str) for k in values):
            raise ValueError('fact object required')
        data, credit = {}, 0
        for key, value in values.items():
            data[key], n = self._value(value)
            credit += n
        return self._keep(data, credit)

    def array(self, values):
        if not isinstance(values, (list, tuple)):
            raise ValueError('fact array required')
        data, credit = [], 0
        for value in values:
            item, n = self._value(value)
            data.append(item)
            credit += n
        return self._keep(data, credit)

    def finish(self, root):
        if not isinstance(root, _Fact) or root.owner is not self or root.attached:
            raise ValueError('unattached fact root required')
        root.attached = True
        return json.loads(encoded(root._data))
