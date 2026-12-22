import hashlib
import re
from typing import Any, ClassVar, Dict, List, Optional, Tuple

from ontobdc.cli.domain.port.context import CliContextPort
from ontobdc.shared.adapter.parameter import RequiredParameter

from infobim.ifc.adapter.element_index import IfcElementIndex


class IfcNodeMergeScope:
    """
    What of the federation a join is of.

    It is the federated elements under a node of the spatial hierarchy (a site, a building, a storey or a space), or, with
    ``direct``, only the ones the node is the last place of (the elements of a storey that are in none of its spaces), or, with no
    node, the ones that are in no place at all. When there is an IFC class, only the elements of that class are of it. When there is a phase
    (``phase``, see ``IfcElementPhase``), or ``no_phase`` for the elements that have none, only the elements of that phase are of it, and with
    no node and no ``direct`` the scope is every element of the phase.

    The command tells the context the scope of each run: ``ifc_node_guid`` and ``ifc_class`` when the run has them, and
    ``ifc_node_direct`` always. Every state that needs the scope reads it from here, so that what is found, the name the join takes in
    the cache and the files of the cache that are cleaned away mean the same thing in all of them.
    """

    NODE_KEY: ClassVar[str] = "ifc_node_guid"
    CLASS_KEY: ClassVar[str] = "ifc_class"
    DIRECT_KEY: ClassVar[str] = "ifc_node_direct"
    #: The GlobalIds of the elements to join, separated by a vertical bar, in place of a node: the elements of a 3D view are not a node.
    ELEMENTS_KEY: ClassVar[str] = "ifc_elements"
    PHASE_KEY: ClassVar[str] = "ifc_phase"
    NO_PHASE_KEY: ClassVar[str] = "ifc_no_phase"
    ELEMENTS_SEPARATOR: ClassVar[str] = "|"

    #: What the name in the cache has where there is no node. No GlobalId is that short, so it is never a node's.
    UNPLACED_NAME: ClassVar[str] = "unplaced"
    #: What the name in the cache has where there is a phase and no node: every element of the phase, placed or not.
    ALL_NAME: ClassVar[str] = "all"
    #: What the name in the cache has for the elements with no phase.
    NO_PHASE_NAME: ClassVar[str] = "nophase"
    #: What the name in the cache has, after the node and the class, for the elements the node is the last place of.
    DIRECT_NAME: ClassVar[str] = "direct"
    CLASS_PATTERN: ClassVar[re.Pattern[str]] = re.compile(r"[A-Za-z0-9]+")

    def __init__(self, node: Optional[str], ifc_class: Optional[str], direct: bool, elements: Optional[str], phase: Optional[str], no_phase: bool) -> None:
        """
        Raises:
            ValueError: there is no node, no phase and the elements are not those of no place, which says nothing of what to join, or the
                class is not made of letters and digits, as the name of an IFC class is, or the join is of a phase and of no phase.
        """
        if phase is not None and no_phase:
            raise ValueError("A join is of a phase or of no phase, not of both.")
        if elements is not None:
            if node is not None or ifc_class is not None or direct or phase is not None or no_phase:
                raise ValueError("A join of given elements stands alone: it takes no node, no class, no phase and no --direct.")
            guids: Tuple[str, ...] = tuple(sorted({guid.strip() for guid in elements.split(self.ELEMENTS_SEPARATOR) if guid.strip()}))
            if not guids:
                raise ValueError("A join of given elements names at least one GlobalId.")
            self.elements: Optional[Tuple[str, ...]] = guids
        else:
            self.elements = None
        if elements is None and node is None and not direct and phase is None and not no_phase:
            raise ValueError("A join is of the elements under a node, of those that are in no place or of a phase: neither --guid, --direct, --phase nor --no-phase was given.")
        if ifc_class is not None and self.CLASS_PATTERN.fullmatch(ifc_class) is None:
            raise ValueError(f"{ifc_class} is no IFC class: the name of one is made of letters and digits.")
        self.node: Optional[str] = node
        self.ifc_class: Optional[str] = ifc_class
        self.direct: bool = direct
        self.phase: Optional[str] = phase
        self.no_phase: bool = no_phase

    @classmethod
    def of(cls, context: CliContextPort) -> "IfcNodeMergeScope":
        """
        The scope the context carries.

        Raises:
            ValueError: the context does not say whether the join is of the direct elements, or the scope is not a scope.
        """
        direct: Any = context.get_parameter_value(cls.DIRECT_KEY)
        if not isinstance(direct, bool):
            raise ValueError(f"Required parameter is missing from the command context: {cls.DIRECT_KEY}")

        return cls(
            RequiredParameter.optional(context, cls.NODE_KEY),
            RequiredParameter.optional(context, cls.CLASS_KEY),
            direct,
            RequiredParameter.optional(context, cls.ELEMENTS_KEY),
            RequiredParameter.optional(context, cls.PHASE_KEY),
            bool(context.get_parameter_value(cls.NO_PHASE_KEY)),
        )

    @property
    def key(self) -> str:
        """
        What starts the name of the file of the join in the cache: the node (or ``unplaced``), then the class, then ``direct``. It
        has no dot, which is what the names of the cache are split at, and the scopes have different keys, so that the joins of one
        scope are cleaned away without touching those of another.
        """
        if self.elements is not None:
            return f"elements-{hashlib.sha1(self.ELEMENTS_SEPARATOR.join(self.elements).encode('utf-8')).hexdigest()[:16]}"
        parts: List[str] = [(self.UNPLACED_NAME if self.direct else self.ALL_NAME) if self.node is None else self.node]
        if self.ifc_class is not None:
            parts.append(self.ifc_class)
        if self.phase is not None:
            parts.append(f"phase{hashlib.sha1(self.phase.encode('utf-8')).hexdigest()[:12]}")
        if self.no_phase:
            parts.append(self.NO_PHASE_NAME)
        if self.node is not None and self.direct:
            parts.append(self.DIRECT_NAME)

        return "-".join(parts)

    def holds(self, entry: Dict[str, Any]) -> bool:
        """
        Whether the element of the index, with the levels of the hierarchy it is in, is of the scope.
        """
        if self.elements is not None:
            return entry["guid"] in self.elements
        if self.ifc_class is not None and entry["ifc_class"] != self.ifc_class:
            return False
        if self.phase is not None and entry["phase"] != self.phase:
            return False
        if self.no_phase and entry["phase"] is not None:
            return False
        placed: List[str] = [entry[level]["guid"] for level in IfcElementIndex.LEVELS if entry[level] is not None]
        if self.node is None:
            return not placed if self.direct else True
        if self.direct:
            return bool(placed) and placed[-1] == self.node

        return self.node in placed

    def describe(self) -> str:
        """
        What the scope is, as the end of a sentence about the elements it has.
        """
        if self.elements is not None:
            return f"{len(self.elements)} federated element(s) asked for by GlobalId"
        what: str = "federated elements" if self.ifc_class is None else f"federated {self.ifc_class} elements"
        if self.phase is not None:
            what += f" of the phase {self.phase}"
        if self.no_phase:
            what += " with no phase"
        if self.node is None and not self.direct:
            return what
        if self.node is None:
            return f"{what} that are in no place"
        if self.direct:
            return f"{what} that {self.node} is the last place of"

        return f"{what} under {self.node}"
