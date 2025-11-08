import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.cluster import DBSCAN

class AnomalyDetector:
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

    def detect(self, events):
        messages = [e["message"] for e in events]
        embeddings = self.model.encode(messages)

        clustering = DBSCAN(eps=2.0, min_samples=5).fit(embeddings)
        labels = clustering.labels_

        anomalies = [events[i] for i, label in enumerate(labels) if label == -1]
        return anomalies
