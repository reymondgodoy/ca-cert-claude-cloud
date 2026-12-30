import unittest

from shop.sales_import import iter_sales


def rows(*chunks):
    return list(iter_sales(iter(chunks)))


def bytewise(data):
    return [data[i:i + 1] for i in range(len(data))]


class SalesImportTests(unittest.TestCase):
    def test_basic_and_empty(self):
        self.assertEqual(rows(), [])
        self.assertEqual(rows(b"", b""), [])
        self.assertEqual(rows(b"a,1\nb,2"), [("a", 1), ("b", 2)])
        self.assertEqual(rows(b"a,1\r\nb,2\r\n"), [("a", 1), ("b", 2)])
        self.assertEqual(rows(b",5\n"), [("", 5)])

    def test_whitespace_preserved(self):
        self.assertEqual(rows(b"  a b ,007\n"), [("  a b ", 7)])

    def test_bom(self):
        self.assertEqual(rows(b"\xef\xbb\xbfa,1"), [("a", 1)])
        self.assertEqual(rows(*bytewise(b"\xef\xbb\xbfa,1")), [("a", 1)])
        self.assertEqual(rows(b"", b"\xef", b"\xbb\xbfa,1"), [("a", 1)])
        self.assertEqual(rows(b"\xef\xbb\xbf"), [])
        self.assertEqual(rows(b"\xef\xbb\xbf\xef\xbb\xbfa,1"), [("\ufeffa", 1)])
        self.assertEqual(rows(b"a,1\n\xef\xbb\xbfb,2"), [("a", 1), ("\ufeffb", 2)])

    def test_multibyte_splits(self):
        data = "caf\u00e9 \u20ac \U0001f600,12\n".encode()
        self.assertEqual(rows(*bytewise(data)), [("caf\u00e9 \u20ac \U0001f600", 12)])

    def test_quotes(self):
        data = b'"a,""b""\r\nc\rd",3\r\n"",4\n'
        expected = [('a,"b"\r\nc\rd', 3), ("", 4)]
        self.assertEqual(rows(data), expected)
        self.assertEqual(rows(*bytewise(data)), expected)
        self.assertEqual(rows(b'a,"5"'), [("a", 5)])

    def test_crlf_split(self):
        self.assertEqual(rows(b"a,1\r", b"\nb,2"), [("a", 1), ("b", 2)])

    def test_malformed(self):
        bad = [
            b"a,1\n\nb,2", b"\n", b"\r\n", b"a,1\n\n", b"a", b"a,1,2", b"a,", b",",
            b"a,x", b"a,-1", b"a,1.0", b"a,\xd9\xa1", b"a, 1", b"a,1 ",
            b"a,1\rb,2", b"a,1\r", b'a"b,1', b'"a"b,1', b'a,"1"x', b'"a,1',
            b'"a",1"', b'a,1"', b"a,2147483648", b"a,99999999999999999999999",
            b'"a""",1\n"x', b"\xff", b"a,1\n\xc3",
        ]
        for data in bad:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    rows(data)
                with self.assertRaises(ValueError):
                    rows(*bytewise(data))

    def test_bad_split_data_also_rejected(self):
        for data in (b'"a"b,1', b"a,1\rb,2", b"a,1,2"):
            with self.assertRaises(ValueError):
                rows(*bytewise(data))

    def test_numeric_bounds(self):
        self.assertEqual(rows(b"a,2147483647"), [("a", 2147483647)])
        self.assertEqual(rows(b"a,0000000000000002147483647"), [("a", 2147483647)])
        self.assertEqual(rows(b"a,0"), [("a", 0)])
        self.assertEqual(rows(b"a,000"), [("a", 0)])

    def test_non_bytes_rejected(self):
        with self.assertRaises(TypeError):
            rows("a,1")

    def test_rows_before_error_are_yielded(self):
        it = iter_sales([b"a,1\nb,2\n\xff,3\n"])
        self.assertEqual(next(it), ("a", 1))
        self.assertEqual(next(it), ("b", 2))
        with self.assertRaises(ValueError):
            next(it)
        it = iter_sales([b"a,1\nb,x\nc,3\n"])
        self.assertEqual(next(it), ("a", 1))
        with self.assertRaises(ValueError):
            next(it)

    def test_lazy_consumption(self):
        pulled = []

        def source():
            for c in (b"a,1\n", b"b,2\n", b"c,3\n"):
                pulled.append(c)
                yield c
            raise AssertionError("over-read")

        it = iter_sales(source())
        self.assertEqual(pulled, [])
        self.assertEqual(next(it), ("a", 1))
        self.assertEqual(len(pulled), 1)
        self.assertEqual(next(it), ("b", 2))
        self.assertEqual(len(pulled), 2)

    def test_one_chunk_many_rows_does_not_pull_more(self):
        def source():
            yield b"a,1\nb,2\n"
            raise AssertionError("over-read")

        it = iter_sales(source())
        self.assertEqual(next(it), ("a", 1))
        self.assertEqual(next(it), ("b", 2))


if __name__ == "__main__":
    unittest.main()
