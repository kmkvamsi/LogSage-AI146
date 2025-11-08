import re

class LogParser:
    def parse_line(self, line):
        # Try to capture timestamp, level, message
        match = re.match(r"^(\S+\s+\S+)\s+(\w+)\s*[:\-]\s*(.*)$", line)
        if match:
            ts, level, message = match.groups()
            return {"ts_raw": ts, "level": level, "message": message}
        else:
            return {"ts_raw": "Unknown", "level": "INFO", "message": line.strip()}

    def parse_files(self, log_files):
        events = []
        for file in log_files:
            with open(file, "r", errors="ignore") as f:
                for line in f:
                    if line.strip():
                        events.append(self.parse_line(line))
        return events
