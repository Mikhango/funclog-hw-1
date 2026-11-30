# Twig

Twig is a small functional language based on the untyped lambda calculus. The main idea is to make infinite lists work without adding a separate stream type: `cons` computes the first element right away, but computes the rest only when you call `tail`. For example, `streams.twig` defines the list of all positive integers, maps squaring over it, and reads the fourth square without computing the rest.

## Run

Python 3.10+; no external dependencies. From the repository root:

```sh
python3 twig.py examples/factorial.twig  # 720
python3 twig.py examples/closures.twig   # 42
python3 twig.py examples/streams.twig    # 16
printf '%s\n' '(force (delay (+ 20 22)))' | python3 twig.py -  # 42
```

## Language guide

Each file contains one expression; `;` starts a line comment. Values include integers, `true`, `false`, `nil`, functions, promises, and list cells. Application is `(function argument)`. Functions take one argument, so apply curried functions as `((f x) y)`.

| Feature | Syntax and behavior |
| --- | --- |
| Named variables | `(let x value body)` evaluates `value` before binding it in `body`. |
| Functions and closures | `(fn x body)` captures its lexical environment. Function arguments are evaluated before the call. |
| Recursion | `(letrec f (fn x body) result)` binds `f` inside its own body and in `result`. Tail calls reuse the evaluator loop; deeply nested non-tail calls can hit Python's recursion limit. |
| Lazy evaluation | `(delay expr)` captures the expression and its environment; `(force promise)` evaluates it. Results are not memoized. `if` evaluates only the selected branch. |
| Lists and sequences | `nil` is empty. `(cons first rest)` delays `rest`, so lists can be infinite. |
| List operations | `(head xs)` returns the first item; `(tail xs)` forces the rest; `(empty? xs)` checks for `nil`. `map` is defined in the stream example. |
| Arithmetic and conditions | `(+ a b)`, `(- a b)`, `(* a b)`, `(= a b)`, `(< a b)` take two integers. `(if condition yes no)` requires a boolean. |
| File I/O | Not available inside Twig. The CLI reads UTF-8 files or stdin and prints the final value. |

```lisp
(let from-ten (cons 10 (cons 11 nil))
  (head (tail from-ten)))  ; 11
```

## How it works

The parser turns parentheses into nested tuples. A function stores its body and the bindings that were in scope when it was defined. To call a recursive function, the interpreter adds the function itself to those bindings along with its argument. This avoids having to modify the original environment.

Promises store an expression and its bindings the same way functions do, but have no argument. For a quick check that the tail really is lazy, try `(head (cons 7 missing))`: it returns `7` even though `missing` is not defined. Replacing `head` with `tail` gives an error.

## Development and AI use

Generative AI was used during development. It gave me some hints during realization.
