"""Test suite validating AST-based SafeDSLEvaluator and strict security restrictions."""

import math
import numpy as np
import pytest

from core.discovery.safe_dsl import SafeDSLEvaluator, SecurityValidationError


def test_scalar_arithmetic_and_constants():
    """Validates standard arithmetic operations and built-in constants."""
    evaluator = SafeDSLEvaluator("2 + 3 * 4")
    assert evaluator.evaluate() == 14

    evaluator = SafeDSLEvaluator("sin(pi / 2)")
    assert math.isclose(evaluator.evaluate(), 1.0, abs_tol=1e-9)

    evaluator = SafeDSLEvaluator("cos(0) + abs(-5)")
    assert evaluator.evaluate() == 6.0


def test_math_functions_lerp_clamp_smoothstep():
    """Validates procedural helper functions lerp, clamp, step, and smoothstep."""
    # Lerp: lerp(10, 20, 0.5) = 15
    evaluator = SafeDSLEvaluator("lerp(10.0, 20.0, 0.5)")
    assert evaluator.evaluate() == 15.0

    # Clamp
    evaluator = SafeDSLEvaluator("clamp(1.5, 0.0, 1.0)")
    assert evaluator.evaluate() == 1.0

    # Step
    evaluator = SafeDSLEvaluator("step(0.5, 0.7)")
    assert evaluator.evaluate() == 1.0
    evaluator = SafeDSLEvaluator("step(0.5, 0.2)")
    assert evaluator.evaluate() == 0.0

    # Smoothstep
    evaluator = SafeDSLEvaluator("smoothstep(0.0, 1.0, 0.5)")
    assert math.isclose(evaluator.evaluate(), 0.5, abs_tol=1e-9)


def test_vectorized_numpy_evaluation():
    """Validates that SafeDSLEvaluator operates seamlessly on 2D coordinate fields."""
    x_grid = np.linspace(0.0, 1.0, 10, dtype=np.float32)
    y_grid = np.linspace(0.0, 1.0, 10, dtype=np.float32)[:, np.newaxis]
    ctx = {"x": x_grid, "y": y_grid, "t": 0.25}

    evaluator = SafeDSLEvaluator("sin(2 * pi * t) + cos(x * 2 * pi) * y")
    result = evaluator.evaluate(ctx)

    assert isinstance(result, np.ndarray)
    assert result.shape == (10, 10)
    assert np.all(np.isfinite(result))


def test_noise_and_fbm_primitives():
    """Validates 2D procedural noise and fractal brownian motion primitives."""
    evaluator = SafeDSLEvaluator("noise2d(0.5, 0.5) + fbm(0.2, 0.3, 3)")
    val = evaluator.evaluate()
    assert isinstance(val, (float, np.floating))
    assert -3.0 <= val <= 3.0


# --- SECURITY ATTACK VECTORS & INJECTION DEFENSES ---

@pytest.mark.parametrize("malicious_code", [
    "__import__('os').system('calc')",
    "open('secret.txt', 'r')",
    "eval('1 + 1')",
    "exec('import sys')",
    "globals()",
    "locals()",
    "compile('1+1', '', 'eval')",
    "(lambda x: x + 1)(5)",
    "[x for x in [1, 2, 3]]",
    "{'a': 1}['a']",
    "x.__class__.__bases__",
    "subprocess.Popen(['notepad'])",
    "getattr(math, 'sin')",
    "import math",
])
def test_malicious_syntax_strictly_rejected(malicious_code):
    """Ensures arbitrary Python execution, reflection, and imports are blocked at AST validation."""
    with pytest.raises(SecurityValidationError):
        SafeDSLEvaluator(malicious_code)


def test_undefined_variable_raises():
    """Ensures missing variables throw SecurityValidationError rather than leaking internals."""
    evaluator = SafeDSLEvaluator("x + secret_var")
    with pytest.raises(SecurityValidationError) as excinfo:
        evaluator.evaluate({"x": 1.0})
    assert "Undefined variable 'secret_var'" in str(excinfo.value)


def test_empty_expression_rejected():
    with pytest.raises(SecurityValidationError):
        SafeDSLEvaluator("")
