from pathlib import Path
from typing import Any, ClassVar, Dict, List, Set

from rdflib import Graph, URIRef
from rdflib.namespace import RDF

from infobim.project.adapter.units import ProjectUnits
from infobim.project.domain.model.contract import ProjectContract


class IfcModelFromTriples:
    """
    The IFC model the triples of the project describe, made with ifcopenshell.

    What the project says in the Turtle of ``payload/triple`` about its IfcProject is read, and the IfcProject is
    written to a new IFC model with everything that is said of it: its identity and descriptive attributes and the
    units of its assignment, each unit with everything it holds. The model is made in the schema it is asked for, and
    it is returned, not written: what else goes in it is up to the caller. The Turtle files that say what the
    container says about the elements (their documents and tags, in a file for each IFC class) are not IFC, and are not
    converted; an IFC term the IfcProject says that this does not know is an error, so nothing the project says is lost
    without telling.
    """

    ATTRIBUTES: ClassVar[Dict[str, str]] = {
        "globalId_IfcRoot": "GlobalId",
        "name_IfcRoot": "Name",
        "description_IfcRoot": "Description",
        "objectType_IfcObject": "ObjectType",
        "objectType_IfcContext": "ObjectType",
        "longName_IfcContext": "LongName",
        "phase_IfcContext": "Phase",
    }
    EXPRESS_DOUBLE: ClassVar[str] = ProjectUnits.EXPRESS_DOUBLE

    def create(self, project_path: Path, schema: str) -> Any:
        """
        The IFC model, in the schema, with the IfcProject of the project and its units.

        Raises:
            FileNotFoundError: the project has no IfcProject descriptor.
            LookupError: the descriptor does not declare exactly one IfcProject, or says one thing of it more than once.
            ValueError: the IfcProject says something this does not know how to write in IFC.
        """
        import ifcopenshell

        graph, subject, namespace = ProjectUnits.read(project_path)
        model: Any = ifcopenshell.file(schema=schema)
        attributes: Dict[str, Any] = {}
        assignments: List[Any] = []
        for predicate, value in graph.predicate_objects(subject):
            if predicate == RDF.type or not str(predicate).startswith(ProjectContract.IFCOWL_NAMESPACE_BASE):
                continue
            name: str = str(predicate).rsplit("#", 1)[-1]
            if name == ProjectUnits.ASSIGNMENT_PROPERTY:
                assignments.append(value)
            elif name in self.ATTRIBUTES:
                if self.ATTRIBUTES[name] in attributes:
                    raise LookupError(f"The IfcProject {subject} says its {self.ATTRIBUTES[name]} more than once.")
                attributes[self.ATTRIBUTES[name]] = str(value)
            else:
                raise ValueError(f"The IfcProject {subject} says {name}, which the conversion to IFC does not know.")

        if len(assignments) > 1:
            raise LookupError(f"The IfcProject {subject} declares {len(assignments)} unit assignments, and it has one.")

        project: Any = model.create_entity("IfcProject", **attributes)
        if assignments:
            project.UnitsInContext = self._assignment(model, graph, namespace, assignments[0])

        return model

    @classmethod
    def _assignment(cls, model: Any, graph: Graph, namespace: str, node: Any) -> Any:
        cache: Dict[Any, Any] = {}
        units: List[Any] = [
            cls._unit(model, graph, namespace, unit, cache)
            for unit in sorted(graph.objects(node, URIRef(f"{namespace}{ProjectUnits.UNITS_PROPERTY}")))
        ]
        return model.create_entity("IfcUnitAssignment", Units=units)

    @classmethod
    def _unit(cls, model: Any, graph: Graph, namespace: str, node: Any, cache: Dict[Any, Any]) -> Any:
        """A unit, with everything it holds; a unit that many name is made once."""
        if node in cache:
            return cache[node]

        classes: Set[str] = {str(kind)[len(namespace):] for kind in graph.objects(node, RDF.type) if str(kind).startswith(namespace)}
        if "IfcSIUnit" in classes:
            attributes: Dict[str, Any] = {
                "UnitType": cls._term(graph, node, namespace, "unitType_IfcNamedUnit"),
                "Name": cls._term(graph, node, namespace, "name_IfcSIUnit"),
            }
            prefixes: List[Any] = list(graph.objects(node, URIRef(f"{namespace}prefix_IfcSIUnit")))
            if prefixes:
                attributes["Prefix"] = str(prefixes[0]).rsplit("#", 1)[-1]
            unit: Any = model.create_entity("IfcSIUnit", **attributes)
        elif classes & {"IfcConversionBasedUnit", "IfcConversionBasedUnitWithOffset"}:
            unit = cls._conversion(model, graph, namespace, node, "IfcConversionBasedUnitWithOffset" in classes, cache)
        elif ProjectUnits.DERIVED_CLASS in classes:
            unit = cls._derived(model, graph, namespace, node, cache)
        else:
            raise ValueError(f"The unit {node} is of no class the conversion to IFC knows: {sorted(classes)}.")

        cache[node] = unit
        return unit

    @classmethod
    def _conversion(cls, model: Any, graph: Graph, namespace: str, node: Any, offset: bool, cache: Dict[Any, Any]) -> Any:
        exponents_node: Any = cls._one(graph, node, namespace, "dimensions_IfcNamedUnit")
        exponents: Any = model.create_entity("IfcDimensionalExponents", **{
            attribute: int(cls._one(graph, exponents_node, namespace, f"{word}_IfcDimensionalExponents"))
            for attribute, word in ProjectUnits.EXPONENTS.items()
        })
        measure: Any = cls._one(graph, node, namespace, "conversionFactor_IfcConversionBasedUnit")
        quantity: Any = cls._one(graph, measure, namespace, "valueComponent_IfcMeasureWithUnit")
        kinds: List[str] = [str(kind)[len(namespace):] for kind in graph.objects(quantity, RDF.type) if str(kind).startswith(namespace)]
        if len(kinds) != 1:
            raise LookupError(f"The value {quantity} of a conversion factor is of {len(kinds)} IFC types, and it is of one.")
        value: Any = model.create_entity(kinds[0], wrappedValue=float(cls._one(graph, quantity, "", cls.EXPRESS_DOUBLE, whole=True)))
        factor: Any = model.create_entity(
            "IfcMeasureWithUnit",
            ValueComponent=value,
            UnitComponent=cls._unit(model, graph, namespace, cls._one(graph, measure, namespace, "unitComponent_IfcMeasureWithUnit"), cache),
        )
        attributes: Dict[str, Any] = {
            "Dimensions": exponents,
            "UnitType": cls._term(graph, node, namespace, "unitType_IfcNamedUnit"),
            "Name": str(cls._one(graph, node, namespace, "name_IfcConversionBasedUnit")),
            "ConversionFactor": factor,
        }
        if offset:
            attributes["ConversionOffset"] = float(cls._one(graph, node, namespace, "conversionOffset_IfcConversionBasedUnitWithOffset"))
            return model.create_entity("IfcConversionBasedUnitWithOffset", **attributes)

        return model.create_entity("IfcConversionBasedUnit", **attributes)

    @classmethod
    def _derived(cls, model: Any, graph: Graph, namespace: str, node: Any, cache: Dict[Any, Any]) -> Any:
        parts: List[Any] = sorted(graph.objects(node, URIRef(f"{namespace}elements_IfcDerivedUnit")))
        elements: List[Any] = [
            model.create_entity(
                "IfcDerivedUnitElement",
                Unit=cls._unit(model, graph, namespace, cls._one(graph, part, namespace, "unit_IfcDerivedUnitElement"), cache),
                Exponent=int(cls._one(graph, part, namespace, "exponent_IfcDerivedUnitElement")),
            )
            for part in parts
        ]
        attributes: Dict[str, Any] = {"Elements": elements, "UnitType": cls._term(graph, node, namespace, "unitType_IfcDerivedUnit")}
        defined: List[Any] = list(graph.objects(node, URIRef(f"{namespace}userDefinedType_IfcDerivedUnit")))
        if defined:
            attributes["UserDefinedType"] = str(defined[0])

        return model.create_entity("IfcDerivedUnit", **attributes)

    @classmethod
    def _one(cls, graph: Graph, node: Any, namespace: str, name: str, whole: bool = False) -> Any:
        predicate: str = name if whole else f"{namespace}{name}"
        values: List[Any] = list(graph.objects(node, URIRef(predicate)))
        if len(values) != 1:
            raise LookupError(f"The resource {node} says {predicate.rsplit('#', 1)[-1]} {len(values)} times, and it says it once.")

        return values[0]

    @classmethod
    def _term(cls, graph: Graph, node: Any, namespace: str, name: str) -> str:
        """The word of an ifcOWL enumeration value a property of the node names."""
        return str(cls._one(graph, node, namespace, name)).rsplit("#", 1)[-1]
