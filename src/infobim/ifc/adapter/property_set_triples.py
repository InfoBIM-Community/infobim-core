from pathlib import Path
from typing import Any, ClassVar, Dict, List, Set, Tuple
from urllib.parse import quote

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF

from infobim.ifc.adapter.ifc_datatype import IfcDatatype
from infobim.project.adapter.units import ProjectUnits

#: A property of a set: its name, the IFC type of its value (``IfcLabel``) and the value.
KeptProperty = Tuple[str, str, Any]
#: A property set: its name and its properties, in the order of their names.
KeptSet = Tuple[str, List[KeptProperty]]


class IfcPropertySetTriples:
    """
    The property sets of the IfcProject, as the descriptor of the project says them.

    ``ifc_project.ttl`` says a property set the way ifcOWL does. An IfcRelDefinesByProperties relates the IfcProject
    (``relatedObjects_IfcRelDefinesByProperties``) to an IfcPropertySet (``relatingPropertyDefinition_…``) that is named
    (``name_IfcRoot``) and holds its properties (``hasProperties_IfcPropertySet``): each an IfcPropertySingleValue, with its
    name (``name_IfcProperty``) and its value (``nominalValue_IfcPropertySingleValue``), which is a node of the IFC type of
    the value (an IfcLabel, an IfcReal…) with the value as an EXPRESS literal (``hasString``, ``hasInteger``, ``hasDouble``,
    ``hasBoolean``), as the descriptor says the numbers of its units.

    That is all a property set of the IfcProject can be here. A quantity set, another kind of property (a bounded, listed or
    enumerated value, a complex property), or anything more said of one of those nodes is an error: the sets are written again
    whenever one changes, and nothing the descriptor says may be lost without telling. The GlobalIds of the relationship, of
    the set and of its properties are not kept; they are made when an IFC model is made of the sets.
    """

    RELATION: ClassVar[str] = "IfcRelDefinesByProperties"
    DEFINITION: ClassVar[str] = "IfcPropertySet"
    PROPERTY: ClassVar[str] = "IfcPropertySingleValue"
    RELATED: ClassVar[str] = "relatedObjects_IfcRelDefinesByProperties"
    RELATING: ClassVar[str] = "relatingPropertyDefinition_IfcRelDefinesByProperties"
    HAS_PROPERTIES: ClassVar[str] = "hasProperties_IfcPropertySet"
    SET_NAME: ClassVar[str] = "name_IfcRoot"
    PROPERTY_NAME: ClassVar[str] = "name_IfcProperty"
    NOMINAL_VALUE: ClassVar[str] = "nominalValue_IfcPropertySingleValue"
    EXPRESS: ClassVar[str] = "https://w3id.org/express#"
    #: The EXPRESS property that holds the value, by the datatype the IFC type of the value is.
    VALUE_PROPERTIES: ClassVar[Dict[str, str]] = {
        IfcDatatype.STRING: "hasString",
        IfcDatatype.INTEGER: "hasInteger",
        IfcDatatype.DOUBLE: "hasDouble",
        IfcDatatype.BOOLEAN: "hasBoolean",
    }
    #: What the datatype of a value is in Python, to tell a value that is not of the type it says it is.
    PYTHON_TYPES: ClassVar[Dict[str, type]] = {
        IfcDatatype.STRING: str,
        IfcDatatype.INTEGER: int,
        IfcDatatype.DOUBLE: float,
        IfcDatatype.BOOLEAN: bool,
    }

    @classmethod
    def attach(cls, model: Any, project_path: Path) -> None:
        """
        Make in the model, for the IfcProject it holds, the property sets the descriptor of the project says of its IfcProject.

        Raises:
            FileNotFoundError: the project has no IfcProject descriptor.
            LookupError: the descriptor does not declare exactly one IfcProject, or says something of a set more than once, or the model has not exactly one IfcProject.
            ValueError: the descriptor says of a property set something this does not keep.
        """
        import ifcopenshell.guid

        graph, subject, namespace = ProjectUnits.read(project_path)
        projects: List[Any] = list(model.by_type("IfcProject"))
        if len(projects) != 1:
            raise LookupError(f"The model has {len(projects)} IfcProject, and the property sets go to the one.")

        for name, properties in cls.read(graph, subject, namespace, str(model.schema_identifier)):
            definition: Any = model.create_entity(
                cls.DEFINITION,
                GlobalId=ifcopenshell.guid.new(),
                Name=name,
                HasProperties=[
                    model.create_entity(
                        cls.PROPERTY,
                        Name=property_name,
                        NominalValue=model.create_entity(type_name, wrappedValue=value),
                    )
                    for property_name, type_name, value in properties
                ],
            )
            model.create_entity(
                cls.RELATION,
                GlobalId=ifcopenshell.guid.new(),
                RelatedObjects=[projects[0]],
                RelatingPropertyDefinition=definition,
            )

    @classmethod
    def read(cls, graph: Graph, subject: URIRef, namespace: str, schema: str) -> List[KeptSet]:
        """
        The property sets the graph says of the IfcProject, in the order of their names.

        Raises:
            LookupError: a relationship, set or property says something it says once more than once, or a set is said twice.
            ValueError: something is said of a set that is not a property set of single values, or more is said of a node than this keeps.
        """
        sets: List[KeptSet] = []
        for relation in sorted(graph.subjects(cls._term(namespace, cls.RELATED), subject)):
            cls._expect(graph, relation, namespace, cls.RELATION, {cls.RELATED, cls.RELATING})
            related: List[Any] = list(graph.objects(relation, cls._term(namespace, cls.RELATED)))
            if related != [subject]:
                raise ValueError(f"The relationship {relation} defines {len(related)} objects by a property set, and the IfcProject alone is defined here.")

            definition: Any = cls._one(graph, relation, cls._term(namespace, cls.RELATING))
            cls._expect(graph, definition, namespace, cls.DEFINITION, {cls.SET_NAME, cls.HAS_PROPERTIES})
            name: str = str(cls._one(graph, definition, cls._term(namespace, cls.SET_NAME)))
            nodes: List[Any] = sorted(graph.objects(definition, cls._term(namespace, cls.HAS_PROPERTIES)))
            if not nodes:
                raise ValueError(f"The property set {name} holds no property, and a property set holds one at least.")

            properties: List[KeptProperty] = [cls._property(graph, node, namespace, schema, name) for node in nodes]
            names: List[str] = [property_name for property_name, _, _ in properties]
            if len(set(names)) != len(names):
                raise LookupError(f"The property set {name} says a property more than once.")

            sets.append((name, sorted(properties, key=lambda kept: kept[0])))

        names = [name for name, _ in sets]
        if len(set(names)) != len(names):
            raise LookupError("The IfcProject is defined by more than one property set of one name.")

        return sorted(sets, key=lambda kept: kept[0])

    @classmethod
    def kept(cls, project: Any) -> List[KeptSet]:
        """
        The property sets the IfcProject of an IFC model is defined by, in the order of their names. A set that holds no property
        is not one of them: it says nothing.

        Raises:
            ValueError: the IfcProject is defined by a quantity set, or a set has a property that is not a single value, or has no value,
                or has a value that is not of the type it says.
            LookupError: the IfcProject is defined by two sets of one name, or a set has two properties of one name.
        """
        sets: Dict[str, List[KeptProperty]] = {}
        for relation in list(project.IsDefinedBy or []):
            if not relation.is_a(cls.RELATION):
                continue

            definition: Any = relation.RelatingPropertyDefinition
            if not definition.is_a(cls.DEFINITION):
                raise ValueError(f"The IfcProject is defined by the {definition.is_a()} {definition.Name}, and only property sets are kept in its descriptor.")
            if definition.Name in sets:
                raise LookupError(f"The IfcProject is defined by more than one property set named {definition.Name}.")

            properties: List[KeptProperty] = [cls._kept_property(definition.Name, node, str(project.file.schema_identifier)) for node in list(definition.HasProperties or [])]
            if not properties:
                # The last property of a set was taken away, which is how a set is taken away: a set with no property says nothing.
                continue
            names: List[str] = [name for name, _, _ in properties]
            if len(set(names)) != len(names):
                raise LookupError(f"The property set {definition.Name} has more than one property of one name.")

            sets[definition.Name] = sorted(properties, key=lambda kept: kept[0])

        return [(name, sets[name]) for name in sorted(sets)]

    @classmethod
    def write(cls, graph: Graph, subject: URIRef, namespace: str, project: Any) -> None:
        """
        Make the graph say the property sets the IfcProject of the model is defined by, in place of the ones it said.

        Raises:
            ValueError, LookupError: as ``kept``; nothing is changed in the graph then.
        """
        sets: List[KeptSet] = cls.kept(project)
        cls._clear(graph, subject, namespace)
        for name, properties in sets:
            base: str = f"{subject}/pset/{quote(name, safe='')}"
            definition: URIRef = URIRef(base)
            relation: URIRef = URIRef(f"{base}/relation")
            graph.add((relation, RDF.type, cls._term(namespace, cls.RELATION)))
            graph.add((relation, cls._term(namespace, cls.RELATED), subject))
            graph.add((relation, cls._term(namespace, cls.RELATING), definition))
            graph.add((definition, RDF.type, cls._term(namespace, cls.DEFINITION)))
            graph.add((definition, cls._term(namespace, cls.SET_NAME), Literal(name)))
            for property_name, type_name, value in properties:
                node: URIRef = URIRef(f"{base}/property/{quote(property_name, safe='')}")
                kept_value: URIRef = URIRef(f"{node}/value")
                datatype: str = IfcDatatype.of_type(cls._schema_of(project), type_name)
                graph.add((definition, cls._term(namespace, cls.HAS_PROPERTIES), node))
                graph.add((node, RDF.type, cls._term(namespace, cls.PROPERTY)))
                graph.add((node, cls._term(namespace, cls.PROPERTY_NAME), Literal(property_name)))
                graph.add((node, cls._term(namespace, cls.NOMINAL_VALUE), kept_value))
                graph.add((kept_value, RDF.type, cls._term(namespace, type_name)))
                graph.add((kept_value, URIRef(f"{cls.EXPRESS}{cls.VALUE_PROPERTIES[datatype]}"), Literal(value)))

    @classmethod
    def _clear(cls, graph: Graph, subject: URIRef, namespace: str) -> None:
        """Take out of the graph everything it says to define the IfcProject by property sets."""
        for relation in list(graph.subjects(cls._term(namespace, cls.RELATED), subject)):
            for definition in list(graph.objects(relation, cls._term(namespace, cls.RELATING))):
                for node in list(graph.objects(definition, cls._term(namespace, cls.HAS_PROPERTIES))):
                    for value in list(graph.objects(node, cls._term(namespace, cls.NOMINAL_VALUE))):
                        graph.remove((value, None, None))
                    graph.remove((node, None, None))
                graph.remove((definition, None, None))
            graph.remove((relation, None, None))

    @classmethod
    def _property(cls, graph: Graph, node: Any, namespace: str, schema: str, set_name: str) -> KeptProperty:
        """A property of a set, with its value as the value of the IFC type it says."""
        cls._expect(graph, node, namespace, cls.PROPERTY, {cls.PROPERTY_NAME, cls.NOMINAL_VALUE})
        name: str = str(cls._one(graph, node, cls._term(namespace, cls.PROPERTY_NAME)))
        held: Any = cls._one(graph, node, cls._term(namespace, cls.NOMINAL_VALUE))
        types: List[str] = [str(kind)[len(namespace):] for kind in graph.objects(held, RDF.type) if str(kind).startswith(namespace)]
        if len(types) != 1 or len(list(graph.objects(held, RDF.type))) != 1:
            raise ValueError(f"The value of the property {name} of {set_name} is of {len(types)} IFC types, and it is of one.")

        datatype: str = IfcDatatype.of_type(schema, types[0])
        wanted: str = f"{cls.EXPRESS}{cls.VALUE_PROPERTIES[datatype]}"
        said: List[str] = sorted(str(predicate) for predicate in graph.predicates(held, None) if predicate != RDF.type)
        if said != [wanted]:
            raise ValueError(f"The value of the property {name} of {set_name} is an {types[0]}, which is said by {wanted}, and it says {said}.")

        value: Any = IfcDatatype.convert(str(cls._one(graph, held, URIRef(wanted))), datatype)
        if value is None:
            raise ValueError(f"The property {name} of {set_name} says no value, and a property has one.")

        return name, types[0], value

    @classmethod
    def _kept_property(cls, set_name: str, node: Any, schema: str) -> KeptProperty:
        """A property of a set of a model as it is kept, or an error saying why it cannot be."""
        if not node.is_a(cls.PROPERTY):
            raise ValueError(f"The property {node.Name} of {set_name} is an {node.is_a()}, and only single values are kept in the descriptor.")
        if node.NominalValue is None:
            raise ValueError(f"The property {node.Name} of {set_name} has no value, and a property has one.")

        type_name: str = node.NominalValue.is_a()
        datatype: str = IfcDatatype.of_type(schema, type_name)
        value: Any = node.NominalValue.wrappedValue
        if type(value) is not cls.PYTHON_TYPES[datatype]:
            raise ValueError(f"The property {node.Name} of {set_name} holds {value!r}, which is not a value of its type {type_name}.")

        return str(node.Name), type_name, value

    @staticmethod
    def _schema_of(project: Any) -> str:
        return str(project.file.schema_identifier)

    @staticmethod
    def _term(namespace: str, name: str) -> URIRef:
        return URIRef(f"{namespace}{name}")

    @classmethod
    def _one(cls, graph: Graph, node: Any, predicate: URIRef) -> Any:
        values: List[Any] = list(graph.objects(node, predicate))
        if len(values) != 1:
            raise LookupError(f"The resource {node} says {str(predicate).rsplit('#', 1)[-1].rsplit('/', 1)[-1]} {len(values)} times, and it says it once.")

        return values[0]

    @classmethod
    def _expect(cls, graph: Graph, node: Any, namespace: str, class_name: str, allowed: Set[str]) -> None:
        """
        Raises:
            ValueError: the node is not of that class alone, or says more than the properties allowed.
        """
        kinds: List[str] = sorted(str(kind) for kind in graph.objects(node, RDF.type))
        if kinds != [f"{namespace}{class_name}"]:
            raise ValueError(f"The resource {node} is of {kinds}, and a property set of the IfcProject is made of {class_name}.")

        allowed_terms: Set[str] = {f"{namespace}{name}" for name in allowed}
        unknown: List[str] = sorted(str(predicate) for predicate in graph.predicates(node, None) if predicate != RDF.type and str(predicate) not in allowed_terms)
        if unknown:
            raise ValueError(f"The {class_name} {node} says {unknown}, which the descriptor of the project does not keep for a property set.")
