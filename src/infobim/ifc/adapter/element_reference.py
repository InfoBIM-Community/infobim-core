from typing import Any, Optional


class IfcElementReferenceCopy:
    """
    An entity an IFC element references, copied to another IFC model and linked to the copy of the element.

    The entity is copied with everything it reaches, which is what makes it one in the model it comes from: it is made
    again in the other model, not pointed at. The IfcOwnerHistory of an element reaches the person, the organization and
    the application that own it; its IfcObjectPlacement reaches the placement it is relative to, up the chain, with the
    axes and points of each, and none of the spatial elements the placements are of. An element that references nothing
    by the attribute has nothing to copy: its copy has nothing either.
    """

    @classmethod
    def copy(cls, element: Any, model: Any, copy: Any, attribute: str) -> Optional[Any]:
        """
        Copy the entity the attribute of the element references to the model, and make it the one the attribute of the copy of the element,
        which is in the model, references.

        Returns the copied entity, or None when the element references none.
        """
        referenced: Any = getattr(element, attribute)
        if referenced is None:
            return None

        copied: Any = model.add(referenced)
        setattr(copy, attribute, copied)

        return copied
