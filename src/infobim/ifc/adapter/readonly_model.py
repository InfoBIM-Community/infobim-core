import threading
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any, ClassVar, Dict, Iterator, Optional, Tuple


class IfcReadonlyModel:
    """
    An IFC model opened so it can be read, and kept open.

    ifcopenshell retains the native memory of every file it opens, including after the Python object has been
    discarded, so a file that is opened again for every state of every element of a federation retains a copy each
    time. ``reading`` is the scope of one federation run. Inside it, a file is opened once and reused while its
    resolved path, its mtime and its size are the ones it was opened with; a file that changed on disk is opened
    again. The open is kept after the run, so the next run of a file that has not changed does not open it again.

    The IFC file of one element is written by a state and read back by the next, so it is not opened here: it is
    opened with ``ifcopenshell.open``, which reads the bytes the state before it wrote. The model returned inside
    ``reading`` is shared by the readers of that file and is only to be read. Outside ``reading``, every call opens
    a file of its own, which is what a caller that changes the model and writes it back needs.
    """

    _guard: ClassVar[threading.Lock] = threading.Lock()
    _opened: ClassVar[Dict[str, Tuple[int, int, Any]]] = {}
    _depth: ClassVar[ContextVar[int]] = ContextVar("infobim_ifc_readonly_model_depth", default=0)

    @classmethod
    @contextmanager
    def reading(cls) -> Iterator[None]:
        """
        Reuse read-only opens for the dynamic extent of one federation run.

        A run that is already reading (the federation of one element inside the federation of its model) shares
        that run's opens. Two runs at once do not share a model while either of them is using it.
        """
        if cls._depth.get() > 0:
            yield
            return

        cls._guard.acquire()
        token = cls._depth.set(1)
        try:
            yield
        finally:
            cls._depth.reset(token)
            cls._guard.release()

    @staticmethod
    def require() -> Any:
        """
        The ifcopenshell module.

        Raises:
            RuntimeError: ifcopenshell, which reading an IFC model needs, is not installed.
            ImportError: ifcopenshell is installed but cannot be imported; the error is the one the import raised.
        """
        try:
            import ifcopenshell
        except ModuleNotFoundError as error:
            if error.name != "ifcopenshell":
                raise
            raise RuntimeError("Reading IFC models needs ifcopenshell, which is not installed here.") from error

        return ifcopenshell

    @classmethod
    def open(cls, path: Path) -> Any:
        """
        The IFC model at ``path``, to be read.

        Inside ``reading``, the model already opened for this resolved path is returned when the file's mtime and
        size are unchanged. Otherwise the file is opened, and outside ``reading`` it is opened every time.

        Raises:
            FileNotFoundError: inside ``reading``, the path is not a file.
            RuntimeError: ifcopenshell is not installed.
            ImportError: ifcopenshell cannot be imported.
        """
        ifcopenshell: Any = cls.require()
        resolved: Path = path.expanduser().resolve()
        if cls._depth.get() == 0:
            return ifcopenshell.open(str(resolved))

        stat: Any = resolved.stat()
        if not resolved.is_file():
            raise FileNotFoundError(f"The IFC model {path} is not a file.")

        stamp: Tuple[int, int] = (stat.st_mtime_ns, stat.st_size)
        key: str = str(resolved)
        cached: Optional[Tuple[int, int, Any]] = cls._opened.get(key)
        if cached is not None and cached[0] == stamp[0] and cached[1] == stamp[1]:
            return cached[2]

        model: Any = ifcopenshell.open(str(resolved))
        cls._opened[key] = (stamp[0], stamp[1], model)
        return model
