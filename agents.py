import google.generativeai as genai
import matplotlib
matplotlib.use('Agg')  # Prevents GUI issues on macOS or servers
import matplotlib.pyplot as plt


class LogInterpreter:
    def parse_log(self, lines):
        events = []
        for line in lines:
            try:
                parts = line.split(",", 1)
                ts = parts[0].strip()
                rest = parts[1].split(":", 1)
                level = rest[0].strip()
                message = rest[1].strip()
                events.append({
                    "ts_raw": ts,
                    "level": level,
                    "message": message
                })
            except Exception:
                continue
        return events


class InsightAnalyzer:
    def detect_anomalies(self, events):
        errors = [e for e in events if "ERROR" in e["level"].upper()]
        warnings = [e for e in events if "WARNING" in e["level"].upper()]
        return errors, warnings


class RootCauseAnalyst:
    def explain(self, events, api_key):
        if not api_key:
            return "Error: Missing API key for Gemini analysis."

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("models/gemini-2.0-pro")  # safest available name
        logs = [f'{e["ts_raw"]}, {e["level"]}: {e["message"]}' for e in events]
        prompt = "Perform a root cause analysis and summarize these logs:\n" + "\n".join(logs)

        try:
            response = model.generate_content([prompt])
            return response.text if hasattr(response, "text") else "No explanation generated."
        except Exception as e:
            return f"Gemini API error: {e}"


class TimelineBuilder:
    def build_timeline(self, events):
        try:
            return sorted(events, key=lambda e: e["ts_raw"])
        except Exception:
            return events


def plot_event_trend(events):
    timestamps = [e["ts_raw"] for e in events]
    if timestamps:
        plt.figure(figsize=(8, 4))
        plt.bar(timestamps, [1] * len(events))
        plt.xlabel("Timestamp (raw)")
        plt.ylabel("Event Count")
        plt.title("Event Frequency Over Time")
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig("static/event_trend.png")
        plt.close()


class LoggingAdvisor:
    def advice(self):
        return [
            "✅ Include consistent ISO timestamps in each log entry.",
            "✅ Use structured logging (e.g., JSON) for easier parsing.",
            "✅ Maintain consistent levels: DEBUG → INFO → WARNING → ERROR → CRITICAL.",
            "✅ Add context like user_id, request_id, or trace_id for observability.",
            "✅ Rotate and archive old logs regularly to prevent clutter."
        ]
