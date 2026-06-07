"""Neo4j graph database utilities."""

from typing import Any, Dict, List, Optional

from neo4j import GraphDatabase
from rich.console import Console

from src.config import settings

console = Console()


class Neo4jGraphDB:
    """Neo4j graph database manager."""

    def __init__(
        self,
        uri: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ):
        """Initialize Neo4j connection.

        Args:
            uri: Neo4j database URI
            username: Neo4j username
            password: Neo4j password
        """
        self.uri = uri or settings.neo4j_uri
        self.username = username or settings.neo4j_username
        self.password = password or settings.neo4j_password

        self.driver = None
        self._connect()

    def _connect(self):
        """Establish connection to Neo4j."""
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.username, self.password)
            )
            # Test connection
            self.driver.verify_connectivity()
            console.print("[green]✓ Connected to Neo4j[/green]")
        except Exception as e:
            console.print(f"[red]✗ Failed to connect to Neo4j: {e}[/red]")
            raise

    def close(self):
        """Close the database connection."""
        if self.driver:
            self.driver.close()
            console.print("[yellow]Neo4j connection closed[/yellow]")

    def clear_database(self):
        """Clear all nodes and relationships from the database."""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            console.print("[yellow]Database cleared[/yellow]")

    def create_entity(self, entity_type: str, properties: Dict[str, Any]) -> str:
        """Create an entity node in the graph.

        Args:
            entity_type: Type/label of the entity
            properties: Properties of the entity

        Returns:
            ID of the created entity
        """
        with self.driver.session() as session:
            query = f"""
            MERGE (e:{entity_type} {{name: $name}})
            SET e += $properties
            RETURN elementId(e) as id
            """
            result = session.run(
                query,
                name=properties.get("name", ""),
                properties=properties
            )
            record = result.single()
            return record["id"] if record else None

    def create_relationship(
        self,
        from_entity: str,
        to_entity: str,
        relationship_type: str,
        properties: Optional[Dict[str, Any]] = None,
    ):
        """Create a relationship between two entities.

        Args:
            from_entity: Name of the source entity
            to_entity: Name of the target entity
            relationship_type: Type of relationship
            properties: Optional properties for the relationship
        """
        properties = properties or {}

        with self.driver.session() as session:
            query = """
            MATCH (a {name: $from_entity})
            MATCH (b {name: $to_entity})
            MERGE (a)-[r:%s]->(b)
            SET r += $properties
            """ % relationship_type

            session.run(
                query,
                from_entity=from_entity,
                to_entity=to_entity,
                properties=properties
            )

    def add_document_chunk(
        self,
        chunk_text: str,
        chunk_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Add a document chunk to the graph.

        Args:
            chunk_text: Text content of the chunk
            chunk_id: Unique identifier for the chunk
            metadata: Optional metadata
        """
        metadata = metadata or {}
        properties = {
            "chunk_id": chunk_id,
            "text": chunk_text,
            **metadata
        }

        with self.driver.session() as session:
            query = """
            MERGE (d:DocumentChunk {chunk_id: $chunk_id})
            SET d += $properties
            RETURN elementId(d) as id
            """
            session.run(query, chunk_id=chunk_id, properties=properties)

    def link_entity_to_chunk(self, entity_name: str, chunk_id: str):
        """Link an entity to a document chunk.

        Args:
            entity_name: Name of the entity
            chunk_id: ID of the document chunk
        """
        with self.driver.session() as session:
            query = """
            MATCH (e {name: $entity_name})
            MATCH (d:DocumentChunk {chunk_id: $chunk_id})
            MERGE (e)-[:MENTIONED_IN]->(d)
            """
            session.run(query, entity_name=entity_name, chunk_id=chunk_id)

    def get_neighbors(
        self,
        entity_name: str,
        max_hops: int = 2,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get neighboring entities and relationships.

        Args:
            entity_name: Name of the entity
            max_hops: Maximum number of hops
            limit: Maximum number of results

        Returns:
            List of neighboring nodes and relationships
        """
        with self.driver.session() as session:
            query = """
            MATCH path = (e {name: $entity_name})-[*1..%d]-(neighbor)
            RETURN DISTINCT neighbor, relationships(path) as rels
            LIMIT $limit
            """ % max_hops

            result = session.run(query, entity_name=entity_name, limit=limit)
            neighbors = []
            for record in result:
                neighbors.append({
                    "node": dict(record["neighbor"]),
                    "relationships": [dict(rel) for rel in record["rels"]]
                })
            return neighbors

    def get_entity_context(self, entity_name: str) -> Dict[str, Any]:
        """Get full context for an entity including neighbors and related chunks.

        Args:
            entity_name: Name of the entity

        Returns:
            Dictionary with entity context
        """
        with self.driver.session() as session:
            query = """
            MATCH (e {name: $entity_name})
            OPTIONAL MATCH (e)-[r]->(neighbor)
            OPTIONAL MATCH (e)-[:MENTIONED_IN]->(chunk:DocumentChunk)
            RETURN e,
                   collect(DISTINCT {type: type(r), target: neighbor.name, properties: properties(r)}) as relationships,
                   collect(DISTINCT chunk.text) as chunks
            """
            result = session.run(query, entity_name=entity_name)
            record = result.single()

            if not record:
                return {}

            return {
                "entity": dict(record["e"]),
                "relationships": record["relationships"],
                "chunks": record["chunks"]
            }

    def search_entities(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search for entities by name or properties.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching entities
        """
        with self.driver.session() as session:
            cypher_query = """
            MATCH (e)
            WHERE e.name CONTAINS $query OR e.description CONTAINS $query
            RETURN e, labels(e) as labels
            LIMIT $limit
            """
            result = session.run(cypher_query, query=query, limit=limit)
            entities = []
            for record in result:
                entities.append({
                    "properties": dict(record["e"]),
                    "labels": record["labels"]
                })
            return entities

    def get_graph_stats(self) -> Dict[str, int]:
        """Get statistics about the graph.

        Returns:
            Dictionary with node and relationship counts
        """
        with self.driver.session() as session:
            # Count nodes by label
            node_result = session.run("MATCH (n) RETURN labels(n) as labels, count(n) as count")
            nodes = {}
            for record in node_result:
                label = record["labels"][0] if record["labels"] else "Unlabeled"
                nodes[label] = record["count"]

            # Count relationships by type
            rel_result = session.run("MATCH ()-[r]->() RETURN type(r) as type, count(r) as count")
            relationships = {}
            for record in rel_result:
                relationships[record["type"]] = record["count"]

            return {
                "nodes": nodes,
                "relationships": relationships,
                "total_nodes": sum(nodes.values()),
                "total_relationships": sum(relationships.values())
            }

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
