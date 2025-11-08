# backend/ml_cluster.py
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sentence_transformers import SentenceTransformer
import numpy as np
import os

def cluster_log_messages(events, save_path="static/cluster_chart.png", n_clusters=4):
    """
    Cluster similar log messages using embeddings and KMeans.
    Returns: { cluster_label: [messages] }
    """
    if not events:
        return None

    # Extract messages
    messages = [e.get("message", "") for e in events if e.get("message")]
    if not messages:
        return None

    # Convert messages to embeddings using a lightweight transformer
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(messages)

    # Cluster embeddings
    n_clusters = min(n_clusters, len(messages))
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    labels = kmeans.fit_predict(embeddings)

    # Group messages by cluster
    clusters = {}
    for label, msg in zip(labels, messages):
        clusters.setdefault(label, []).append(msg)

    # Count cluster sizes
    cluster_counts = [len(v) for v in clusters.values()]
    labels = [f"Cluster {i+1}" for i in range(len(cluster_counts))]

    # Plot pie chart
    plt.figure(figsize=(6, 6))
    plt.pie(cluster_counts, labels=labels, autopct="%1.1f%%", startangle=140)
    plt.title("Log Pattern Clustering (K-Means)", fontsize=14, color="#d4af37")
    plt.tight_layout()

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    plt.savefig(save_path, transparent=True)
    plt.close()

    return clusters
