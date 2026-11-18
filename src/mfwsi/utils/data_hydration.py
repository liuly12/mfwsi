
# -*- coding: utf-8 -*-
"""config_resolver: turn a raw YAML node config into module init kwargs.

This is the *config deserialization* layer. It is deliberately kept out of
``Model`` (a pure orchestrator) and out of ``DataLoader`` (a leaf reader that
only ever sees a bare spec). It owns the recursive walk of the config tree and
the stateful ``existing`` map used for cross-variable time-axis borrowing.

Pipeline -- the order is FIXED here, never left to callers:

  1. Deep-copy the whole node config so the caller's dict is never mutated.
  2. Object deserialization: restore ``__xxx__`` double-underscore markers
     (``__dynamic_function__`` / ``__callable__`` / ``__python_tuple__`` /
     ``__class__`` + ``__module__``) into real Python objects, via
     SerializationTools. This runs *before* a spec is handed to the reader, so
     a transform/callback encoded as a callable inside a ``_data_source`` spec
     is already a live object when the reader consumes it.
  3. Data hydration: walk the tree; wherever a value is a mapping carrying the
     single-underscore framework marker ``_data_source``, hand its spec to
     DataLoader and replace the WHOLE marker with the loaded data. Plain scalar
     business values pass through untouched.

Marker namespaces (kept intentionally distinct):

  * ``__double_underscore__`` -> type-system markers. "This node *is* a
    serialized Python object." Handled by SerializationTools.
  * ``_single_underscore``   -> framework directives on user config.
    "The framework should do something for me." ``_data_source`` today, future
    ``_computed_from`` / ``_data_source_multi`` tomorrow. Handled here.

Dependencies point only in one direction (utils never imports orchestration),
so ``utils -> core.serialization_tools`` and ``utils -> utils.data_loader``
are both acyclic.
"""
import logging
from datetime import datetime
from typing import Any, Dict

from mfwsi.core.serialization_tools import SerializationTools
from mfwsi.utils.data_loader import DataLoader
from mfwsi.utils.dict_tools import deep_copy

logger = logging.getLogger(__name__)

# Single-underscore framework directive: the value it wraps must be loaded.
DATA_SOURCE_KEY = '_data_source'


def resolve_node_config(node_cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Return a deep-copied, fully resolved node config.

    ``__xxx__`` markers are restored to objects and every ``_data_source``
    marker is replaced by its loaded data. Reserved keys (``_module_type``,
    ``layout``, ``delta_t``, ``_save_config`` ...) are left in place; callers
    still filter them out as before.
    """
    cfg = deep_copy(node_cfg)
    loader = DataLoader()
    existing: Dict[str, Dict[datetime, float]] = {}
    return _resolve(cfg, loader, existing)


def _resolve(value: Any, loader: DataLoader,
             existing: Dict[str, Dict[datetime, float]]) -> Any:
    """Recursively hydrate ``_data_source`` markers and rebuild ``__xxx__`` objects."""
    if isinstance(value, dict):
        # A mapping carrying the marker IS the load unit -> hydrate it whole.
        if DATA_SOURCE_KEY in value:
            spec = SerializationTools.deserialize_value(value[DATA_SOURCE_KEY])
            return loader.load(spec, existing=existing)
        # Otherwise a normal container: recurse per key. When a key resolved a
        # ``_data_source``, register it by name so later specs can borrow its
        # time axis via on_missing.time_axis_from.
        out: Dict[Any, Any] = {}
        for k, v in value.items():
            resolved = _resolve(v, loader, existing)
            out[k] = resolved
            if isinstance(v, dict) and DATA_SOURCE_KEY in v:
                existing[k] = resolved
        return out

    if isinstance(value, list):
        return [_resolve(v, loader, existing) for v in value]

    if isinstance(value, tuple):
        return tuple(_resolve(v, loader, existing) for v in value)

    # Scalars and any non-container: pass through untouched (never mis-loaded).
    return value