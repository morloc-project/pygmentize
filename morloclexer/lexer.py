"""
    pygments.lexers.morloc
    ~~~~~~~~~~~~~~~~~~~~~~

    Lexer for the Morloc language.

    Based on the morloc compiler grammar (Lexer.hs and Parser.y).

    :copyright: Copyright 2016-2026 by Zebulun Arendsee, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""

from pygments import unistring as uni
from pygments.lexer import RegexLexer, bygroups, default, include, words
from pygments.token import (
    Comment, Error, Keyword, Name, Number, Operator, Punctuation,
    String, Whitespace,
)

__all__ = ['MorlocLexer']

# Not directly after an operand: a "-" or "@" glued to an operand is
# subtraction or an as-pattern, not a literal or an intrinsic.
NOT_AFTER_OPERAND = r"""(?<![\w')\]}"])"""

NEG = r'(?:' + NOT_AFTER_OPERAND + r'-)?'

UPPER = '[' + uni.Lu + uni.Lt + ']'
LOWER_START = r'[^\W\d' + uni.Lu + uni.Lt + ']'
END = r"(?![\w'])"


class MorlocLexer(RegexLexer):
    """
    Morloc language syntax highlighter.
    """
    name = "Morloc"
    aliases = ["morloc"]
    filenames = ["*.loc"]
    mimetypes = ['text/x-morloc']

    tokens = {
        'root': [
            (r'\s+', Whitespace),

            (r'--\*[ \t]*', Comment.Special, 'group_annotation'),
            (r"--'[ \t]*", Comment.Special, 'docstring'),
            (r'(--\^)([^\n]*)', bygroups(Error, Comment.Single)),
            (r'--[^\n]*', Comment.Single),
            (r'\{-', Comment.Multiline, 'comment'),

            (r"'''", String, 'triple_single_string'),
            (r'"""', String, 'triple_double_string'),
            (r'"', String, 'string'),

            # Type-level string: 'name
            (r"'(?:" + LOWER_START + '|' + UPPER + r")[\w']*", String.Symbol),

            # Quoted foreign name in a source list: `name`
            (r'`[^`\n]+`', Name.Function),

            (r"%inline" + END, Comment.Preproc),

            (NOT_AFTER_OPERAND + '@' + LOWER_START + r"[\w']*", Name.Builtin),

            (words((
                'module', 'import', 'export', 'source', 'from', 'where',
                'as', 'hiding', 'type', 'newtype', 'deriving', 'data', 'record',
                'object', 'class', 'instance', 'effect', 'escapable',
                'infixl', 'infixr', 'infix', 'match',
                'let', 'in', 'do',
            ), prefix=r'(?<![\w\'])', suffix=END), Keyword.Reserved),

            (NOT_AFTER_OPERAND + r'-(Inf|NaN)' + END, Keyword.Constant),
            (r"(?<![\w'])(True|False|Null|Inf|NaN)" + END, Keyword.Constant),

            (NEG + r'0[xX][0-9a-fA-F]+', Number.Hex),
            (NEG + r'0[oO][0-7]+', Number.Oct),
            (NEG + r'0[bB][01]+', Number.Bin),
            (NEG + r'[0-9]+\.[0-9]+([eE][+-]?[0-9]+)?', Number.Float),
            (NEG + r'[0-9]+[eE][+-]?[0-9]+', Number.Float),
            (NEG + r'[0-9]+', Number.Integer),

            # Positional getter: x.1
            (r'(\.)([0-9]+)', bygroups(Operator, Number.Integer)),
            # Slice: xs.[1:3]
            (r'(\.)(\[)', bygroups(Operator, Punctuation), 'slice'),

            (r'[(){}\[\],;]', Punctuation),

            (r'\\', Operator),

            (r"_(?![\w'])", Name.Builtin.Pseudo),

            (r'[:!$%&*+./<=>?@\\^|~#-]+', Operator),

            # Namespace qualifier: Map.lookup, M.Red, M.<>
            (r"(" + UPPER + r"[\w']*)(\.)(?=[A-Za-z]|[:!$%&*+/<=>?@\\^|~#-])",
             bygroups(Name.Namespace, Punctuation)),
            (UPPER + r"[\w']*", Name.Class),
            (LOWER_START + r"[\w']*", Name),
        ],

        'comment': [
            (r'[^{}-]+', Comment.Multiline),
            (r'\{-', Comment.Multiline, '#push'),
            (r'-\}', Comment.Multiline, '#pop'),
            (r'[{}-]', Comment.Multiline),
        ],

        # --* group: <name>  or  --* <description>
        'group_annotation': [
            (r'(group)(:[ \t]*)', bygroups(Name.Label, Punctuation),
             'group_value'),
            (r'[^\n]+', Comment.Special, '#pop'),
            default('#pop'),
        ],

        'group_value': [
            (r'[^\n]+', Name.Label, '#pop:2'),
            default('#pop:2'),
        ],

        # --' @directive value  or  --' prose
        'docstring': [
            (r'@\S+', Name.Decorator, 'docstring_value'),
            (r'[^\n]+', Comment.Special, '#pop'),
            default('#pop'),
        ],

        'docstring_value': [
            (r'[^\n]+', String, '#pop:2'),
            default('#pop:2'),
        ],

        # Inside a slice bracket every ':' stands alone
        'slice': [
            (r'\]', Punctuation, '#pop'),
            (r':', Operator),
            (r'[(\[]|\{(?!-)', Punctuation, 'nested'),
            include('root'),
        ],

        'nested': [
            (r'[)\]}]', Punctuation, '#pop'),
            (r'[(\[]|\{(?!-)', Punctuation, '#push'),
            include('root'),
        ],

        'string': [
            (r'[^"\\#\n]+', String),
            (r'#\{', String.Interpol, 'interp'),
            (r'\\.', String.Escape),
            (r'#', String),
            (r'"', String, '#pop'),
        ],

        'interp': [
            (r'\}', String.Interpol, '#pop'),
            (r'\{(?!-)', Punctuation, 'nested'),
            include('root'),
        ],

        # A run of more quotes than the delimiter closes at its end
        'triple_single_string': [
            (r"'''(?!')", String, '#pop'),
            (r'#\{', String.Interpol, 'interp'),
            (r"[^'\\#]+", String),
            (r'\\.', String.Escape),
            (r'#', String),
            (r"'", String),
        ],

        'triple_double_string': [
            (r'"""(?!")', String, '#pop'),
            (r'#\{', String.Interpol, 'interp'),
            (r'[^"\\#]+', String),
            (r'\\.', String.Escape),
            (r'#', String),
            (r'"', String),
        ],
    }
