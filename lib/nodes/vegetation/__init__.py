from .vegetation import Vegetation


import sys
_pkg = sys.modules[__name__]
_pkg.__dict__.pop('vegetation', None)
del sys, _pkg

__all__ = ['Vegetation']
