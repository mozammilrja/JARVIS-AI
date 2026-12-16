"""Restricted expression evaluator and ``${...}`` interpolation for workflow DAGs.

No ``eval``: expressions are parsed with :mod:`ast` and only a whitelist of node types
is interpreted (comparisons, boolean logic, literals, and attribute/index lookups into
the run context). Anything else is rejected at save time.
"""

from __future__ import annotations

import ast
import re
from typing import Any

MAX_EXPR = 300
_PLACEHOLDER = re.compile(r"\$\{\s*([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z0-9_\-]+)*)\s*\}")
_NAMES = {"true": True, "false": False, "null": None, "True": True, "False": False, "None": None}
_CMP = {
    ast.Eq: lambda a, b: a == b,
    ast.NotEq: lambda a, b: a != b,
    ast.Lt: lambda a, b: a < b,
    ast.LtE: lambda a, b: a <= b,
    ast.Gt: lambda a, b: a > b,
    ast.GtE: lambda a, b: a >= b,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
}


class ExprError(ValueError):
    pass


def _get(obj: Any, key: Any) -> Any:
    if isinstance(obj, dict):
        return obj.get(key)
    if isinstance(obj, list) and isinstance(key, int) and -len(obj) <= key < len(obj):
        return obj[key]
    if isinstance(obj, list) and key == "length":
        return len(obj)
    return None


def lookup(path: str, ctx: dict[str, Any]) -> Any:
    cur: Any = ctx
    for seg in path.split("."):
        cur = _get(cur, int(seg) if seg.lstrip("-").isdigit() else seg)
    return cur


def compile_expr(expr: str) -> ast.Expression:
    if len(expr) > MAX_EXPR:
        raise ExprError("expression too long")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ExprError(f"invalid expression: {exc.msg}") from exc
    for node in ast.walk(tree):
        ok = (
            isinstance(
                node,
                ast.Expression
                | ast.BoolOp
                | ast.And
                | ast.Or
                | ast.UnaryOp
                | ast.Not
                | ast.USub
                | ast.Compare
                | ast.Constant
                | ast.Name
                | ast.Load
                | ast.Attribute
                | ast.Subscript
                | ast.List
                | ast.Tuple,
            )
            or type(node) in _CMP
        )
        if not ok:
            raise ExprError(f"{type(node).__name__} is not allowed in expressions")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ExprError("private attributes are not allowed")
    return tree


def _eval(node: ast.AST, ctx: dict[str, Any]) -> Any:
    if isinstance(node, ast.Expression):
        return _eval(node.body, ctx)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return _NAMES[node.id] if node.id in _NAMES else ctx.get(node.id)
    if isinstance(node, ast.Attribute):
        return _get(_eval(node.value, ctx), node.attr)
    if isinstance(node, ast.Subscript):
        return _get(_eval(node.value, ctx), _eval(node.slice, ctx))
    if isinstance(node, ast.List | ast.Tuple):
        return [_eval(e, ctx) for e in node.elts]
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, ctx)
        if isinstance(node.op, ast.Not):
            return not v
        if isinstance(v, int | float) and not isinstance(v, bool):
            return -v
        raise ExprError("unary minus needs a number")
    if isinstance(node, ast.BoolOp):
        vals = (_eval(v, ctx) for v in node.values)
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.Compare):
        left = _eval(node.left, ctx)
        for op, comp in zip(node.ops, node.comparators, strict=True):
            right = _eval(comp, ctx)
            try:
                ok = _CMP[type(op)](left, right)
            except TypeError:  # e.g. None > 0 or 'a' in 5 — treat as not matching
                return False
            if not ok:
                return False
            left = right
        return True
    raise ExprError(f"{type(node).__name__} is not allowed")


def evaluate(expr: str | ast.Expression, ctx: dict[str, Any]) -> bool:
    tree = compile_expr(expr) if isinstance(expr, str) else expr
    return bool(_eval(tree, ctx))


def has_placeholders(value: Any) -> bool:
    if isinstance(value, str):
        return bool(_PLACEHOLDER.search(value))
    if isinstance(value, dict):
        return any(has_placeholders(v) for v in value.values())
    if isinstance(value, list):
        return any(has_placeholders(v) for v in value)
    return False


def placeholder_paths(value: Any) -> list[str]:
    if isinstance(value, str):
        return _PLACEHOLDER.findall(value)
    if isinstance(value, dict):
        return [p for v in value.values() for p in placeholder_paths(v)]
    if isinstance(value, list):
        return [p for v in value for p in placeholder_paths(v)]
    return []


def interpolate(value: Any, ctx: dict[str, Any], wrap: Any = None) -> Any:
    """Replace ``${path}``. A string that is exactly one placeholder keeps the value's type;
    otherwise values are stringified. ``wrap`` (optional) transforms substituted text, used to
    mark untrusted content when it is spliced into an agent prompt (SEC-007)."""
    if isinstance(value, dict):
        return {k: interpolate(v, ctx, wrap) for k, v in value.items()}
    if isinstance(value, list):
        return [interpolate(v, ctx, wrap) for v in value]
    if not isinstance(value, str):
        return value
    whole = _PLACEHOLDER.fullmatch(value.strip())
    if whole and wrap is None:
        return lookup(whole.group(1), ctx)

    def sub(m: re.Match[str]) -> str:
        v = lookup(m.group(1), ctx)
        text = "" if v is None else v if isinstance(v, str) else _to_text(v)
        return str(wrap(text)) if wrap else text

    return _PLACEHOLDER.sub(sub, value)


def _to_text(v: Any) -> str:
    import json

    return json.dumps(v, ensure_ascii=False, default=str)[:20_000]
