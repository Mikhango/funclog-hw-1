import operator
import re
import sys
from dataclasses import dataclass
from pathlib import Path


class TwigError(Exception):
    pass


IDENTIFIER = re.compile(r"[a-zA-Z_][a-zA-Z0-9_?-]*")
OPERATORS = {"+": operator.add, "-": operator.sub, "*": operator.mul,
             "=": operator.eq, "<": operator.lt}
ARITY = {**dict.fromkeys(OPERATORS, 2), "let": 3, "letrec": 3, "fn": 2,
         "if": 3, "delay": 1, "force": 1, "cons": 2, "head": 1,
         "tail": 1, "empty?": 1}
CONSTANTS = {"true": True, "false": False, "nil": None}


def parse(source):
    tokens = iter(re.findall(r";[^\n]*|[()]|[^\s();]+", source))
    tokens = (token for token in tokens if not token.startswith(";"))

    def read_token(token):
        if token is None:
            raise TwigError("expected an expression, reached end of input")
        if token == ")":
            raise TwigError("unexpected ')'")
        if token == "(":
            items = []
            while (item := next(tokens, None)) is not None:
                if item == ")":
                    if not items:
                        raise TwigError("empty application")
                    return tuple(items)
                items.append(read_token(item))
            raise TwigError("missing ')'")
        if re.fullmatch(r"-?[0-9]+", token):
            return int(token)
        if IDENTIFIER.fullmatch(token) or token in OPERATORS:
            return token
        raise TwigError(f"invalid token: {token}")

    result = read_token(next(tokens, None))
    if next(tokens, None) is not None:
        raise TwigError("expected exactly one top-level expression")
    return result


@dataclass(frozen=True)
class Closure:
    parameter: str
    body: object
    environment: tuple
    name: str | None = None


@dataclass(frozen=True)
class Promise:
    expression: object
    environment: tuple


@dataclass(frozen=True)
class Pair:
    first: object
    rest: Promise


def identifier(value):
    if (not isinstance(value, str) or not IDENTIFIER.fullmatch(value)
            or value in ARITY or value in CONSTANTS):
        raise TwigError("expected a non-reserved identifier")
    return value


def evaluate(expression, environment=()):
    while True:
        if isinstance(expression, int):
            return expression
        if isinstance(expression, str):
            if expression in CONSTANTS:
                return CONSTANTS[expression]
            for name, value in environment:
                if name == expression:
                    return value
            raise TwigError(f"unbound name: {expression}")

        form, *args = expression
        if isinstance(form, str) and form in ARITY:
            if len(args) != ARITY[form]:
                raise TwigError(f"{form} expects {ARITY[form]} operand(s)")
            if form == "if":
                condition, when_true, when_false = args
                result = evaluate(condition, environment)
                if type(result) is not bool:
                    raise TwigError("if expects a boolean condition")
                expression = when_true if result else when_false
            elif form in ("let", "letrec"):
                name, definition, expression = args
                name = identifier(name)
                if form == "letrec":
                    if (not isinstance(definition, tuple) or len(definition) != 3
                            or definition[0] != "fn"):
                        raise TwigError("letrec expects a literal function")
                    _, parameter, body = definition
                    value = Closure(identifier(parameter), body, environment, name)
                else:
                    value = evaluate(definition, environment)
                environment = ((name, value),) + environment
            elif form == "fn":
                parameter, body = args
                return Closure(identifier(parameter), body, environment)
            elif form == "delay":
                return Promise(args[0], environment)
            elif form == "force":
                promise = evaluate(args[0], environment)
                if not isinstance(promise, Promise):
                    raise TwigError("force expects a promise")
                expression, environment = promise.expression, promise.environment
            elif form == "cons":
                first, rest = args
                return Pair(evaluate(first, environment), Promise(rest, environment))
            elif form == "empty?":
                return evaluate(args[0], environment) is None
            elif form in ("head", "tail"):
                pair = evaluate(args[0], environment)
                if not isinstance(pair, Pair):
                    raise TwigError(f"{form} expects a nonempty list")
                if form == "head":
                    return pair.first
                expression, environment = pair.rest.expression, pair.rest.environment
            else:
                left, right = (evaluate(arg, environment) for arg in args)
                if type(left) is not int or type(right) is not int:
                    raise TwigError(f"{form} expects integers")
                return OPERATORS[form](left, right)
        else:
            if len(args) != 1:
                raise TwigError("function application expects one argument")
            function = evaluate(form, environment)
            if not isinstance(function, Closure):
                raise TwigError("cannot call a non-function")
            argument = evaluate(args[0], environment)
            environment = function.environment
            if function.name is not None:
                environment = ((function.name, function),) + environment
            environment = ((function.parameter, argument),) + environment
            expression = function.body


def display(value):
    if type(value) is bool:
        return "true" if value else "false"
    if value is None:
        return "nil"
    if isinstance(value, Pair):
        return f"(cons {display(value.first)} <lazy tail>)"
    if isinstance(value, Closure):
        return "<function>"
    if isinstance(value, Promise):
        return "<promise>"
    return str(value)


def main():
    if len(sys.argv) != 2:
        print("usage: python3 twig.py FILE | -", file=sys.stderr)
        return 2
    try:
        source = sys.stdin.read() if sys.argv[1] == "-" else Path(sys.argv[1]).read_text(encoding="utf-8")
        print(display(evaluate(parse(source))))
    except RecursionError:
        print("twig: nesting limit exceeded", file=sys.stderr)
        return 1
    except (TwigError, OSError, ValueError) as error:
        print(f"twig: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
