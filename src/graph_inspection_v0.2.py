import networkx as nx
import matplotlib.pyplot as plt
import os
import sys
from typing import Optional

# I need to import my custom class so the pickle loader knows what a "Graph" object is
from graph_loader import GraphLoader, Graph


# ==========================================
# Conversion Module (Bridge Pattern)
# ==========================================
def convert_to_networkx(custom_graph: Graph) -> nx.Graph:
    """
    I'm converting our internal Adjacency List structure into a
    NetworkX object so I can use their awesome plotting tools.
    """
    G = nx.Graph()

    # 1. First, let's add the nodes and their metadata (Weights)
    for i in range(custom_graph.n):
        # I'm using the integer index (0, 1, 2...) as the ID
        weight_val = custom_graph.weights[i]
        G.add_node(i, weight=weight_val)

    # 2. Now, let's wire up the connections (Edges)
    # I'm iterating through my adjacency list.
    # Since this is an undirected graph, (u,v) and (v,u) both exist in data.
    # NetworkX handles duplicates, but I'll be efficient and only add them once.
    for u in range(custom_graph.n):
        for v in custom_graph.adj[u]:
            if u < v:  # Only adding the edge if u is smaller than v to avoid duplicates
                G.add_edge(u, v)

    return G


# ==========================================
# Visualization Module
# ==========================================
def inspect_graph(filename: str, processed_path: str):
    """
    This is where the magic happens: load the binary, convert it, and plot it.
    """
    full_path = os.path.join(processed_path, filename)

    print(f"--- Inspection Target: {filename} ---")

    # Just a sanity check to make sure the file actually exists
    if not os.path.exists(full_path):
        print(f"[ERROR] I can't find the file here: {full_path}")
        return

    # 1. Try to load the binary object (My custom Graph class)
    try:
        custom_g = GraphLoader.load_from_bin(full_path)
    except Exception as e:
        print(f"[ERROR] Yikes, failed to unpickle the file: {e}")
        return

    # 2. Translate it to NetworkX format
    print("Converting to NetworkX format...")
    G_nx = convert_to_networkx(custom_g)

    # 3. Let's crunch some basic numbers
    print(f"\n--- Statistics ---")
    print(f"Nodes: {G_nx.number_of_nodes()}")
    print(f"Edges: {G_nx.number_of_edges()}")

    # checking if everyone is invited to the party (connected) or if there are lonely groups
    if nx.is_connected(G_nx):
        print("Status: Connected")
    else:
        print(f"Status: Disconnected ({nx.number_connected_components(G_nx)} components)")

    # 4. Visual Setup (Adaptive)
    # If the graph is huge, I need to change the style, or my screen will just be a blob of ink.
    print("\n--- Generating Layout (Physics Simulation) ---")

    plt.figure(figsize=(12, 10))

    # I'm using the Spring layout because it usually looks the nicest (force-directed).
    # 'k' controls the optimal distance between nodes (higher k = nodes pushed further apart).
    pos = nx.spring_layout(G_nx, seed=42, k=0.15 if custom_g.n > 100 else 0.5)

    # Deciding how to style it based on size
    if custom_g.n < 100:
        # Micro Mode (Like the Football graph): I want to see details and text.
        labels = nx.get_node_attributes(G_nx, 'weight')
        node_size = 500
        font_size = 10
        with_labels = True
        node_color = 'lightblue'
        edge_color = 'gray'
    else:
        # Macro Mode (Like Facebook): No text, tiny dots.
        labels = None
        node_size = 30
        font_size = 0
        with_labels = False
        node_color = '#3b5998'  # Using Facebook blue just for fun :)
        edge_color = '#d3d3d3'  # Light gray so edges don't dominate
        print("[INFO] Large graph detected: I'm hiding labels to keep it clean.")

    # Time to draw!
    nx.draw(G_nx, pos,
            with_labels=with_labels,
            labels=labels,
            node_color=node_color,
            edge_color=edge_color,
            node_size=node_size,
            font_size=font_size,
            font_weight='bold',
            alpha=0.9)  # Slight transparency looks cool

    plt.title(f"Visual Inspection: {custom_g.name}\n(N={custom_g.n}, M={custom_g.m})")
    plt.axis('off')  # Removing X/Y axes because they don't mean anything in a spring layout

    print("--- Displaying Plot ---")
    plt.savefig("graph_image.png", dpi=300, bbox_inches="tight")
    plt.close()


# ==========================================
# Main
# ==========================================
if __name__ == "__main__":

    # Setting up where my data lives
    BASE_PATH = "../data/processed"

    # Let's see what files I have lying around in the folder
    if os.path.exists(BASE_PATH):
        print(f"Available files in {BASE_PATH}:")
        files = [f for f in os.listdir(BASE_PATH) if f.endswith('.bin')]
        for f in sorted(files):
            print(f" - {f}")
        print("-" * 30)

    # --- PICK THE FILE HERE ---
    # Examples: "Football.bin", "Facebook_Ego.bin", "graph_30_0.125.bin"

    TARGET_FILE = "Facebook_Ego.bin"  # <--- I'll change this when I want to inspect a different graph

    inspect_graph(TARGET_FILE, BASE_PATH)