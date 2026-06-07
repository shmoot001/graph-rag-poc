"""Knowledge graph visualization."""

from pathlib import Path
from typing import Dict, List, Optional

import networkx as nx
from pyvis.network import Network
from rich.console import Console

from src.config import settings
from src.graph_db import Neo4jGraphDB

console = Console()


class GraphVisualizer:
    """Visualize knowledge graph."""

    def __init__(self, graph_db: Optional[Neo4jGraphDB] = None):
        """Initialize graph visualizer.

        Args:
            graph_db: Neo4j graph database instance
        """
        self.graph_db = graph_db or Neo4jGraphDB()

    def _get_graph_data(self, limit: int = 100) -> Dict[str, List]:
        """Retrieve graph data from Neo4j.

        Args:
            limit: Maximum number of nodes to retrieve

        Returns:
            Dictionary with nodes and edges
        """
        with self.graph_db.driver.session() as session:
            # Get nodes
            node_query = """
            MATCH (n)
            WHERE NOT n:DocumentChunk
            RETURN elementId(n) as id, labels(n) as labels, properties(n) as properties
            LIMIT $limit
            """
            node_result = session.run(node_query, limit=limit)

            nodes = []
            for record in node_result:
                nodes.append({
                    "id": record["id"],
                    "labels": record["labels"],
                    "properties": dict(record["properties"])
                })

            # Get relationships
            rel_query = """
            MATCH (a)-[r]->(b)
            WHERE NOT a:DocumentChunk AND NOT b:DocumentChunk
            RETURN elementId(a) as source, elementId(b) as target,
                   type(r) as type, properties(r) as properties
            LIMIT $limit
            """
            rel_result = session.run(rel_query, limit=limit)

            edges = []
            for record in rel_result:
                edges.append({
                    "source": record["source"],
                    "target": record["target"],
                    "type": record["type"],
                    "properties": dict(record["properties"])
                })

            return {"nodes": nodes, "edges": edges}

    def visualize_interactive(
        self,
        output_path: Optional[Path] = None,
        limit: int = 100,
        height: str = "750px",
        width: str = "100%",
    ) -> Path:
        """Create interactive HTML visualization.

        Args:
            output_path: Output HTML file path
            limit: Maximum number of nodes
            height: Visualization height
            width: Visualization width

        Returns:
            Path to the generated HTML file
        """
        if output_path is None:
            output_path = settings.project_root / "graph_visualization.html"

        console.print(f"[cyan]Generating interactive visualization...[/cyan]")

        # Get graph data
        data = self._get_graph_data(limit)
        console.print(f"[yellow]Retrieved {len(data['nodes'])} nodes and {len(data['edges'])} edges[/yellow]")

        # Create pyvis network
        net = Network(
            height=height,
            width=width,
            bgcolor="#ffffff",
            font_color="#000000",
            notebook=False,
        )

        # Configure physics
        net.barnes_hut(
            gravity=-80000,
            central_gravity=0.3,
            spring_length=250,
            spring_strength=0.001,
            damping=0.09,
        )

        # Color map for different node types
        color_map = {
            "PERSON": "#FF6B6B",
            "ORGANIZATION": "#4ECDC4",
            "CONCEPT": "#45B7D1",
            "LOCATION": "#96CEB4",
            "EVENT": "#FFEAA7",
            "ENTITY": "#DDA15E",
        }

        # Add nodes
        for node in data["nodes"]:
            node_id = node["id"]
            labels = node["labels"]
            props = node["properties"]

            # Get node label (name or first property)
            label = props.get("name", props.get("title", node_id))

            # Determine color based on node type
            node_type = labels[0] if labels else "ENTITY"
            color = color_map.get(node_type, "#95A5A6")

            # Create hover title with properties
            title_parts = [f"<b>{label}</b>", f"Type: {node_type}"]
            if "description" in props:
                title_parts.append(f"Description: {props['description']}")
            title = "<br>".join(title_parts)

            net.add_node(
                node_id,
                label=label,
                title=title,
                color=color,
                size=20,
            )

        # Add edges
        for edge in data["edges"]:
            edge_type = edge["type"]
            edge_props = edge.get("properties", {})

            # Create edge title
            edge_title = edge_type
            if "description" in edge_props:
                edge_title += f": {edge_props['description']}"

            net.add_edge(
                edge["source"],
                edge["target"],
                title=edge_title,
                label=edge_type,
                arrows="to",
            )

        # Save visualization
        net.save_graph(str(output_path))
        console.print(f"[green]✓ Visualization saved to: {output_path}[/green]")

        return output_path

    def visualize_entity_subgraph(
        self,
        entity_name: str,
        output_path: Optional[Path] = None,
        max_hops: int = 2,
    ) -> Path:
        """Visualize subgraph around a specific entity.

        Args:
            entity_name: Name of the central entity
            output_path: Output HTML file path
            max_hops: Maximum hops from the entity

        Returns:
            Path to the generated HTML file
        """
        if output_path is None:
            output_path = settings.project_root / f"graph_{entity_name.replace(' ', '_')}.html"

        console.print(f"[cyan]Generating subgraph for entity: {entity_name}[/cyan]")

        # Get subgraph data
        with self.graph_db.driver.session() as session:
            query = """
            MATCH path = (e {name: $entity_name})-[*1..%d]-(neighbor)
            WHERE NOT neighbor:DocumentChunk
            WITH DISTINCT neighbor, relationships(path) as rels
            UNWIND rels as r
            RETURN DISTINCT
                   elementId(startNode(r)) as source_id,
                   labels(startNode(r)) as source_labels,
                   properties(startNode(r)) as source_props,
                   elementId(endNode(r)) as target_id,
                   labels(endNode(r)) as target_labels,
                   properties(endNode(r)) as target_props,
                   type(r) as rel_type,
                   properties(r) as rel_props
            """ % max_hops

            result = session.run(query, entity_name=entity_name)

            # Create pyvis network
            net = Network(height="750px", width="100%", bgcolor="#ffffff", font_color="#000000")
            net.barnes_hut()

            color_map = {
                "PERSON": "#FF6B6B",
                "ORGANIZATION": "#4ECDC4",
                "CONCEPT": "#45B7D1",
                "LOCATION": "#96CEB4",
                "EVENT": "#FFEAA7",
                "ENTITY": "#DDA15E",
            }

            nodes_added = set()

            for record in result:
                # Add source node
                if record["source_id"] not in nodes_added:
                    source_label = record["source_props"].get("name", record["source_id"])
                    source_type = record["source_labels"][0] if record["source_labels"] else "ENTITY"
                    source_color = color_map.get(source_type, "#95A5A6")

                    # Highlight central entity
                    if source_label == entity_name:
                        source_color = "#E74C3C"
                        size = 30
                    else:
                        size = 20

                    net.add_node(
                        record["source_id"],
                        label=source_label,
                        title=f"{source_type}: {source_label}",
                        color=source_color,
                        size=size,
                    )
                    nodes_added.add(record["source_id"])

                # Add target node
                if record["target_id"] not in nodes_added:
                    target_label = record["target_props"].get("name", record["target_id"])
                    target_type = record["target_labels"][0] if record["target_labels"] else "ENTITY"
                    target_color = color_map.get(target_type, "#95A5A6")

                    # Highlight central entity
                    if target_label == entity_name:
                        target_color = "#E74C3C"
                        size = 30
                    else:
                        size = 20

                    net.add_node(
                        record["target_id"],
                        label=target_label,
                        title=f"{target_type}: {target_label}",
                        color=target_color,
                        size=size,
                    )
                    nodes_added.add(record["target_id"])

                # Add edge
                net.add_edge(
                    record["source_id"],
                    record["target_id"],
                    title=record["rel_type"],
                    label=record["rel_type"],
                    arrows="to",
                )

        net.save_graph(str(output_path))
        console.print(f"[green]✓ Subgraph visualization saved to: {output_path}[/green]")

        return output_path

    def get_statistics_report(self) -> str:
        """Generate a text report of graph statistics.

        Returns:
            Formatted statistics report
        """
        stats = self.graph_db.get_graph_stats()

        lines = [
            "\n" + "="*50,
            "Knowledge Graph Statistics",
            "="*50,
            "",
            "Nodes by Type:",
        ]

        for label, count in sorted(stats["nodes"].items()):
            lines.append(f"  • {label}: {count}")

        lines.extend([
            "",
            "Relationships by Type:",
        ])

        for rel_type, count in sorted(stats["relationships"].items()):
            lines.append(f"  • {rel_type}: {count}")

        lines.extend([
            "",
            f"Total Nodes: {stats['total_nodes']}",
            f"Total Relationships: {stats['total_relationships']}",
            "="*50,
        ])

        return "\n".join(lines)
