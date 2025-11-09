from __future__ import annotations

import os
import numpy as np
import scipy.sparse as sp
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_artifacts_and_shapes():
    # Ensure a build exists
    r = client.post("/v1/build")
    assert r.status_code == 200

    base = os.path.join(os.getcwd(), "artifacts")
    required = [
        "R.npz",
        "C.npz",
        "Pi.npz",
        "A.npz",
        "S.npz",
        "Psi.npy",
        "eigvals.npy",
        "layout.npy",
        "company_index.json",
        "product_index.json",
        "meta.json",
    ]
    for name in required:
        assert os.path.exists(os.path.join(base, name)), f"missing {name}"

    # Shapes & sums
    R = sp.load_npz(os.path.join(base, "R.npz"))
    A = sp.load_npz(os.path.join(base, "A.npz"))
    S = sp.load_npz(os.path.join(base, "S.npz"))
    Psi = np.load(os.path.join(base, "Psi.npy"))

    n, p = R.shape
    assert A.shape == (n, n)
    assert S.shape == (n, n)
    assert Psi.shape[1] == n

    # Row sums of R ≈ 1 for non-empty rows
    rowsums = R.sum(axis=1)
    rowsums = np.array(rowsums).ravel()
    mask = rowsums > 0
    if mask.any():
        assert np.allclose(rowsums[mask], 1.0, atol=1e-6)

