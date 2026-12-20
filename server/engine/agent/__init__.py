from __future__ import annotations
"""Modularized package for server.engine.agent."""

from server.engine.agent import _imports
from server.engine.agent import _part_01
from server.engine.agent import _part_02
from server.engine.agent import _part_03
from server.engine.agent import _part_04
from server.engine.agent import _part_05
from server.engine.agent import _part_06
from server.engine.agent import _part_07
from server.engine.agent import _part_08
from server.engine.agent import _part_09
from server.engine.agent import _part_10
from server.engine.agent import _part_11
from server.engine.agent import _part_12
from server.engine.agent import _part_13
from server.engine.agent import _part_14
from server.engine.agent import _part_15
from server.engine.agent import _part_16
from server.engine.agent import _part_17
from server.engine.agent import _part_18

_PARTS = [_imports, _part_01, _part_02, _part_03, _part_04, _part_05, _part_06, _part_07, _part_08, _part_09, _part_10, _part_11, _part_12, _part_13, _part_14, _part_15, _part_16, _part_17, _part_18]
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
