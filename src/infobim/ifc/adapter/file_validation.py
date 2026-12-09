from pathlib import Path
from typing import Any, Dict, List


class IfcFileValidation:
    """An IFC file validated against the schema it declares and the EXPRESS rules of it."""

    @classmethod
    def issues(cls, path: Path) -> List[Dict[str, Any]]:
        """
        Validate the file and tell every issue it has, none when it is valid.
        """
        import ifcopenshell
        import ifcopenshell.validate

        model: Any = ifcopenshell.open(str(path))
        logger: Any = ifcopenshell.validate.json_logger()
        ifcopenshell.validate.validate(model, logger, express_rules=True)
        return list(logger.statements)

    @classmethod
    def check(cls, path: Path) -> None:
        """
        Validate the file.

        Raises:
            ValueError: the file has issues; all of them are told.
        """
        issues: List[Dict[str, Any]] = cls.issues(path)
        if issues:
            told: str = "; ".join(f"{issue.get('level')}: {issue.get('message')}" for issue in issues)
            raise ValueError(f"The IFC file {path.name} is not valid, it has {len(issues)} issue(s): {told}")
