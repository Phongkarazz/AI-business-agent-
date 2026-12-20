"""Modularized package for server.database.crm_queries."""

from server.database.crm_queries import _imports
from server.database.crm_queries import _part_01
from server.database.crm_queries import _part_02
from server.database.crm_queries import _part_03
from server.database.crm_queries import _part_04
from server.database.crm_queries import _part_05
from server.database.crm_queries import _part_06
from server.database.crm_queries import _part_07
from server.database.crm_queries import _part_08
from server.database.crm_queries import _part_09
from server.database.crm_queries import _part_10
from server.database.crm_queries import _part_11
from server.database.crm_queries import _part_12
from server.database.crm_queries import _part_13

_PARTS = [_imports, _part_01, _part_02, _part_03, _part_04, _part_05, _part_06, _part_07, _part_08, _part_09, _part_10, _part_11, _part_12, _part_13]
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
