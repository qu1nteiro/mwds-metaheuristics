import random
import csv
import pickle
import os
import glob
from typing import List, Dict, Set, Tuple


# ==========================================
# Data Structure (The In-Memory "Object")
# ==========================================
class Graph:
    """
    My unified representation of a graph.
    I'm keeping it simple: Adjacency Lists and Weights.
    """

    def __init__(self, num_vertices: int, name: str = "Unknown"):
        self.name: str = name
        self.n: int = num_vertices
        self.m: int = 0

        # Adjacency List: adj[0] holds the list of neighbors for vertex 0
        self.adj: List[List[int]] = [[] for _ in range(num_vertices)]

        # Vertex Weights: weights[0] is the cost/weight of vertex 0
        self.weights: List[int] = [0] * num_vertices

    def add_edge(self, u: int, v: int) -> None:
        """ I'm adding an undirected edge between u and v. """
        # I need to avoid duplicates and self-loops (u != v)
        if u != v and v not in self.adj[u]:
            self.adj[u].append(v)
            self.adj[v].append(u)
            self.m += 1

    def set_weights(self, seed: int, min_w: int = 1, max_w: int = 20) -> None:
        """
        I'm generating deterministic random weights here.
        Note: Since the original Project 1 data likely didn't have vertex weights,
        I'm creating them now so we have data to process later.
        """
        random.seed(seed)
        for i in range(self.n):
            self.weights[i] = random.randint(min_w, max_w)

    def get_stats(self) -> None:
        """ Just a quick summary to validate if the load worked. """
        print(f"--- Graph: {self.name} ---")
        print(f"Nodes (n): {self.n}")
        print(f"Edges (m): {self.m}")
        # Calculating real density
        max_edges = self.n * (self.n - 1) / 2
        dens = self.m / max_edges if max_edges > 0 else 0
        print(f"Density: {dens:.4f}")
        print("---------------------------")

    def save_to_bin(self, folder_path: str):
        """ I'm pickling the current Graph object state to a binary file for fast loading later. """
        filename = f"{self.name}.bin"
        full_path = os.path.join(folder_path, filename)

        with open(full_path, 'wb') as f:
            pickle.dump(self, f)
        print(f"[IO] Graph saved to: {full_path}")


# ==========================================
# The Universal Loader
# ==========================================
class GraphLoader:
    SEED: int = 113816

    @staticmethod
    def _map_indices(raw_ids: Set[str]) -> Dict[str, int]:
        """
        I need this to map original string/int IDs (like 'Player10' or '294')
        to a clean 0..n-1 integer range for my arrays.
        """
        sorted_ids = sorted(list(raw_ids))
        return {raw_id: i for i, raw_id in enumerate(sorted_ids)}

    @staticmethod
    def load_facebook_edges(filepath: str) -> Graph:
        """ Parsing the .txt/.edges format: 'node1 node2' """
        raw_edges = []
        unique_nodes = set()

        with open(filepath, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 2:
                    u, v = parts[0], parts[1]
                    raw_edges.append((u, v))
                    unique_nodes.add(u)
                    unique_nodes.add(v)

        # Mapping raw IDs to 0..n
        node_map = GraphLoader._map_indices(unique_nodes)
        g = Graph(len(unique_nodes), "Facebook_Ego")

        for u_raw, v_raw in raw_edges:
            g.add_edge(node_map[u_raw], node_map[v_raw])

        g.set_weights(GraphLoader.SEED)
        return g

    @staticmethod
    def load_twitch_csv(filepath: str) -> Graph:
        """ Parsing 'large_twitch_edges.csv' """
        raw_edges = []
        unique_nodes = set()

        with open(filepath, 'r') as f:
            reader = csv.reader(f)
            next(reader, None)  # I'm skipping the header
            for row in reader:
                if len(row) >= 2:
                    u, v = row[0], row[1]
                    raw_edges.append((u, v))
                    unique_nodes.add(u)
                    unique_nodes.add(v)

        node_map = GraphLoader._map_indices(unique_nodes)
        g = Graph(len(unique_nodes), "Twitch_Gamers")

        for u_raw, v_raw in raw_edges:
            g.add_edge(node_map[u_raw], node_map[v_raw])

        g.set_weights(GraphLoader.SEED)
        return g

    @staticmethod
    def load_gml(filepath: str, custom_name: str = None) -> Graph:
        """
        Generic GML Parser (Works for Football and Micro graphs).
        I'm reading blocks like 'node [ id X ]' and 'edge [ source A target B ]'.
        """
        raw_edges = []
        raw_nodes = set()

        # Use the filename as the graph name if one isn't provided
        graph_name = custom_name if custom_name else os.path.basename(filepath)

        with open(filepath, 'r') as f:
            # I'm doing a "quick & dirty" tokenization here.
            # Replacing brackets with spaces lets me split by whitespace easily.
            content = f.read().replace('[', ' [ ').replace(']', ' ] ').split()

        i = 0
        while i < len(content):
            token = content[i]

            # Detect Nodes
            if token == 'node':
                # Fast forward until I find the 'id' inside the block
                while i < len(content) and content[i] != ']':
                    if content[i] == 'id':
                        raw_nodes.add(content[i + 1])
                    i += 1

            # Detect Edges
            elif token == 'edge':
                src = None
                tgt = None
                while i < len(content) and content[i] != ']':
                    if content[i] == 'source':
                        src = content[i + 1]
                    if content[i] == 'target':
                        tgt = content[i + 1]
                    i += 1
                if src is not None and tgt is not None:
                    raw_edges.append((src, tgt))
                    # Adding to nodes set just in case the 'node' block was missing
                    raw_nodes.add(src)
                    raw_nodes.add(tgt)

            i += 1

        # Build the Graph object
        node_map = GraphLoader._map_indices(raw_nodes)
        g = Graph(len(raw_nodes), graph_name)

        for u_raw, v_raw in raw_edges:
            g.add_edge(node_map[u_raw], node_map[v_raw])

        g.set_weights(GraphLoader.SEED)
        return g

    @staticmethod
    def load_from_bin(filepath: str) -> Graph:
        """ Loads a pre-processed Graph object from a binary file. """
        with open(filepath, 'rb') as f:
            g = pickle.load(f)
        print(f"[IO] Loaded {g.name} (n={g.n}, m={g.m}) from disk.")
        return g


# ==========================================
# Phase 1.5: Compiler (Main) - FINAL PATH FIX
# ==========================================
if __name__ == "__main__":

    # 1. SETUP RELATIVE/ABSOLUTE PATHS
    # I am currently in .../Project2/src
    # I want to go to .../Project2/data

    BASE_DATA = "../data"
    BASE_RAW = os.path.join(BASE_DATA, "raw")

    # Specific folders INSIDE raw
    PATH_MICRO = os.path.join(BASE_RAW, "local_graphs")
    PATH_FACEBOOK = os.path.join(BASE_RAW, "facebook")
    PATH_FOOTBALL = os.path.join(BASE_RAW, "football")

    # Destination folder (next to raw, so I don't mix them up)
    PATH_PROCESSED = os.path.join(BASE_DATA, "processed")

    print(f"DEBUG: Working Directory: {os.getcwd()}")
    print(f"DEBUG: Raw Data Root: {os.path.abspath(BASE_RAW)}")

    # Create the processed folder if it doesn't exist
    os.makedirs(PATH_PROCESSED, exist_ok=True)

    print("\n>>> COMPILING GRAPHS (RAW -> PROCESSED) <<<\n")

    # ---------------------------------------------------------
    # 1. COMPILE MICRO (Folder: data/raw/local_graphs)
    # ---------------------------------------------------------
    if os.path.exists(PATH_MICRO):
        gml_files = glob.glob(os.path.join(PATH_MICRO, "*.gml"))

        if not gml_files:
            print(f"[WARNING] Folder '{PATH_MICRO}' exists but contains no .gml files!")

        for fpath in sorted(gml_files):
            try:
                micro = GraphLoader.load_gml(fpath)
                micro.save_to_bin(PATH_PROCESSED)
            except Exception as e:
                print(f"[ERROR] {os.path.basename(fpath)}: {e}")
    else:
        print(f"[ERROR] Folder not found: {os.path.abspath(PATH_MICRO)}")

    # ---------------------------------------------------------
    # 2. COMPILE FOOTBALL (Folder: data/raw/football)
    # ---------------------------------------------------------
    if os.path.exists(PATH_FOOTBALL):
        football_files = glob.glob(os.path.join(PATH_FOOTBALL, "*.gml"))
        if football_files:
            # I'll assume the first GML I find is the right one
            fpath = football_files[0]
            try:
                # Extra: I'll use the filename as the graph name
                name = os.path.splitext(os.path.basename(fpath))[0]
                fb = GraphLoader.load_gml(fpath, name)
                fb.save_to_bin(PATH_PROCESSED)
            except Exception as e:
                print(f"[ERROR] Football logic: {e}")
        else:
            print(f"[ERROR] No .gml found inside {PATH_FOOTBALL}")
    else:
        print(f"[ERROR] Folder not found: {os.path.abspath(PATH_FOOTBALL)}")

    # ---------------------------------------------------------
    # 3. COMPILE FACEBOOK (Folder: data/raw/facebook)
    # ---------------------------------------------------------
    target_fb = os.path.join(PATH_FACEBOOK, "facebook_combined.txt")

    if os.path.exists(target_fb):
        try:
            face = GraphLoader.load_facebook_edges(target_fb)
            face.save_to_bin(PATH_PROCESSED)
        except Exception as e:
            print(f"[ERROR] Facebook logic: {e}")
    else:
        print(f"[ERROR] File 'facebook_combined.txt' not found at: {os.path.abspath(PATH_FACEBOOK)}")

    # 4. TWITCH
    # (Commented out to keep the terminal clean, but I can uncomment to test)
    # try:
    #     path = os.path.join("/home/user/path/to/Project2/data/twitch_gamers/large_twitch_edges.csv")
    #     if os.path.exists(path):
    #         twitch = GraphLoader.load_twitch_csv(path)
    #         twitch.get_stats()
    # except Exception as e:
    #     print(f"Twitch Error: {e}")    #     print(f"Erro no Twitch: {e}")