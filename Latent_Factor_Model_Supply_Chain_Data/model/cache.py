from __future__ import annotations

import json
import os
from typing import Any, Dict, Tuple

import numpy as np
import scipy.sparse as sp
import shutil
import os


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def save_sparse_npz(path: str, X: sp.csr_matrix) -> None:
    ensure_dir(os.path.dirname(path))
    sp.save_npz(path, X)


def load_sparse_npz(path: str) -> sp.csr_matrix:
    return sp.load_npz(path)


def save_json(path: str, obj: Dict[str, Any]) -> None:
    ensure_dir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_npy(path: str, arr: np.ndarray) -> None:
    ensure_dir(os.path.dirname(path))
    np.save(path, arr)


def load_npy(path: str) -> np.ndarray:
    return np.load(path)


def copy_tree(src: str, dst: str, overwrite: bool = True) -> None:
    ensure_dir(dst)
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        target_root = os.path.join(dst, rel) if rel != "." else dst
        ensure_dir(target_root)
        for f in files:
            shutil.copy2(os.path.join(root, f), os.path.join(target_root, f))

