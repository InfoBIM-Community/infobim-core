"""Parse the flags of the ICS and IDS commands."""

from typing import Dict, List, Optional, Sequence, Tuple


class SpecificationRouting:
    """Match one operation and its valued flags."""

    SELECTOR: str = "--global-id"

    @classmethod
    def parse(
        cls,
        scoped_args: Sequence[str],
        operations: Dict[str, Optional[str]],
        valued: Sequence[str],
        flags: Sequence[str],
    ) -> Optional[Tuple[str, Dict[str, Optional[str]]]]:
        """
        ``(operation, values)`` when the arguments name exactly one operation.

        ``operations`` maps a flag to the value it takes, or None when the flag stands alone.
        """
        remaining: List[str] = list(scoped_args)
        parsed: Dict[str, Optional[str]] = {}
        if cls.SELECTOR in remaining:
            index: int = remaining.index(cls.SELECTOR)
            if index + 1 >= len(remaining) or remaining[index + 1].startswith("--"):
                return None
            parsed[cls.SELECTOR] = remaining[index + 1]
            del remaining[index : index + 2]
        operation: Optional[str] = None
        index = 0
        valued_set = set(valued)
        flag_set = set(flags)
        while index < len(remaining):
            token: str = remaining[index]
            if token in operations:
                if operation is not None:
                    return None
                expected: Optional[str] = operations[token]
                if expected is None:
                    operation = token
                    parsed[token] = None
                    index += 1
                    continue
                if index + 1 >= len(remaining) or remaining[index + 1].startswith("--"):
                    return None
                operation = token
                parsed[token] = remaining[index + 1]
                index += 2
                continue
            if token in flag_set:
                if token in parsed:
                    return None
                parsed[token] = None
                index += 1
                continue
            if token in valued_set:
                if token in parsed or index + 1 >= len(remaining) or remaining[index + 1].startswith("--"):
                    return None
                parsed[token] = remaining[index + 1]
                index += 2
                continue
            return None
        if operation is None:
            return None
        return operation, parsed
