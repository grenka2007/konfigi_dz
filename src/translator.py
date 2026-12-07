"""Синтаксический разбор и вычисление констант варианта 23."""

import operator
from pathlib import Path
import re

from lark import Lark, Transformer, UnexpectedInput, v_args
from lark.exceptions import VisitError


GRAMMAR = Path(__file__).with_name("language.lark")
PARSER = Lark.open(str(GRAMMAR), parser="lalr", propagate_positions=True)
OPERATIONS = {"+": (2, operator.add), "-": (2, operator.sub),
              "abs": (1, abs), "chr": (1, chr)}
INVALID_XML = re.compile(
    r"[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]"
)


class ConfigError(ValueError):
    """Ошибка исходного документа с координатами."""


def fail(token, message):
    raise ConfigError(f"{token.line}:{token.column}: {message}")


def xml_text(token, value):
    if INVALID_XML.search(value):
        fail(token, "символ недопустим в XML 1.0")
    return value


def bind(mapping, name, value):
    if name in mapping:
        fail(name, f"повтор имени {name}")
    mapping[str(name)] = value


@v_args(inline=True)
class Evaluator(Transformer):
    """Вычисляет объявления в порядке следования в документе."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def binary(self, token):
        return int(token, 2)

    def decimal(self, token):
        return int(token)

    def string(self, token):
        return xml_text(token, token[2:-1])

    def array(self, *values):
        return list(values)

    def pair(self, name, value):
        return name, value

    def dictionary(self, *pairs):
        result = {}
        for name, value in pairs:
            bind(result, name, value)
        return result

    def declaration(self, name, value):
        bind(self.constants, name, value)

    def reference(self, name):
        if name not in self.constants:
            fail(name, f"неизвестная константа {name}")
        return self.constants[name]

    def expression(self, op, *args):
        count, function = OPERATIONS[op]
        if len(args) != count:
            fail(op, f"{op} ожидает аргументов: {count}")
        if any(type(value) is not int for value in args):
            fail(op, f"{op} принимает только числа")
        try:
            result = function(*args)
        except (ValueError, OverflowError):
            fail(op, "код символа вне диапазона Unicode")
        return xml_text(op, result) if op == "chr" else result

    def start(self, *items):
        return items[-1]


def translate(source):
    """Возвращает число, строку, список или словарь."""
    try:
        return Evaluator().transform(PARSER.parse(source))
    except UnexpectedInput as error:
        context = error.get_context(source).rstrip()
        raise ConfigError(
            f"{error.line}:{error.column}: ошибка синтаксиса\n{context}"
        ) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ValueError):
            raise ConfigError(str(error.orig_exc)) from error
        raise
