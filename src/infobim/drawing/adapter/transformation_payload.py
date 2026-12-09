"""Shared file-layout contract for the files a drawing leaves in the project."""

import re
import hashlib
from pathlib import Path
from typing import ClassVar, Optional, Pattern, Tuple

from infobim.project.domain.model.contract import ProjectContract


class TransformationPayloadPath:
    """Identify a drawing by its content.

    A drawing is addressed by the SHA-256 of its bytes, so working on the
    same content again reuses the same identifier and the same files: the
    digest itself is the identifier, not a UUID derived from it, so what is
    kept can be verified against its source without any separate manifest.
    """

    @classmethod
    def identifier_for(cls, source: Path) -> str:
        return hashlib.sha256(source.read_bytes()).hexdigest()


class SheetDocumentPath:
    """Resolve where what a sheet leaves in the project belongs on disk.

    The DXF a DWG sheet is converted into goes in the document directory of
    the project's reserved dataset (``.__infobim__/payload/document``), named
    after the SHA-256 of the DWG, an underscore and the name of the sheet.
    Nothing else of a sheet is copied: its views are regions of it.
    """

    ROOT_SEGMENTS: ClassVar[Tuple[str, ...]] = ("payload", "document")
    SEPARATOR: ClassVar[str] = "_"
    DXF_SUFFIX: ClassVar[str] = ".dxf"
    PREFIXED: ClassVar[Pattern[str]] = re.compile(r"^([0-9a-f]{64})_")

    @classmethod
    def directory_for(cls, container: Path) -> Path:
        return container.joinpath(ProjectContract.DATASET_NAME, *cls.ROOT_SEGMENTS)

    @classmethod
    def prefix_for(cls, sheet: Path) -> str:
        """What every file name of what the sheet leaves starts with."""
        return f"{TransformationPayloadPath.identifier_for(sheet)}{cls.SEPARATOR}"

    @classmethod
    def hash_of(cls, name: str) -> Optional[str]:
        """The hash of the sheet a file name starts with, none when it starts with none."""
        found = cls.PREFIXED.match(name)
        return found.group(1) if found else None

    @classmethod
    def converted_for(cls, container: Path, sheet: Path) -> Path:
        """The DXF a DWG sheet is converted into."""
        return cls.directory_for(container) / f"{cls.prefix_for(sheet)}{sheet.stem}{cls.DXF_SUFFIX}"
