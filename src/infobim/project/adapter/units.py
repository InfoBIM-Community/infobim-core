import re
from pathlib import Path
from typing import Any, ClassVar, Dict, List, Optional, Set, Tuple

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

from infobim.ifc.adapter.readonly_model import IfcReadonlyModel
from infobim.project.domain.model.contract import ProjectContract

#: What makes a unit one the project already has: its kind, its unit type and, for a user defined one, the word that names it.
UnitKey = Tuple[str, str, str]


class ProjectUnits:
    """
    The units the project declares, and the ones it takes from an IFC model.

    The IfcProject of the project, in ``payload/triple/ifc_project.ttl`` of the reserved dataset, carries its units
    the way ifcOWL says: ``unitsInContext_IfcContext`` names an IfcUnitAssignment, and its ``units_IfcUnitAssignment``
    are the units. A unit is told from another by its type (length, area, mass…) and, for a derived unit, by the word
    that names it when it is user defined. A unit the project has is authoritative, whatever scale it is in: only the
    types it has no unit of are copied from the IFC model, with everything each unit holds.
    """

    ASSIGNMENT_CLASS: ClassVar[str] = "IfcUnitAssignment"
    ASSIGNMENT_PROPERTY: ClassVar[str] = "unitsInContext_IfcContext"
    UNITS_PROPERTY: ClassVar[str] = "units_IfcUnitAssignment"
    NAMED_CLASSES: ClassVar[Tuple[str, ...]] = ("IfcSIUnit", "IfcConversionBasedUnit", "IfcConversionBasedUnitWithOffset")
    DERIVED_CLASS: ClassVar[str] = "IfcDerivedUnit"
    EXPRESS_DOUBLE: ClassVar[str] = "https://w3id.org/express#hasDouble"
    #: The exponents of a conversion based unit, by the attribute of IfcDimensionalExponents and the word of its ifcOWL property.
    EXPONENTS: ClassVar[Dict[str, str]] = {
        "LengthExponent": "lengthExponent",
        "MassExponent": "massExponent",
        "TimeExponent": "timeExponent",
        "ElectricCurrentExponent": "electricCurrentExponent",
        "ThermodynamicTemperatureExponent": "thermodynamicTemperatureExponent",
        "AmountOfSubstanceExponent": "amountOfSubstanceExponent",
        "LuminousIntensityExponent": "luminousIntensityExponent",
    }
    NAMED: ClassVar[str] = "named"
    DERIVED: ClassVar[str] = "derived"

    @staticmethod
    def descriptor_path(project_path: Path) -> Path:
        return project_path.joinpath(
            ProjectContract.DATASET_NAME,
            ProjectContract.PAYLOAD_DIRECTORY_NAME,
            ProjectContract.TRIPLE_DIRECTORY_NAME,
            ProjectContract.IFC_PROJECT_FILE_NAME,
        )

    @classmethod
    def read(cls, project_path: Path) -> Tuple[Graph, URIRef, str]:
        """
        The graph of the IfcProject of the project, the subject that is the IfcProject, and the ifcOWL namespace it is typed in.

        Raises:
            FileNotFoundError: the project has no IfcProject descriptor.
            LookupError: the descriptor does not declare exactly one IfcProject.
        """
        file: Path = cls.descriptor_path(project_path)
        if not file.is_file():
            raise FileNotFoundError(f"The project at {project_path} has no IfcProject descriptor at {file}.")

        graph: Graph = Graph()
        graph.parse(str(file), format="turtle")
        projects: List[Tuple[URIRef, str]] = sorted({
            (subject, str(kind)[: -len("IfcProject")])
            for subject, kind in graph.subject_objects(RDF.type)
            if isinstance(subject, URIRef)
            and str(kind).startswith(ProjectContract.IFCOWL_NAMESPACE_BASE)
            and str(kind).endswith("#IfcProject")
        })
        if len(projects) != 1:
            raise LookupError(f"The descriptor {file} declares {len(projects)} IfcProject, and the project has exactly one.")

        return graph, projects[0][0], projects[0][1]

    @classmethod
    def required(cls, model_path: Path) -> Dict[UnitKey, Any]:
        """
        The units the IFC model declares for its project, by type, in the order it declares them.

        Raises:
            LookupError: the model has not exactly one IfcProject.
            ValueError: a unit is of a class this does not copy, or the model has two units of one type.
        """
        model: Any = IfcReadonlyModel.open(model_path)
        projects: List[Any] = list(model.by_type("IfcProject"))
        if len(projects) != 1:
            raise LookupError(f"The model {model_path.name} has {len(projects)} IfcProject, and exactly one declares its units.")

        assignment: Any = projects[0].UnitsInContext
        units: Dict[UnitKey, Any] = {}
        for unit in list(getattr(assignment, "Units", None) or []):
            key: UnitKey = cls._key_of_unit(unit, model_path)
            if key in units:
                raise ValueError(f"The model {model_path.name} declares more than one unit of the type {key[1]}.")
            units[key] = unit

        return units

    @classmethod
    def declared(cls, graph: Graph, subject: URIRef, namespace: str) -> Set[UnitKey]:
        """The types of the units the IfcProject declares."""
        keys: Set[UnitKey] = set()
        for assignment in graph.objects(subject, URIRef(f"{namespace}{cls.ASSIGNMENT_PROPERTY}")):
            for unit in graph.objects(assignment, URIRef(f"{namespace}{cls.UNITS_PROPERTY}")):
                keys.add(cls._key_of_node(graph, unit, namespace))

        return keys

    @classmethod
    def missing(cls, project_path: Path, model_path: Path) -> List[UnitKey]:
        """The types of the units the IFC model declares and the project does not."""
        graph, subject, namespace = cls.read(project_path)
        declared: Set[UnitKey] = cls.declared(graph, subject, namespace)

        return [key for key in cls.required(model_path) if key not in declared]

    @classmethod
    def copy_missing(cls, project_path: Path, model_path: Path) -> List[UnitKey]:
        """
        Copy into the IfcProject the units of the types it has none of, and write the descriptor when any was.

        Returns the types that were copied.
        """
        graph, subject, namespace = cls.read(project_path)
        declared: Set[UnitKey] = cls.declared(graph, subject, namespace)
        required: Dict[UnitKey, Any] = cls.required(model_path)
        copied: List[UnitKey] = [key for key in required if key not in declared]
        if not copied:
            return copied

        assignment: URIRef = cls._assignment(graph, subject, namespace)
        for key in copied:
            graph.add((assignment, URIRef(f"{namespace}{cls.UNITS_PROPERTY}"), cls._add(graph, namespace, subject, required[key])))

        graph.bind("ifcowl", Namespace(namespace), replace=True)
        cls.descriptor_path(project_path).write_bytes(graph.serialize(format="turtle", encoding="utf-8"))

        return copied

    @classmethod
    def assign(cls, project_path: Path, units: Dict[str, Optional[Any]]) -> None:
        """
        Give the IfcProject, for each unit type of the dictionary, the unit it names in place of the one the project has of the type, or none
        when the unit is None: the unit is an IFC unit (an IfcSIUnit or an IfcConversionBasedUnit) written with everything it holds. The units of
        the other types, and everything else the descriptor says, are left as they are, and the descriptor is replaced whole, so it is never left
        half written. What a unit that was taken out held, and nothing else names, is taken out with it.

        Raises:
            FileNotFoundError: the project has no IfcProject descriptor.
            LookupError: the descriptor does not declare exactly one IfcProject, or declares more than one unit assignment for it.
            ValueError: a unit of the descriptor, or the one given, is of a class this does not write.
        """
        graph, subject, namespace = cls.read(project_path)
        units_property: URIRef = URIRef(f"{namespace}{cls.UNITS_PROPERTY}")
        released: List[Any] = []
        existing: List[Any] = list(graph.objects(subject, URIRef(f"{namespace}{cls.ASSIGNMENT_PROPERTY}")))
        if len(existing) > 1:
            raise LookupError(f"The IfcProject {subject} declares {len(existing)} unit assignments, and it has one.")
        if existing:
            for node in list(graph.objects(existing[0], units_property)):
                kind, unit_type, _ = cls._key_of_node(graph, node, namespace)
                if kind == cls.NAMED and unit_type in units:
                    graph.remove((existing[0], units_property, node))
                    released.append(node)

        for unit in units.values():
            if unit is not None:
                graph.add((cls._assignment(graph, subject, namespace), units_property, cls._add(graph, namespace, subject, unit)))

        # What a unit held is let go only after the new ones are written: a unit the old one held (the SI unit a conversion is a multiple of) may be one the new one holds too.
        for node in released:
            cls._release(graph, subject, node)

        cls.write(project_path, graph, namespace)

    @classmethod
    def write(cls, project_path: Path, graph: Graph, namespace: str) -> None:
        """Replace the descriptor of the project by the graph, whole: it is written beside it first, so it is never left half written."""
        graph.bind("ifcowl", Namespace(namespace), replace=True)
        graph.bind("express", Namespace(f"{cls.EXPRESS_DOUBLE.rsplit('#', 1)[0]}#"), replace=True)
        file: Path = cls.descriptor_path(project_path)
        temporary: Path = file.with_name(f"{file.name}.tmp")
        temporary.write_bytes(graph.serialize(format="turtle", encoding="utf-8"))
        temporary.replace(file)

    @classmethod
    def _release(cls, graph: Graph, project: URIRef, node: Any) -> None:
        """Take a unit out of the graph, with what it holds that nothing else names, when nothing names it: the units are made of nodes under the project and of blank nodes."""
        pending: List[Any] = [node]
        while pending:
            current: Any = pending.pop()
            if any(True for _ in graph.subject_predicates(current)):
                continue
            held: List[Any] = [
                value for value in graph.objects(current)
                if isinstance(value, BNode) or (isinstance(value, URIRef) and str(value).startswith(f"{project}/unit/"))
            ]
            graph.remove((current, None, None))
            pending.extend(held)

    @classmethod
    def _assignment(cls, graph: Graph, subject: URIRef, namespace: str) -> URIRef:
        """The unit assignment of the IfcProject: the one it has, or a new one."""
        assignments: List[Any] = list(graph.objects(subject, URIRef(f"{namespace}{cls.ASSIGNMENT_PROPERTY}")))
        if len(assignments) > 1:
            raise LookupError(f"The IfcProject {subject} declares {len(assignments)} unit assignments, and it has one.")
        if assignments:
            return assignments[0]

        assignment: URIRef = URIRef(f"{subject}/units")
        graph.add((assignment, RDF.type, URIRef(f"{namespace}{cls.ASSIGNMENT_CLASS}")))
        graph.add((subject, URIRef(f"{namespace}{cls.ASSIGNMENT_PROPERTY}"), assignment))

        return assignment

    @classmethod
    def _key_of_unit(cls, unit: Any, model_path: Path) -> UnitKey:
        if unit.is_a("IfcContextDependentUnit"):
            raise ValueError(f"The unit {unit.is_a()} of the model {model_path.name} is not one the project copies.")
        if unit.is_a("IfcNamedUnit"):
            return (cls.NAMED, str(unit.UnitType), "")
        if unit.is_a(cls.DERIVED_CLASS):
            return (cls.DERIVED, str(unit.UnitType), str(unit.UserDefinedType or ""))

        raise ValueError(f"The unit {unit.is_a()} of the model {model_path.name} is not one the project copies.")

    @classmethod
    def _key_of_node(cls, graph: Graph, unit: Any, namespace: str) -> UnitKey:
        classes: Set[str] = {str(kind)[len(namespace):] for kind in graph.objects(unit, RDF.type) if str(kind).startswith(namespace)}
        if classes & set(cls.NAMED_CLASSES):
            return (cls.NAMED, cls._single(graph, unit, f"{namespace}unitType_IfcNamedUnit"), "")
        if cls.DERIVED_CLASS in classes:
            defined: List[Any] = list(graph.objects(unit, URIRef(f"{namespace}userDefinedType_IfcDerivedUnit")))
            return (cls.DERIVED, cls._single(graph, unit, f"{namespace}unitType_IfcDerivedUnit"), str(defined[0]) if defined else "")

        raise ValueError(f"The unit {unit} that the project declares is of no class the project reads: {sorted(classes)}.")

    @staticmethod
    def _single(graph: Graph, node: Any, predicate: str) -> str:
        values: List[Any] = list(graph.objects(node, URIRef(predicate)))
        if len(values) != 1:
            raise LookupError(f"The unit {node} has {len(values)} values of {predicate.rsplit('#', 1)[-1]}, and it has one.")

        return str(values[0]).rsplit("#", 1)[-1]

    @classmethod
    def _add(cls, graph: Graph, namespace: str, project: URIRef, unit: Any) -> URIRef:
        """Write a unit, with everything it holds, as the subject it is named by; the same unit is the same subject."""
        def term(name: str) -> URIRef:
            return URIRef(f"{namespace}{name}")

        if unit.is_a("IfcSIUnit"):
            node: URIRef = cls._node(project, "si", unit.Prefix, unit.Name, unit.UnitType)
            graph.add((node, RDF.type, term("IfcSIUnit")))
            graph.add((node, term("unitType_IfcNamedUnit"), term(str(unit.UnitType))))
            graph.add((node, term("name_IfcSIUnit"), term(str(unit.Name))))
            if unit.Prefix:
                graph.add((node, term("prefix_IfcSIUnit"), term(str(unit.Prefix))))
            return node

        if unit.is_a("IfcConversionBasedUnit"):
            node = cls._node(project, "conversion", unit.Name, unit.UnitType)
            graph.add((node, RDF.type, term(str(unit.is_a()))))
            graph.add((node, term("unitType_IfcNamedUnit"), term(str(unit.UnitType))))
            graph.add((node, term("name_IfcConversionBasedUnit"), Literal(str(unit.Name))))
            exponents: URIRef = URIRef(f"{node}/dimensions")
            graph.add((exponents, RDF.type, term("IfcDimensionalExponents")))
            for attribute, name in cls.EXPONENTS.items():
                graph.add((exponents, term(f"{name}_IfcDimensionalExponents"), Literal(int(getattr(unit.Dimensions, attribute)))))
            graph.add((node, term("dimensions_IfcNamedUnit"), exponents))
            factor: Any = unit.ConversionFactor
            measure: URIRef = URIRef(f"{node}/factor")
            value: Any = factor.ValueComponent
            quantity: URIRef = URIRef(f"{measure}/value")
            graph.add((quantity, RDF.type, term(str(value.is_a()))))
            graph.add((quantity, URIRef(cls.EXPRESS_DOUBLE), Literal(float(value.wrappedValue))))
            graph.add((measure, RDF.type, term("IfcMeasureWithUnit")))
            graph.add((measure, term("valueComponent_IfcMeasureWithUnit"), quantity))
            graph.add((measure, term("unitComponent_IfcMeasureWithUnit"), cls._add(graph, namespace, project, factor.UnitComponent)))
            graph.add((node, term("conversionFactor_IfcConversionBasedUnit"), measure))
            if unit.is_a("IfcConversionBasedUnitWithOffset"):
                graph.add((node, term("conversionOffset_IfcConversionBasedUnitWithOffset"), Literal(float(unit.ConversionOffset))))
            return node

        if unit.is_a("IfcDerivedUnit"):
            node = cls._node(project, "derived", unit.UnitType, unit.UserDefinedType)
            graph.add((node, RDF.type, term("IfcDerivedUnit")))
            graph.add((node, term("unitType_IfcDerivedUnit"), term(str(unit.UnitType))))
            if unit.UserDefinedType:
                graph.add((node, term("userDefinedType_IfcDerivedUnit"), Literal(str(unit.UserDefinedType))))
            for index, element in enumerate(list(unit.Elements or [])):
                part: URIRef = URIRef(f"{node}/element/{index}")
                graph.add((part, RDF.type, term("IfcDerivedUnitElement")))
                graph.add((part, term("unit_IfcDerivedUnitElement"), cls._add(graph, namespace, project, element.Unit)))
                graph.add((part, term("exponent_IfcDerivedUnitElement"), Literal(int(element.Exponent))))
                graph.add((node, term("elements_IfcDerivedUnit"), part))
            return node

        raise ValueError(f"The unit {unit.is_a()} is not one the project copies.")

    @staticmethod
    def _node(project: URIRef, kind: str, *parts: Optional[str]) -> URIRef:
        slug: str = ".".join(re.sub(r"[^A-Za-z0-9_-]", "-", str(part)) for part in parts if part)
        return URIRef(f"{project}/unit/{kind}.{slug}")
