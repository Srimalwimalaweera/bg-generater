"""Constrained Safe Mathematical Expression DSL for procedural style discovery.

Enforces MASTER_SPEC §39, §45 and AGENTS.md §2.3:
- Absolute zero execution of un-sandboxed Python code (NEVER uses eval() or exec()).
- Abstract Syntax Tree (AST) validation with strict node and operator allowlisting.
- Support for vectorized 2D coordinate fields x, y in [0.0, 1.0], time t in [0.0, 1.0), and deterministic seeds.
"""

from __future__ import annotations

import ast
import math
from typing import Any, Callable, Dict, Optional, Set, Union
import numpy as np


class SecurityValidationError(Exception):
    """Raised when an expression contains unauthorized AST nodes, calls, or attributes."""
    pass


class SafeDSLEvaluator:
    """Evaluates mathematical animation formulas using AST parsing without code execution."""

    # Allowlisted AST Node types
    ALLOWED_NODE_TYPES: Set[type] = {
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Constant,
        ast.Name,
        ast.Call,
        ast.Load,
        # Operators
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.Mod,
        ast.Pow,
        ast.UAdd,
        ast.USub,
    }

    # Allowlisted binary operations
    ALLOWED_BINARY_OPS: Dict[type, Callable[[Any, Any], Any]] = {
        ast.Add: lambda a, b: a + b,
        ast.Sub: lambda a, b: a - b,
        ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / (b + 1e-12),
        ast.Mod: lambda a, b: a % (b + 1e-12),
        ast.Pow: lambda a, b: np.power(np.clip(np.abs(a), 1e-12, 1e6), np.clip(b, -8.0, 8.0)),
    }

    # Allowlisted unary operations
    ALLOWED_UNARY_OPS: Dict[type, Callable[[Any], Any]] = {
        ast.UAdd: lambda a: +a,
        ast.USub: lambda a: -a,
    }

    @staticmethod
    def _clamp(val: Any, low: Any = 0.0, high: Any = 1.0) -> Any:
        return np.clip(val, low, high)

    @staticmethod
    def _lerp(a: Any, b: Any, t: Any) -> Any:
        return a + (b - a) * t

    @staticmethod
    def _step(edge: Any, x: Any) -> Any:
        return np.where(x < edge, 0.0, 1.0)

    @staticmethod
    def _smoothstep(edge0: Any, edge1: Any, x: Any) -> Any:
        diff = edge1 - edge0
        if isinstance(diff, (int, float)) and abs(diff) < 1e-12:
            return np.where(x < edge0, 0.0, 1.0)
        t = np.clip((x - edge0) / (diff + 1e-12), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    @staticmethod
    def _noise2d(x: Any, y: Any) -> Any:
        """Fast vectorized deterministic pseudo-noise in [-1.0, 1.0]."""
        ang = np.sin(x * 12.9898 + y * 78.233) * 43758.5453
        return (ang - np.floor(ang)) * 2.0 - 1.0

    @staticmethod
    def _fbm(x: Any, y: Any, octaves: int = 3) -> Any:
        """Fractal Brownian Motion summation."""
        val = np.zeros_like(x, dtype=np.float32) if isinstance(x, np.ndarray) else 0.0
        amp = 0.5
        freq = 1.0
        for _ in range(int(octaves)):
            ang = np.sin((x * freq) * 12.9898 + (y * freq) * 78.233) * 43758.5453
            n = (ang - np.floor(ang)) * 2.0 - 1.0
            val = val + n * amp
            freq *= 2.0
            amp *= 0.5
        return val

    # Allowlisted mathematical functions
    ALLOWED_FUNCTIONS: Dict[str, Callable[..., Any]] = {
        "sin": np.sin,
        "cos": np.cos,
        "tan": np.tan,
        "atan2": np.arctan2,
        "exp": lambda a: np.exp(np.clip(a, -10.0, 10.0)),
        "log": lambda a: np.log(np.maximum(np.abs(a), 1e-12)),
        "sqrt": lambda a: np.sqrt(np.maximum(a, 0.0)),
        "abs": np.abs,
        "min": np.minimum,
        "max": np.maximum,
        "clamp": _clamp.__func__,
        "lerp": _lerp.__func__,
        "step": _step.__func__,
        "smoothstep": _smoothstep.__func__,
        "noise2d": _noise2d.__func__,
        "fbm": _fbm.__func__,
    }

    # Allowlisted constants
    CONSTANTS: Dict[str, float] = {
        "pi": math.pi,
        "e": math.e,
        "tau": 2.0 * math.pi,
    }

    def __init__(self, expression: str):
        self.expression = expression.strip()
        self._parsed_ast = self._validate_and_compile(self.expression)

    def _validate_and_compile(self, expr: str) -> ast.Expression:
        """Parses expression into AST and performs strict security inspection."""
        if not expr:
            raise SecurityValidationError("Expression string cannot be empty.")

        try:
            tree = ast.parse(expr, mode="eval")
        except SyntaxError as e:
            raise SecurityValidationError(f"Invalid syntax in DSL expression: {e}")

        # Walk AST and ensure every node is on the allowlist
        for node in ast.walk(tree):
            node_type = type(node)
            if node_type not in self.ALLOWED_NODE_TYPES:
                raise SecurityValidationError(
                    f"Forbidden AST node '{node_type.__name__}' detected. "
                    "Only safe mathematical expressions are permitted."
                )

            # Check function calls
            if isinstance(node, ast.Call):
                if not isinstance(node.func, ast.Name):
                    raise SecurityValidationError(
                        "Complex function calls (e.g., chained attributes or lambdas) are forbidden."
                    )
                func_name = node.func.id
                if func_name not in self.ALLOWED_FUNCTIONS:
                    raise SecurityValidationError(
                        f"Unauthorized function '{func_name}()'. Allowlisted: {sorted(self.ALLOWED_FUNCTIONS.keys())}"
                    )
                if node.keywords:
                    raise SecurityValidationError("Keyword arguments are not permitted in DSL expressions.")

        return tree

    def evaluate(self, context: Optional[Dict[str, Any]] = None) -> Any:
        """Evaluates the compiled AST in the provided variable context."""
        ctx = dict(self.CONSTANTS)
        if context:
            ctx.update(context)
        return self._eval_node(self._parsed_ast.body, ctx)

    def _eval_node(self, node: ast.AST, ctx: Dict[str, Any]) -> Any:
        if isinstance(node, ast.Constant):
            return node.value

        if isinstance(node, ast.Name):
            name = node.id
            if name in ctx:
                return ctx[name]
            raise SecurityValidationError(f"Undefined variable '{name}' in DSL context.")

        if isinstance(node, ast.BinOp):
            left_val = self._eval_node(node.left, ctx)
            right_val = self._eval_node(node.right, ctx)
            op_func = self.ALLOWED_BINARY_OPS.get(type(node.op))
            if not op_func:
                raise SecurityValidationError(f"Unsupported binary operator '{type(node.op).__name__}'.")
            return op_func(left_val, right_val)

        if isinstance(node, ast.UnaryOp):
            operand_val = self._eval_node(node.operand, ctx)
            op_func = self.ALLOWED_UNARY_OPS.get(type(node.op))
            if not op_func:
                raise SecurityValidationError(f"Unsupported unary operator '{type(node.op).__name__}'.")
            return op_func(operand_val)

        if isinstance(node, ast.Call):
            func_name = node.func.id  # type: ignore[attr-defined]
            func = self.ALLOWED_FUNCTIONS[func_name]
            args = [self._eval_node(arg, ctx) for arg in node.args]
            return func(*args)

        raise SecurityValidationError(f"Unhandled node type: {type(node).__name__}")
