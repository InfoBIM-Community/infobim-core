import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar


@dataclass(frozen=True)
class IfcOriginalFile:
    """The IFC file an element comes from, as the copies of the federation say it: where it is, and what it held when it was federated."""

    #: The path relative to the project when the file is in it, else its file URI.
    location: str
    #: The SHA-256 of the bytes of the file, in hexadecimal.
    sha256: str

    @classmethod
    def of(cls, project_path: Path, source_path: Path) -> "IfcOriginalFile":
        digest = hashlib.sha256()
        with source_path.open("rb") as stream:
            for block in iter(lambda: stream.read(1 << 20), b""):
                digest.update(block)

        return cls(IfcOriginalReference.location(project_path, source_path), digest.hexdigest())


class IfcOriginalReference:
    """
    The pointer from a copy of an IFC element to the element it was copied from.

    It is an IfcDocumentReference, which is the external reference for an item inside a document: its Location is the
    IFC file the element is in, as a path relative to the project when the file is in it and as a file URI when it is not,
    its Identification the GlobalId of the element, and its Name and Description the ones of the element. What a reference
    has no attribute for is a property related to it by an IfcExternalReferenceRelationship: IfcClass, the class of the element,
    and FileSha256, the SHA-256 of the file as it was when the element was federated, to tell a file that changed since. The reference is associated to the copy by an IfcRelAssociatesDocument. The GlobalId of the
    relationship is made from the one of the element, so that federating the element again gives the same one.
    """

    RELATIONSHIP_NAME: ClassVar[str] = "Original"
    CLASS_PROPERTY: ClassVar[str] = "IfcClass"
    SHA256_PROPERTY: ClassVar[str] = "FileSha256"

    @classmethod
    def location(cls, project_path: Path, source_path: Path) -> str:
        """Where the original file is: relative to the project when it is in it, else its file URI."""
        try:
            return source_path.resolve().relative_to(project_path.resolve()).as_posix()
        except ValueError:
            return source_path.resolve().as_uri()

    @classmethod
    def create(cls, model: Any, copy: Any, original: Any, origin: IfcOriginalFile) -> Any:
        """
        Make in the model the reference to the original element, and associate it to the copy of the element, which is in the model.

        Returns the reference.
        """
        import ifcopenshell.guid

        reference: Any = model.create_entity(
            "IfcDocumentReference",
            Location=origin.location,
            Identification=str(original.GlobalId),
            Name=original.Name,
            Description=original.Description,
        )
        model.create_entity(
            "IfcExternalReferenceRelationship",
            Name=cls.RELATIONSHIP_NAME,
            RelatingReference=reference,
            RelatedResourceObjects=[
                model.create_entity(
                    "IfcPropertySingleValue",
                    Name=cls.CLASS_PROPERTY,
                    NominalValue=model.create_entity("IfcLabel", str(original.is_a())),
                ),
                model.create_entity(
                    "IfcPropertySingleValue",
                    Name=cls.SHA256_PROPERTY,
                    NominalValue=model.create_entity("IfcLabel", origin.sha256),
                ),
            ],
        )
        model.create_entity(
            "IfcRelAssociatesDocument",
            GlobalId=ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:infobim:original/{original.GlobalId}").hex),
            RelatedObjects=[copy],
            RelatingDocument=reference,
        )

        return reference
