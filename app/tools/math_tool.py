from __future__ import annotations

import ast
import math
import operator
from typing import Any, Dict

from .base import Tool


_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

# Safe math functions
_SAFE_MATH_FUNCTIONS = {
    'sqrt': math.sqrt,
    'sin': math.sin,
    'cos': math.cos,
    'tan': math.tan,
    'asin': math.asin,
    'acos': math.acos,
    'atan': math.atan,
    'sinh': math.sinh,
    'cosh': math.cosh,
    'tanh': math.tanh,
    'log': math.log,
    'log10': math.log10,
    'log2': math.log2,
    'exp': math.exp,
    'abs': abs,
    'round': round,
    'floor': math.floor,
    'ceil': math.ceil,
    'trunc': math.trunc,
    'degrees': math.degrees,
    'radians': math.radians,
    'factorial': math.factorial,
    'gcd': math.gcd,
    'lcm': math.lcm,
    'pow': pow,
    'max': max,
    'min': min,
}

# Safe constants
_SAFE_CONSTANTS = {
    'pi': math.pi,
    'e': math.e,
    'tau': math.tau,
    'inf': float('inf'),
    'nan': float('nan'),
}


def _safe_eval_expr(expr: str) -> float:
    """
    Safely evaluate mathematical expressions using AST.
    Supports arithmetic operations, math functions, and constants.
    """

    def _eval(node: ast.AST) -> float:
        # Handle numbers
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return float(node.value)
            raise ValueError(f"Unsupported constant type: {type(node.value)}")
        
        # Legacy support for Python < 3.8 (ast.Num)
        if isinstance(node, ast.Num):  # type: ignore[attr-defined]
            return float(node.n)  # type: ignore[attr-defined]
        
        # Handle unary operations (+x, -x)
        if isinstance(node, ast.UnaryOp):
            if type(node.op) in _ALLOWED_OPERATORS:
                return _ALLOWED_OPERATORS[type(node.op)](_eval(node.operand))
            raise ValueError(f"Unsupported unary operator: {type(node.op)}")
        
        # Handle binary operations (x + y, x * y, etc.)
        if isinstance(node, ast.BinOp):
            if type(node.op) in _ALLOWED_OPERATORS:
                left = _eval(node.left)
                right = _eval(node.right)
                return _ALLOWED_OPERATORS[type(node.op)](left, right)
            raise ValueError(f"Unsupported binary operator: {type(node.op)}")
        
        # Handle function calls (sqrt(x), sin(x), etc.)
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("Only simple function calls are supported")
            
            func_name = node.func.id
            if func_name not in _SAFE_MATH_FUNCTIONS:
                raise ValueError(f"Unknown function: {func_name}")
            
            # Evaluate arguments
            args = [_eval(arg) for arg in node.args]
            
            # Special handling for functions with multiple arguments
            if func_name in ('pow', 'max', 'min', 'gcd', 'lcm'):
                if len(args) < 2:
                    raise ValueError(f"{func_name} requires at least 2 arguments")
                return _SAFE_MATH_FUNCTIONS[func_name](*args)
            elif len(args) != 1:
                raise ValueError(f"{func_name} requires exactly 1 argument")
            
            return _SAFE_MATH_FUNCTIONS[func_name](args[0])
        
        # Handle name references (pi, e, etc.)
        if isinstance(node, ast.Name):
            if node.id in _SAFE_CONSTANTS:
                return _SAFE_CONSTANTS[node.id]
            raise ValueError(f"Unknown constant: {node.id}")
        
        raise ValueError(f"Unsupported AST node type: {type(node)}")

    try:
        parsed = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Invalid expression syntax: {exc}") from exc

    return _eval(parsed.body)  # type: ignore[arg-type]


class MathTool(Tool):
    """
    Safely evaluate arithmetic expressions with validation and error handling.
    """

    name = "math"
    description = (
        "Evaluate mathematical expressions safely. "
        "Supports arithmetic operations (+, -, *, /, //, %, ** or ^), "
        "math functions (sqrt, sin, cos, tan, log, exp, abs, round, floor, ceil, factorial, gcd, lcm, etc.), "
        "and constants (pi, e, tau). "
        "Examples: '1 + 2 * 3', '2^10', 'sqrt(16)', 'sin(pi/2)', 'log(100)', 'factorial(5)'."
    )
    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": (
                    "Mathematical expression to evaluate. "
                    "Supports: +, -, *, /, //, %, ** (or ^), "
                    "functions like sqrt(x), sin(x), cos(x), tan(x), log(x), exp(x), abs(x), round(x), floor(x), ceil(x), factorial(x), gcd(a,b), lcm(a,b), "
                    "and constants like pi, e, tau. "
                    "Examples: '1 + 2 * 3', '2^10', 'sqrt(16)', 'sin(pi/2)', 'log10(100)', 'factorial(5)', 'gcd(48, 18)'."
                ),
            }
        },
        "required": ["expression"],
    }

    async def run(self, **kwargs: Any) -> Dict[str, Any]:
        expr = kwargs.get("expression")
        if not isinstance(expr, str) or not expr.strip():
            raise ValueError("`expression` must be a non-empty string.")

        # Normalize common mathematical notation: replace ^ with ** for exponentiation
        # This handles expressions like "2^10" which should be "2**10" in Python
        normalized_expr = expr.replace("^", "**")

        try:
            value = _safe_eval_expr(normalized_expr)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Failed to evaluate expression: {exc}") from exc

        return {"expression": expr, "value": value}


