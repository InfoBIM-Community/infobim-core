from typing import Any, List


class IfcProjectContexts:
    """
    The representation contexts of an IFC model, registered in its IfcProject.

    The IfcProject lists the contexts the geometry of the model is measured in, and only the ones that are not a
    subcontext of another: a subcontext (Body, Axis…) is known by the context it hangs from. A representation copied from
    another model arrives with its contexts, and the IfcProject of the model that receives it knows none of them until
    they are listed.
    """

    @classmethod
    def register(cls, model: Any) -> List[Any]:
        """
        List in the IfcProject the contexts of the model that are not subcontexts and that it does not list yet.

        Returns the contexts that were registered, in the order of the model.

        Raises:
            LookupError: the model has not exactly one IfcProject.
        """
        projects: List[Any] = list(model.by_type("IfcProject"))
        if len(projects) != 1:
            raise LookupError(f"The model has {len(projects)} IfcProject, and exactly one lists its representation contexts.")

        project: Any = projects[0]
        listed: List[Any] = list(project.RepresentationContexts or ())
        known: set = {context.id() for context in listed}
        roots: List[Any] = [
            context
            for context in model.by_type("IfcRepresentationContext")
            if not context.is_a("IfcGeometricRepresentationSubContext") and context.id() not in known
        ]
        if roots:
            project.RepresentationContexts = tuple(listed + roots)

        return roots
