"""Non-finite pair semantics shared by the local and PTX oracles."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location(
    "_p1lib", Path(__file__).resolve().parents[1] / "drivers" / "_p1lib.py"
)
p1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p1)


@pytest.mark.parametrize("dtype", [np.float16, np.float32, np.float64])
def test_matching_nonfinite_pairs_are_exact(dtype):
    output = np.array([[np.nan, np.inf], [-np.inf, 2]], dtype=dtype)
    reference = output.astype(np.float64)
    with np.errstate(invalid="raise"):
        result = p1.compare(output, reference, 0)
    assert result["passed"]
    assert result["failure_kind"] is None
    stats = result["error_stats"]
    assert stats["count"] == 4
    assert all(value == 0 for key, value in stats.items() if key != "count")


@pytest.mark.parametrize(("actual", "expected", "kind"), [
    (np.inf, -np.inf, "inf"),
    (-np.inf, 0, "inf"),
    (np.nan, 1, "nan"),
    (np.inf, np.nan, "inf"),
    (np.nan, np.inf, "nan"),
    (1, np.nan, "tolerance"),
    (1, np.inf, "tolerance"),
    (1, 2, "tolerance"),
])
def test_matching_pairs_do_not_mask_a_failure(actual, expected, kind):
    output = np.array([np.nan, np.inf, actual])
    reference = np.array([np.nan, np.inf, expected])
    with np.errstate(invalid="raise"):
        result = p1.compare(output, reference, 0.5)
    assert not result["passed"]
    assert result["failure_kind"] == kind
    assert result["error_stats"]["num_exceeding"] == 1
    if not np.isfinite(actual) or not np.isfinite(expected):
        assert result["max_abs_err"] == np.inf
        assert result["max_ulp"] == 2**64 - 1


def test_exact_nonfinite_pairs_contribute_zero_to_means():
    output = np.array([np.nan, -np.inf, 5.0])
    reference = np.array([np.nan, -np.inf, 2.0])
    stats = p1.error_stats(output, reference, output.dtype, 0.5)
    assert stats["mean_abs"] == 1
    assert stats["mean_rel"] == 0.5
    assert stats["num_exceeding"] == 1
