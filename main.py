"""
Systems Engineering Knowledge Graph Implementation
A toy implementation demonstrating KG-driven systems/software engineering integration
across the V-model lifecycle using Python semantic web technologies.

Required dependencies:
pip install rdflib owlready2 networkx matplotlib pydantic neo4j jsonld
"""

import json
import uuid
from datetime import datetime
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from pathlib import Path

# Core semantic web libraries
from rdflib import Graph, Namespace, URIRef, Literal, BNode
from rdflib.namespace import RDF, RDFS, OWL, XSD
from owlready2 import get_ontology, Thing, ObjectProperty, DataProperty, FunctionalProperty

# Graph analysis and visualization
import networkx as nx
import matplotlib.pyplot as plt

# Data modeling
from pydantic import BaseModel, Field

# Optional: Neo4j integration for scalable backend
try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    print("Neo4j driver not available. Using RDFLib backend only.")


class SystemsEngineeringOntology:
    """
    Core ontology for systems engineering concepts using Owlready2
    """
    
    def __init__(self):
        self.onto = get_ontology("http://example.org/systems_engineering.owl")
        self._create_core_classes()
        self._create_properties()
        
    def _create_core_classes(self):
        """Create fundamental systems engineering classes"""
        with self.onto:
            # Core engineering entities
            class EngineeringArtifact(Thing): pass
            class Requirement(EngineeringArtifact): pass
            class FunctionalRequirement(Requirement): pass
            class NonFunctionalRequirement(Requirement): pass
            class Component(EngineeringArtifact): pass
            class Interface(EngineeringArtifact): pass
            class TestCase(EngineeringArtifact): pass
            class VerificationResult(EngineeringArtifact): pass
            
            # Engineering processes
            class EngineeringActivity(Thing): pass
            class RequirementsAnalysis(EngineeringActivity): pass
            class SystemDesign(EngineeringActivity): pass
            class Implementation(EngineeringActivity): pass
            class Testing(EngineeringActivity): pass
            class Validation(EngineeringActivity): pass
            
            # Engineering tools and environments
            class EngineeringTool(Thing): pass
            class CADTool(EngineeringTool): pass
            class RequirementsManagementTool(EngineeringTool): pass
            class TestingTool(EngineeringTool): pass
            
        self.classes = {
            'EngineeringArtifact': EngineeringArtifact,
            'Requirement': Requirement,
            'FunctionalRequirement': FunctionalRequirement,
            'NonFunctionalRequirement': NonFunctionalRequirement,
            'Component': Component,
            'Interface': Interface,
            'TestCase': TestCase,
            'VerificationResult': VerificationResult,
            'EngineeringActivity': EngineeringActivity,
            'EngineeringTool': EngineeringTool
        }
    
    def _create_properties(self):
        """Create relationships and data properties"""
        with self.onto:
            # Object properties (relationships)
            class derivedFrom(ObjectProperty): pass
            class implements(ObjectProperty): 
                domain = [self.classes['Component']]
                range = [self.classes['Requirement']]
            
            class verifies(ObjectProperty):
                domain = [self.classes['TestCase']]
                range = [self.classes['Requirement']]
                
            class connectsTo(ObjectProperty):
                domain = [self.classes['Component']]
                range = [self.classes['Component']]
            
            class produces(ObjectProperty):
                domain = [self.classes['EngineeringActivity']]
                range = [self.classes['EngineeringArtifact']]
            
            class usesTool(ObjectProperty):
                domain = [self.classes['EngineeringActivity']]
                range = [self.classes['EngineeringTool']]
            
            # Data properties
            class hasIdentifier(DataProperty, FunctionalProperty):
                range = [str]
                
            class hasDescription(DataProperty):
                range = [str]
                
            class hasPriority(DataProperty):
                domain = [self.classes['Requirement']]
                range = [int]
                
            class hasStatus(DataProperty):
                range = [str]  # "draft", "approved", "implemented", "verified"
                
            class hasVersion(DataProperty):
                range = [str]
                
            class createdDate(DataProperty):
                range = [datetime]
                
            class lastModified(DataProperty):
                range = [datetime]
    
    def save_ontology(self, filepath: str):
        """Save ontology to file"""
        self.onto.save(file=filepath, format="rdfxml")


class EngineeringDataModel(BaseModel):
    """Pydantic models for structured engineering data"""
    
    class Config:
        arbitrary_types_allowed = True
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: Optional[str] = None
    status: str = "draft"
    created_date: datetime = Field(default_factory=datetime.now)
    last_modified: datetime = Field(default_factory=datetime.now)


class RequirementModel(EngineeringDataModel):
    requirement_type: str  # "functional" or "non_functional"
    priority: int = Field(ge=1, le=5)
    acceptance_criteria: List[str] = []
    source: Optional[str] = None


class ComponentModel(EngineeringDataModel):
    component_type: str
    interfaces: List[str] = []
    implementing_requirements: List[str] = []


class TestCaseModel(EngineeringDataModel):
    test_type: str
    verifying_requirements: List[str] = []
    expected_result: str
    actual_result: Optional[str] = None
    test_status: str = "not_executed"


class SystemsEngineeringKnowledgeGraph:
    """
    Main knowledge graph implementation for systems engineering integration
    """
    
    def __init__(self, use_neo4j: bool = False, neo4j_uri: str = None):
        # Initialize RDF graph
        self.rdf_graph = Graph()
        self.se_namespace = Namespace("http://example.org/systems_engineering#")
        self.rdf_graph.bind("se", self.se_namespace)
        
        # Initialize ontology
        self.ontology = SystemsEngineeringOntology()
        
        # Optional Neo4j backend
        self.use_neo4j = use_neo4j and NEO4J_AVAILABLE
        if self.use_neo4j and neo4j_uri:
            self.neo4j_driver = GraphDatabase.driver(neo4j_uri)
        
        # NetworkX graph for analysis
        self.nx_graph = nx.DiGraph()
        
        # Data storage
        self.requirements: Dict[str, RequirementModel] = {}
        self.components: Dict[str, ComponentModel] = {}
        self.test_cases: Dict[str, TestCaseModel] = {}
    
    def add_requirement(self, requirement: RequirementModel) -> str:
        """Add requirement to knowledge graph"""
        self.requirements[requirement.id] = requirement
        
        # Add to RDF graph
        req_uri = URIRef(self.se_namespace + f"requirement_{requirement.id}")
        req_type = self.se_namespace.FunctionalRequirement if requirement.requirement_type == "functional" else self.se_namespace.NonFunctionalRequirement
        
        self.rdf_graph.add((req_uri, RDF.type, req_type))
        self.rdf_graph.add((req_uri, self.se_namespace.hasIdentifier, Literal(requirement.id)))
        self.rdf_graph.add((req_uri, self.se_namespace.hasDescription, Literal(requirement.description or "")))
        self.rdf_graph.add((req_uri, self.se_namespace.hasPriority, Literal(requirement.priority)))
        self.rdf_graph.add((req_uri, self.se_namespace.hasStatus, Literal(requirement.status)))
        
        # Add to NetworkX graph
        self.nx_graph.add_node(requirement.id, 
                              type="requirement", 
                              name=requirement.name,
                              priority=requirement.priority)
        
        # Add to Neo4j if available
        if self.use_neo4j:
            self._add_requirement_to_neo4j(requirement)
        
        return requirement.id
    
    def add_component(self, component: ComponentModel) -> str:
        """Add component to knowledge graph"""
        self.components[component.id] = component
        
        # Add to RDF graph
        comp_uri = URIRef(self.se_namespace + f"component_{component.id}")
        self.rdf_graph.add((comp_uri, RDF.type, self.se_namespace.Component))
        self.rdf_graph.add((comp_uri, self.se_namespace.hasIdentifier, Literal(component.id)))
        self.rdf_graph.add((comp_uri, self.se_namespace.hasDescription, Literal(component.description or "")))
        
        # Add implementation relationships
        for req_id in component.implementing_requirements:
            if req_id in self.requirements:
                req_uri = URIRef(self.se_namespace + f"requirement_{req_id}")
                self.rdf_graph.add((comp_uri, self.se_namespace.implements, req_uri))
                self.nx_graph.add_edge(component.id, req_id, relationship="implements")
        
        # Add to NetworkX graph
        self.nx_graph.add_node(component.id, 
                              type="component", 
                              name=component.name,
                              component_type=component.component_type)
        
        return component.id
    
    def add_test_case(self, test_case: TestCaseModel) -> str:
        """Add test case to knowledge graph"""
        self.test_cases[test_case.id] = test_case
        
        # Add to RDF graph
        test_uri = URIRef(self.se_namespace + f"test_{test_case.id}")
        self.rdf_graph.add((test_uri, RDF.type, self.se_namespace.TestCase))
        self.rdf_graph.add((test_uri, self.se_namespace.hasIdentifier, Literal(test_case.id)))
        self.rdf_graph.add((test_uri, self.se_namespace.hasDescription, Literal(test_case.description or "")))
        
        # Add verification relationships
        for req_id in test_case.verifying_requirements:
            if req_id in self.requirements:
                req_uri = URIRef(self.se_namespace + f"requirement_{req_id}")
                self.rdf_graph.add((test_uri, self.se_namespace.verifies, req_uri))
                self.nx_graph.add_edge(test_case.id, req_id, relationship="verifies")
        
        # Add to NetworkX graph
        self.nx_graph.add_node(test_case.id, 
                              type="test_case", 
                              name=test_case.name,
                              test_status=test_case.test_status)
        
        return test_case.id
    
    def query_traceability(self, artifact_id: str) -> Dict[str, List[str]]:
        """Query traceability relationships for an artifact"""
        query = f"""
        PREFIX se: <{self.se_namespace}>
        SELECT ?predicate ?object WHERE {{
            se:{artifact_id} ?predicate ?object .
        }}
        UNION {{
            ?subject ?predicate se:{artifact_id} .
            BIND(?subject as ?object)
        }}
        """
        
        results = self.rdf_graph.query(query)
        traceability = {"implements": [], "verifies": [], "implemented_by": [], "verified_by": []}
        
        for row in results:
            predicate = str(row.predicate).split("#")[-1]
            object_id = str(row.object).split("_")[-1] if "_" in str(row.object) else str(row.object)
            
            if predicate == "implements":
                traceability["implements"].append(object_id)
            elif predicate == "verifies":
                traceability["verifies"].append(object_id)
        
        return traceability
    
    def find_orphaned_requirements(self) -> List[str]:
        """Find requirements not implemented by any component"""
        query = f"""
        PREFIX se: <{self.se_namespace}>
        SELECT ?req WHERE {{
            ?req a se:Requirement .
            FILTER NOT EXISTS {{
                ?comp se:implements ?req .
            }}
        }}
        """
        
        results = self.rdf_graph.query(query)
        orphaned = []
        for row in results:
            req_id = str(row.req).split("_")[-1]
            orphaned.append(req_id)
        
        return orphaned
    
    def find_untested_requirements(self) -> List[str]:
        """Find requirements not verified by any test case"""
        query = f"""
        PREFIX se: <{self.se_namespace}>
        PREFIX rdf: <{RDF}>
        SELECT ?req WHERE {{
            ?req rdf:type ?reqType .
            FILTER(?reqType = se:FunctionalRequirement || ?reqType = se:NonFunctionalRequirement) .
            FILTER NOT EXISTS {{
                ?test se:verifies ?req .
            }}
        }}
        """
        
        results = self.rdf_graph.query(query)
        untested = []
        for row in results:
            req_uri = str(row.req)
            if "#" in req_uri:
                req_id = req_uri.split("#")[-1]
            else:
                req_id = req_uri.split("/")[-1]
                
            # Extract just the ID part
            if "_" in req_id:
                req_id = req_id.split("_")[-1]
                
            untested.append(req_id)
        
        return untested
    
    def generate_impact_analysis(self, changed_artifact_id: str) -> Dict[str, Any]:
        """Analyze impact of changes to an artifact"""
        impacted = {"direct": [], "indirect": []}
        
        # Find directly connected artifacts
        if changed_artifact_id in self.nx_graph:
            direct_neighbors = list(self.nx_graph.neighbors(changed_artifact_id))
            impacted["direct"] = direct_neighbors
            
            # Find second-degree impacts
            for neighbor in direct_neighbors:
                indirect_neighbors = list(self.nx_graph.neighbors(neighbor))
                for indirect in indirect_neighbors:
                    if indirect != changed_artifact_id and indirect not in impacted["direct"]:
                        impacted["indirect"].append(indirect)
        
        return impacted
    
    def visualize_knowledge_graph(self, output_file: str = "kg_visualization.png"):
        """Create visualization of the knowledge graph"""
        plt.figure(figsize=(12, 8))
        
        # Define node colors based on type
        color_map = {
            "requirement": "lightblue",
            "component": "lightgreen", 
            "test_case": "lightcoral"
        }
        
        node_colors = [color_map.get(self.nx_graph.nodes[node].get("type", ""), "gray") 
                      for node in self.nx_graph.nodes()]
        
        # Create layout
        pos = nx.spring_layout(self.nx_graph, k=1, iterations=50)
        
        # Draw the graph
        nx.draw(self.nx_graph, pos, 
               node_color=node_colors, 
               with_labels=True, 
               node_size=1000,
               font_size=8,
               font_weight="bold",
               arrows=True,
               edge_color="gray")
        
        plt.title("Systems Engineering Knowledge Graph")
        plt.axis("off")
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches="tight")
        plt.close()
        
        print(f"Knowledge graph visualization saved to {output_file}")
    
    def export_to_json_ld(self) -> str:
        """Export knowledge graph as JSON-LD"""
        return self.rdf_graph.serialize(format="json-ld")
    
    def save_to_file(self, filepath: str, format: str = "turtle"):
        """Save RDF graph to file"""
        self.rdf_graph.serialize(destination=filepath, format=format)
    
    def _add_requirement_to_neo4j(self, requirement: RequirementModel):
        """Add requirement to Neo4j database"""
        if not self.use_neo4j:
            return
            
        with self.neo4j_driver.session() as session:
            session.run(
                "CREATE (r:Requirement {id: $id, name: $name, description: $description, "
                "priority: $priority, status: $status, type: $req_type})",
                id=requirement.id,
                name=requirement.name,
                description=requirement.description,
                priority=requirement.priority,
                status=requirement.status,
                req_type=requirement.requirement_type
            )


class ToolIntegrationSimulator:
    """
    Simulate integration with various engineering tools
    """
    
    def __init__(self, knowledge_graph: SystemsEngineeringKnowledgeGraph):
        self.kg = knowledge_graph
    
    def simulate_requirements_tool_import(self, requirements_data: List[Dict[str, Any]]):
        """Simulate importing requirements from a requirements management tool"""
        print("Simulating requirements tool integration...")
        
        for req_data in requirements_data:
            requirement = RequirementModel(
                name=req_data["name"],
                description=req_data.get("description", ""),
                requirement_type=req_data.get("type", "functional"),
                priority=req_data.get("priority", 3),
                source="Requirements Management Tool"
            )
            req_id = self.kg.add_requirement(requirement)
            print(f"Imported requirement: {req_id} - {requirement.name}")
    
    def simulate_cad_tool_integration(self, components_data: List[Dict[str, Any]]):
        """Simulate integration with CAD/design tools"""
        print("Simulating CAD tool integration...")
        
        for comp_data in components_data:
            component = ComponentModel(
                name=comp_data["name"],
                description=comp_data.get("description", ""),
                component_type=comp_data.get("type", "mechanical"),
                implementing_requirements=comp_data.get("requirements", [])
            )
            comp_id = self.kg.add_component(component)
            print(f"Imported component: {comp_id} - {component.name}")
    
    def simulate_test_tool_integration(self, test_data: List[Dict[str, Any]]):
        """Simulate integration with testing tools"""
        print("Simulating test tool integration...")
        
        for test_info in test_data:
            test_case = TestCaseModel(
                name=test_info["name"],
                description=test_info.get("description", ""),
                test_type=test_info.get("type", "unit"),
                verifying_requirements=test_info.get("requirements", []),
                expected_result=test_info.get("expected", "Pass")
            )
            test_id = self.kg.add_test_case(test_case)
            print(f"Imported test case: {test_id} - {test_case.name}")


def demonstrate_systems_engineering_kg():
    """
    Demonstrate the complete systems engineering knowledge graph implementation
    """
    print("=== Systems Engineering Knowledge Graph Demo ===\n")
    
    # Initialize knowledge graph
    kg = SystemsEngineeringKnowledgeGraph()
    
    # Initialize tool integration simulator
    simulator = ToolIntegrationSimulator(kg)
    
    # Sample data for demonstration
    sample_requirements = [
        {
            "name": "User Authentication",
            "description": "System shall authenticate users using multi-factor authentication",
            "type": "functional",
            "priority": 1
        },
        {
            "name": "Response Time",
            "description": "System response time shall not exceed 2 seconds",
            "type": "non_functional", 
            "priority": 2
        },
        {
            "name": "Data Encryption",
            "description": "All data shall be encrypted at rest and in transit",
            "type": "functional",
            "priority": 1
        }
    ]
    
    sample_components = [
        {
            "name": "Authentication Service",
            "description": "Service handling user authentication",
            "type": "software",
            "requirements": []  # Will be populated after requirements are added
        },
        {
            "name": "Database Controller", 
            "description": "Database access and management component",
            "type": "software",
            "requirements": []
        }
    ]
    
    sample_tests = [
        {
            "name": "Authentication Test Suite",
            "description": "Comprehensive authentication testing",
            "type": "integration",
            "requirements": []  # Will be populated after requirements are added
        }
    ]
    
    # Step 1: Import requirements
    simulator.simulate_requirements_tool_import(sample_requirements)
    req_ids = list(kg.requirements.keys())
    
    # Step 2: Update component requirements and import
    sample_components[0]["requirements"] = [req_ids[0]]  # Auth service implements auth requirement
    sample_components[1]["requirements"] = [req_ids[2]]  # DB controller implements encryption requirement
    simulator.simulate_cad_tool_integration(sample_components)
    
    # Step 3: Update test requirements and import
    sample_tests[0]["requirements"] = [req_ids[0], req_ids[1]]  # Test verifies auth and response time
    simulator.simulate_test_tool_integration(sample_tests)
    
    print(f"\n=== Knowledge Graph Analysis ===")
    print(f"Total requirements: {len(kg.requirements)}")
    print(f"Total components: {len(kg.components)}")
    print(f"Total test cases: {len(kg.test_cases)}")
    
    # Step 7: Export and save
    print("\n=== Export and Persistence ===")
    kg.save_to_file("systems_engineering_kg.ttl", format="turtle")
    print("Knowledge graph saved to systems_engineering_kg.ttl")
    
    json_ld = kg.export_to_json_ld()
    with open("systems_engineering_kg.jsonld", "w") as f:
        f.write(json_ld)
    print("Knowledge graph exported to JSON-LD format")
    
    # Step 8: Visualize
    kg.visualize_knowledge_graph("systems_engineering_kg.png")
    
    # Save ontology
    kg.ontology.save_ontology("systems_engineering_ontology.owl")
    print("Ontology saved to systems_engineering_ontology.owl")
    # Step 4: Demonstrate querying capabilities
    print("\n=== Traceability Analysis ===")
    for req_id in list(kg.requirements.keys())[:2]:  # Analyze first 2 requirements
        traceability = kg.query_traceability(f"requirement_{req_id}")
        print(f"Requirement {req_id}: {traceability}")
    
    # Step 5: Find gaps
    print("\n=== Gap Analysis ===")
    orphaned = kg.find_orphaned_requirements()
    untested = kg.find_untested_requirements()
    print(f"Orphaned requirements (not implemented): {orphaned}")
    print(f"Untested requirements: {untested}")
    
    # Step 6: Impact analysis
    print("\n=== Impact Analysis ===")
    if req_ids:
        impact = kg.generate_impact_analysis(req_ids[0])
        print(f"Impact of changing requirement {req_ids[0]}: {impact}")
    
    print("\n=== Demo Complete ===")
    print("Check the generated files for detailed outputs.")


if __name__ == "__main__":
    demonstrate_systems_engineering_kg()