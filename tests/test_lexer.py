import glob
import os
import unittest

from pygments.token import (
    Comment, Error, Keyword, Name, Number, Operator, Punctuation, String,
    Whitespace,
)

from morloclexer.lexer import MorlocLexer

GOLDEN = os.environ.get(
    'MORLOC_TEST_SUITE',
    os.path.join(os.path.dirname(__file__), '..', '..', '..',
                 'compiler', 'morloc', 'test-suite'))


def lex(code):
    toks = [(t, v) for t, v in MorlocLexer().get_tokens(code)
            if t is not Whitespace and v.strip()]
    return toks


def tok(code, text):
    for t, v in lex(code):
        if v == text:
            return t
    raise AssertionError('%r not lexed as a token in %r: %r'
                         % (text, code, lex(code)))


class Keywords(unittest.TestCase):

    def test_reserved(self):
        for kw in ['module', 'import', 'export', 'source', 'from', 'where',
                   'as', 'hiding', 'type', 'newtype', 'deriving', 'data', 'record',
                   'object', 'class', 'instance', 'effect', 'escapable',
                   'infixl', 'infixr', 'infix', 'match', 'let', 'in', 'do']:
            self.assertEqual(tok(kw + ' x', kw), Keyword.Reserved, kw)

    def test_table_is_a_name(self):
        self.assertEqual(tok('table = 1', 'table'), Name)

    def test_constants(self):
        for c in ['True', 'False', 'Null', 'Inf', 'NaN']:
            self.assertEqual(tok('x = ' + c, c), Keyword.Constant, c)

    def test_negative_inf(self):
        self.assertEqual(tok('x = -Inf', '-Inf'), Keyword.Constant)
        self.assertEqual(tok('x = -NaN', '-NaN'), Keyword.Constant)


class Numbers(unittest.TestCase):

    def test_negative_literal(self):
        self.assertEqual(tok('f -1', '-1'), Number.Integer)
        self.assertEqual(tok('f -1.5', '-1.5'), Number.Float)
        self.assertEqual(tok('f -0x1F', '-0x1F'), Number.Hex)

    def test_subtraction(self):
        self.assertEqual(lex('a-1'),
                         [(Name, 'a'), (Operator, '-'), (Number.Integer, '1')])

    def test_numeric_getter(self):
        self.assertEqual(lex('x.1.2'),
                         [(Name, 'x'), (Operator, '.'), (Number.Integer, '1'),
                          (Operator, '.'), (Number.Integer, '2')])

    def test_slice_colons(self):
        self.assertEqual(lex('xs.[::-1]'),
                         [(Name, 'xs'), (Operator, '.'), (Punctuation, '['),
                          (Operator, ':'), (Operator, ':'),
                          (Number.Integer, '-1'), (Punctuation, ']')])


class Names(unittest.TestCase):

    def test_tick_name(self):
        self.assertEqual(tok("f :: T 'col_name", "'col_name"), String.Symbol)

    def test_backtick_name(self):
        self.assertEqual(tok('source Py from "a.py" (`my-fn` as f)', '`my-fn`'),
                         Name.Function)

    def test_unicode_names(self):
        self.assertEqual(tok('名前 = 1', '名前'), Name)
        self.assertEqual(tok('x :: Über', 'Über'), Name.Class)

    def test_no_label_colon(self):
        self.assertEqual(lex('x:xs'),
                         [(Name, 'x'), (Operator, ':'), (Name, 'xs')])


class Intrinsics(unittest.TestCase):

    def test_intrinsic(self):
        self.assertEqual(tok('x = @version', '@version'), Name.Builtin)
        self.assertEqual(tok('(@streamLayout s)', '@streamLayout'),
                         Name.Builtin)

    def test_as_pattern(self):
        self.assertEqual(lex('f x@lst = x'),
                         [(Name, 'f'), (Name, 'x'), (Operator, '@'),
                          (Name, 'lst'), (Operator, '='), (Name, 'x')])

    def test_label_in_type(self):
        self.assertEqual(lex('f :: n@Int -> Int')[2:5],
                         [(Name, 'n'), (Operator, '@'), (Name.Class, 'Int')])


class Comments(unittest.TestCase):

    def test_directive(self):
        self.assertEqual(lex("--' @check.path w"),
                         [(Comment.Special, "--' "),
                          (Name.Decorator, '@check.path'),
                          (String, ' w')])

    def test_flag_directive(self):
        self.assertEqual(tok("--' @unroll\nx = 1", '@unroll'), Name.Decorator)
        self.assertEqual(tok("--' @unroll\nx = 1", 'x'), Name)

    def test_prose(self):
        self.assertEqual(tok("--' Sort the lines", 'Sort the lines'),
                         Comment.Special)
        self.assertEqual(tok("--' \\@escaped", '\\@escaped'), Comment.Special)

    def test_empty_docstring_line_ends(self):
        self.assertEqual(tok("--'\nfoo :: Int", 'foo'), Name)

    def test_empty_group_line_ends(self):
        self.assertEqual(tok("--*\nfoo :: Int", 'foo'), Name)

    def test_group(self):
        self.assertEqual(tok('--* group: Math', 'group'), Name.Label)
        self.assertEqual(tok('--* group: Math', 'Math'), Name.Label)

    def test_reserved_marker(self):
        self.assertEqual(tok('--^ x', '--^'), Error)


class Strings(unittest.TestCase):

    def test_interpolation_with_braces(self):
        toks = lex('"a #{ {x = 1}.x } b"')
        self.assertEqual(toks[-3:], [(String.Interpol, '}'), (String, ' b'),
                                     (String, '"')])

    def test_triple_quote_run(self):
        toks = lex("x = ''''a'''' + y")
        self.assertEqual(toks[-1], (Name, 'y'))
        self.assertEqual(toks[-2], (Operator, '+'))


class Corpus(unittest.TestCase):

    def test_golden_files_lex_without_errors(self):
        files = glob.glob(os.path.join(GOLDEN, '**', '*.loc'), recursive=True)
        if not files:
            self.skipTest('no morloc test suite at ' + GOLDEN)
        lexer = MorlocLexer()
        bad = {}
        for f in files:
            with open(f, encoding='utf-8') as h:
                errs = [v for t, v in lexer.get_tokens(h.read()) if t is Error]
            if errs and '--^' not in errs:
                bad[f] = errs
        self.assertEqual(bad, {})


if __name__ == '__main__':
    unittest.main()


class Namespaces(unittest.TestCase):

    def test_qualified_term(self):
        self.assertEqual(tok('Map.lookup k m', 'Map'), Name.Namespace)
        self.assertEqual(tok('Map.lookup k m', 'lookup'), Name)

    def test_qualified_constructor_and_type(self):
        self.assertEqual(tok('f :: M.Color -> Int', 'M'), Name.Namespace)
        self.assertEqual(tok('f :: M.Color -> Int', 'Color'), Name.Class)

    def test_qualified_operator(self):
        self.assertEqual(tok('x M.<> y', 'M'), Name.Namespace)

    def test_spaced_composition_is_not_a_namespace(self):
        self.assertEqual(tok('Just . f', 'Just'), Name.Class)

    def test_hiding(self):
        self.assertEqual(tok('import m hiding (a)', 'hiding'), Keyword.Reserved)

