"""Lazy import of sales rows from a fragmented UTF-8 CSV byte stream."""

import codecs

MAX_CENTS = 2147483647
_DIGITS = frozenset("0123456789")

# Parser states.
_FIELD_START = 0   # at the start of a field
_UNQUOTED = 1      # inside an unquoted field
_QUOTED = 2        # inside a quoted field
_QUOTE_SEEN = 3    # a quoted field closed; expecting delimiter or row end
_CR = 4            # saw CR outside quotes; expecting LF


def _cents(text):
    if not text or any(c not in _DIGITS for c in text):
        raise ValueError("cents must be one or more ASCII digits")
    digits = text.lstrip("0")
    if len(digits) > 10 or (digits and int(digits) > MAX_CENTS):
        raise ValueError("cents exceed %d" % MAX_CENTS)
    return int(digits) if digits else 0


class _Parser:
    def __init__(self):
        self.state = _FIELD_START
        self.fields = []
        self.buf = []

    def _end_field(self):
        self.fields.append("".join(self.buf))
        self.buf = []

    def _end_row(self):
        self._end_field()
        fields, self.fields = self.fields, []
        self.state = _FIELD_START
        if len(fields) != 2:
            raise ValueError("each record needs exactly two fields")
        return fields[0], _cents(fields[1])

    def feed(self, text):
        """Yield each row completed by ``text``, as soon as it completes."""
        for ch in text:
            st = self.state
            if st == _CR:
                if ch != "\n":
                    raise ValueError("lone CR outside quotes")
                yield self._end_row()
            elif st == _QUOTED:
                if ch == '"':
                    self.state = _QUOTE_SEEN
                else:
                    self.buf.append(ch)
            elif st == _QUOTE_SEEN and ch == '"':
                self.buf.append('"')
                self.state = _QUOTED
            elif ch == ",":
                if self.fields:
                    raise ValueError("too many fields")
                self._end_field()
                self.state = _FIELD_START
            elif ch == "\n" or ch == "\r":
                if st == _FIELD_START and not self.fields and not self.buf:
                    raise ValueError("blank line")
                if ch == "\r":
                    self.state = _CR
                else:
                    yield self._end_row()
            elif st == _FIELD_START and ch == '"':
                self.state = _QUOTED
            elif st == _UNQUOTED:
                if ch == '"':
                    raise ValueError("quote in unquoted field")
                self.buf.append(ch)
            elif st == _FIELD_START:
                self.buf.append(ch)
                self.state = _UNQUOTED
            else:  # _QUOTE_SEEN followed by something else
                raise ValueError("text after closing quote")

    def finish(self):
        st = self.state
        if st == _QUOTED:
            raise ValueError("unclosed quote")
        if st == _CR:
            raise ValueError("lone CR outside quotes")
        if st == _FIELD_START and not self.fields and not self.buf:
            return  # stream ended on a row boundary
        yield self._end_row()


def iter_sales(chunks):
    """Yield ``(description, cents)`` for each row of a CSV byte stream.

    ``chunks`` is any iterable of ``bytes`` fragments (empty ones allowed).
    Input is consumed lazily; ValueError is raised on the first malformed row.
    """
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    parser = _Parser()
    at_start = True

    def texts(chunk):
        # Yield decoded text pieces; on invalid bytes, still deliver the
        # text decoded before the bad byte, then raise.
        state = decoder.getstate()
        try:
            yield decoder.decode(chunk)
            return
        except UnicodeDecodeError:
            decoder.setstate(state)
        for i in range(len(chunk)):
            yield decoder.decode(chunk[i:i + 1])

    for chunk in chunks:
        if not isinstance(chunk, bytes):
            raise TypeError("chunks must be bytes")
        for text in texts(chunk):
            if at_start and text:
                at_start = False
                if text[0] == "\ufeff":
                    text = text[1:]
            yield from parser.feed(text)
    text = decoder.decode(b"", final=True)
    if at_start and text and text[0] == "\ufeff":
        text = text[1:]
    yield from parser.feed(text)
    yield from parser.finish()
