# backend/utils.py
import os
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from collections import Counter, defaultdict
from datetime import datetime

def plot_event_timeline(events, save_path="static/event_trend.png"):
    if not events:
        return
    xs = list(range(len(events)))
    ys = [1]*len(events)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    plt.figure(figsize=(8,4))
    plt.plot(xs, ys, marker=".", linewidth=1)
    plt.title("Event Frequency Over Sequence")
    plt.xlabel("Event Index")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig(save_path)
    plt.close()

def compute_kpis(events):
    levels = [e.get("level","").upper() for e in events]
    msgs   = [e.get("message","") for e in events]
    total  = len(events)
    errors = sum("ERROR" in l for l in levels)
    warns  = sum("WARN" in l or "WARNING" in l for l in levels)

    # Most frequent error message (top 1)
    err_msgs = [m for l,m in zip(levels,msgs) if "ERROR" in l]
    top_issue = Counter(err_msgs).most_common(1)[0][0] if err_msgs else "—"

    # Peak minute
    fmt_candidates = [
        "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%b/%Y:%H:%M:%S %z",
        "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"
    ]
    def parse_ts(s):
        for f in fmt_candidates:
            try: return datetime.strptime(s.strip(), f).replace(tzinfo=None)
            except: pass
        return None

    buckets = Counter()
    for e in events:
        ts = parse_ts(e.get("ts_raw",""))
        if ts:
            ts_min = ts.replace(second=0, microsecond=0)
            buckets[ts_min] += 1
    peak_time = buckets.most_common(1)[0][0].strftime("%Y-%m-%d %H:%M") if buckets else "—"
    peak_count = buckets.most_common(1)[0][1] if buckets else 0

    return {
        "total_events": total,
        "errors": errors,
        "warnings": warns,
        "top_issue": top_issue,
        "peak_time": peak_time,
        "peak_count": peak_count
    }

def plot_anomaly_heatmap(events, save_path="static/anomaly_heatmap.png"):
    """
    Simple heatmap: rows=levels, cols=minute buckets, values=counts.
    Uses only matplotlib (no seaborn).
    """
    if not events:
        return False

    # Parse to minute resolution
    fmt_candidates = [
        "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%b/%Y:%H:%M:%S %z",
        "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"
    ]
    def parse_ts(s):
        for f in fmt_candidates:
            try: return datetime.strptime(s.strip(), f).replace(tzinfo=None)
            except: pass
        return None

    # collect levels + minutes
    lvl_set = set()
    minute_set = set()
    counts = defaultdict(int)

    for e in events:
        lvl = (e.get("level","") or "INFO").upper()
        ts  = parse_ts(e.get("ts_raw",""))
        if ts:
            m = ts.replace(second=0, microsecond=0)
        else:
            # fallback: bucket by index every 20 events
            idx = e.get("_idx", 0)
            m = f"idx-{idx//20}"
        lvl_set.add(lvl)
        minute_set.add(m)
        counts[(lvl, m)] += 1

    # stable order
    levels = sorted(lvl_set)
    minutes = sorted(minute_set, key=lambda x: x if isinstance(x,str) else x)

    # map to matrix
    H = [[counts.get((lvl, m), 0) for m in minutes] for lvl in levels]

    # plot
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    plt.figure(figsize=(max(8, len(minutes)*0.3), 2+len(levels)*0.3))
    plt.imshow(H, aspect="auto", interpolation="nearest")
    plt.colorbar(label="Count")
    plt.yticks(range(len(levels)), levels)
    # x labels trimmed
    xlabels = [m if isinstance(m,str) else m.strftime("%H:%M") for m in minutes]
    plt.xticks(range(len(minutes)), xlabels, rotation=45, ha="right", fontsize=8)
    plt.title("Anomaly Heatmap (Level vs Time)")
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()
    return True
