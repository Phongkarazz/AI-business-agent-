"""Modularized package for apps.web.ui.components."""

from apps.web.ui.components import _imports
from apps.web.ui.components import _part_01
from apps.web.ui.components import _part_02
from apps.web.ui.components import _part_03
from apps.web.ui.components import _part_04
from apps.web.ui.components import _part_05
from apps.web.ui.components import _part_06
from apps.web.ui.components import _part_07
from apps.web.ui.components import _part_08
from apps.web.ui.components import _part_09
from apps.web.ui.components import _part_10
from apps.web.ui.components import _part_11
from apps.web.ui.components import _part_12
from apps.web.ui.components import _part_13
from apps.web.ui.components import _part_14
from apps.web.ui.components import _part_15
from apps.web.ui.components import _part_16
from apps.web.ui.components import _part_17
from apps.web.ui.components import _part_18
from apps.web.ui.components import _part_19
from apps.web.ui.components import _part_20
from apps.web.ui.components import _part_21
from apps.web.ui.components import _part_22
from apps.web.ui.components import _part_23
from apps.web.ui.components import _part_24
from apps.web.ui.components import _part_25
from apps.web.ui.components import _part_26
from apps.web.ui.components import table_output
from apps.web.ui.components import share_panel

_PARTS = [_imports, _part_01, _part_02, _part_03, _part_04, _part_05, _part_06, _part_07, _part_08, _part_09, _part_10, _part_11, _part_12, _part_13, _part_14, _part_15, _part_16, _part_17, _part_18, _part_19, _part_20, _part_21, _part_22, _part_23, _part_24, _part_25, _part_26, table_output, share_panel]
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
