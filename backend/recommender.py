class Recommender:
    def suggest(self, events):
        tips = [
            "✅ Use structured JSON logging for consistent parsing.",
            "✅ Ensure all logs include timestamps in ISO format.",
            "✅ Add context identifiers like user_id or request_id.",
            "✅ Log warnings with clear cause to simplify anomaly tracing.",
        ]
        if not any("timestamp" in e["ts_raw"] for e in events):
            tips.append("⚠️ Missing timestamps in some entries — add for chronological clarity.")
        if not any("ERROR" in e["level"].upper() for e in events):
            tips.append("ℹ️ No explicit ERROR levels — ensure proper severity usage.")
        return tips
