from .soil import Soil


import sys
_pkg = sys.modules[__name__]
_pkg.__dict__.pop('soil', None)
del sys, _pkg

__all__ = ['Soil']
