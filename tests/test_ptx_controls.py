"""Check the elementwise controls against their bundled references on CPU PTX."""

from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "drivers"))
import _p1lib  # noqa: E402
import _ptx  # noqa: E402


@pytest.mark.parametrize("name", [
    "relu_triton", "leaky_relu_triton", "elu_triton", "sigmoid_triton",
    "gelu_triton", "silu_triton", "tanh_triton",
])
def test_control_nonfinite_inputs(name):
    pytest.importorskip("triton")
    runner = _ptx.find_ptx_runner()
    if not runner:
        pytest.skip("requires gpuemu-ptx's ptx_run example")

    op, = _p1lib.load_corpus(ROOT / "gpuemu_corpus" / "data", [name])
    x = np.array([np.nan, np.inf, -np.inf, 0.0, -0.0, 1.0], dtype=np.float32)
    inputs = {"input": x.reshape(1, 1, -1)}
    expected = _p1lib.run_reference(op.ref_script, inputs)
    actual = _ptx.ptx_run_fn(op._kernel_path, runner)(inputs)
    np.testing.assert_allclose(actual, expected, atol=op.tol("float32"), rtol=0, equal_nan=True)
