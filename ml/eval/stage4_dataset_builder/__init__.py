from __future__ import annotations
"""Modularized package for ml.eval.stage4_dataset_builder."""

from ml.eval.stage4_dataset_builder import _imports
from ml.eval.stage4_dataset_builder import _part_01
from ml.eval.stage4_dataset_builder import _part_02
from ml.eval.stage4_dataset_builder import _part_03
from ml.eval.stage4_dataset_builder import _part_04
from ml.eval.stage4_dataset_builder import _part_05
from ml.eval.stage4_dataset_builder import _part_06

_PARTS = [_imports, _part_01, _part_02, _part_03, _part_04, _part_05, _part_06]
_SHARED_NS = {}
for _mod in _PARTS:
    for _k, _v in _mod.__dict__.items():
        if not (_k.startswith('__') and _k.endswith('__')):
            _SHARED_NS[_k] = _v
for _mod in _PARTS:
    for _k, _v in _SHARED_NS.items():
        _mod.__dict__.setdefault(_k, _v)
globals().update(_SHARED_NS)
__all__ = list(_SHARED_NS.keys())
