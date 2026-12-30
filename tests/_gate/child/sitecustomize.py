"""Found by Python children of a traced test (PYTHONPATH, set by ``gate_plugin``): records what the child uses. Never fails the child.

Python loads only the first ``sitecustomize`` it finds: this one runs the next one on the path as well. A project's own one that stands first
(the production sentinel of the tests, ``tests/_sentinel``) stays first and runs this one."""

import os
import sys

_here = os.path.normcase(os.path.dirname(os.path.abspath(__file__)))
_dirs = [os.path.normcase(os.path.abspath(_p or os.getcwd())) for _p in sys.path]
for _d in (_dirs[_dirs.index(_here) + 1:] if _here in _dirs else ()):
    _next = os.path.join(_d, "sitecustomize.py")
    if _d != _here and os.path.isfile(_next):
        with open(_next, "rb") as _fh:
            _code = compile(_fh.read(), _next, "exec")
        exec(_code, {"__name__": "sitecustomize", "__file__": _next, "__builtins__": __builtins__})
        break

if os.environ.get("PROJECT_GATE_TRACE_DIR") and sys.version_info >= (3, 12):
    try:
        import importlib.util as _u

        _spec = _u.spec_from_file_location("_project_gate_trace", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gate_trace.py"))
        _mod = _u.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        _mod.start_in_child()
    except Exception:  # noqa: BLE001 - the child's own work comes first; the parent sees the missing record
        pass
