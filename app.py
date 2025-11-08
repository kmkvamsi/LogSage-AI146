# app.py
import os, uuid
import time, psutil

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
from dotenv import load_dotenv
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# 🧠 Backend imports
from backend.file_handler import prepare_workdir_from_upload, find_log_files
from backend.log_parser import LogParser
from backend.summarizer import Summarizer
from backend.recommender import Recommender
from backend.utils import plot_event_timeline, compute_kpis, plot_anomaly_heatmap
from backend.ml_cluster import cluster_log_messages
from backend.chat_retrieval import LogMemory

# -----------------------------------------------------------
# ⚙️ Setup
# -----------------------------------------------------------
load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret")

API_KEY = os.getenv("GEMINI_API_KEY")
SESSION_WORKDIR = {}

 
#HOME PAGE
 
@app.route("/")
def home():
    return render_template("home.html")

 
# ANALYZE PAGE
 
@app.route("/analyze", methods=["GET", "POST"])
def analyze():
    summary = None
    events, errors, warnings, timeline, advice = [], [], [], [], []
    chart_available = False
    heatmap_available = False
    cluster_available = False
    kpis = {}
    performance = {}  

    if "sid" not in session:
        session["sid"] = uuid.uuid4().hex

    if request.method == "POST":
        uploaded = request.files.get("logfile")
        if uploaded:
             
            start_time = time.time()
            process = psutil.Process(os.getpid())
            mem_before = process.memory_info().rss / (1024 * 1024)  # MB

            
            workdir = prepare_workdir_from_upload(uploaded)
            SESSION_WORKDIR[session["sid"]] = workdir

             
            log_files = find_log_files(workdir)
            parser = LogParser()
            raw_events = parser.parse_files(log_files)
            events = raw_events
            for i, e in enumerate(events):
                e["_idx"] = i

            
            errors = [e for e in events if "ERROR" in (e.get("level", "").upper())]
            warnings = [e for e in events if "WARN" in (e.get("level", "").upper()) or "WARNING" in (e.get("level", "").upper())]
            timeline = sorted(events, key=lambda e: e.get("ts_raw", ""))

             
            if API_KEY:
                summarizer = Summarizer(API_KEY)
                anomalies = errors + warnings
                summary = summarizer.summarize(events, anomalies)
            else:
                summary = "⚠️ Gemini API key missing. Set GEMINI_API_KEY to enable summaries."

             
            advisor = Recommender()
            advice = advisor.suggest(events)
            kpis = compute_kpis(events)

             
            if events:
                plot_event_timeline(events, save_path="static/event_trend.png")
                chart_available = True
                heatmap_available = plot_anomaly_heatmap(events, save_path="static/anomaly_heatmap.png")

                clusters = cluster_log_messages(events, save_path="static/cluster_chart.png", n_clusters=4)
                cluster_available = clusters is not None

             
            lm = LogMemory(os.path.join(workdir, "mem"))
            lm.build_from_events(events)

             
            mem_after = process.memory_info().rss / (1024 * 1024)
            end_time = time.time()
            cpu_usage = psutil.cpu_percent(interval=0.2)
            performance = {
                "parse_time": round(end_time - start_time, 2),
                "events_processed": len(events),
                "memory_used": round(mem_after - mem_before, 2),
                "cpu_usage": cpu_usage
            }

             
            session["report_data"] = {
                "summary": summary,
                "errors": len(errors),
                "warnings": len(warnings),
                "advice": advice,
                "kpis": kpis
            }

    return render_template(
        "index.html",
        summary=summary,
        parsed_events=events[:100],
        errors=errors,
        warnings=warnings,
        timeline=timeline[:50],
        advice=advice,
        kpis=kpis,
        chart_available=chart_available,
        heatmap_available=heatmap_available,
        cluster_available=cluster_available,
        performance=performance   
    )


 
# DOWNLOAD REPORT  
 
@app.route("/download_report")
def download_report():
    data = session.get("report_data")
    if not data:
        return "No report data found. Please analyze a log first."

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(180, 800, "🧠 Log Analyzer AI Report")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, 770, f"Total Errors: {data['errors']}")
    pdf.drawString(50, 750, f"Total Warnings: {data['warnings']}")

    pdf.drawString(50, 720, "Summary:")
    text = pdf.beginText(50, 700)
    text.setFont("Helvetica", 10)
    text.textLines(data["summary"][:1000])
    pdf.drawText(text)

    pdf.drawString(50, 550, "AI Recommendations:")
    text2 = pdf.beginText(50, 530)
    for tip in data["advice"]:
        text2.textLine(f"- {tip}")
    pdf.drawText(text2)

    pdf.showPage()
    pdf.save()

    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="Log_Analysis_Report.pdf", mimetype="application/pdf")

 
#  COMPARE TWO LOGS 

 


@app.route("/compare", methods=["GET", "POST"])
def compare():
    if request.method == "POST":
        old_log = request.files.get("old_log")
        new_log = request.files.get("new_log")

        if not old_log or not new_log:
            return render_template("compare.html", error="⚠️ Please upload both log files.")

        
        old_dir = prepare_workdir_from_upload(old_log)
        new_dir = prepare_workdir_from_upload(new_log)

        parser = LogParser()

     
        old_files = find_log_files(old_dir)
        new_files = find_log_files(new_dir)

        
        old_events = parser.parse_files(old_files)
        new_events = parser.parse_files(new_files)

        
        old_msgs = {e.get("message", "").strip().lower() for e in old_events if e.get("message")}
        new_msgs = {e.get("message", "").strip().lower() for e in new_events if e.get("message")}

         
        added = new_msgs - old_msgs
        removed = old_msgs - new_msgs
        same = new_msgs.intersection(old_msgs)

        
        result = {
            "added": sorted(list(added))[:50],
            "removed": sorted(list(removed))[:50],
            "same": len(same),
            "old_count": len(old_msgs),
            "new_count": len(new_msgs)
        }

        return render_template("compare.html", result=result)

     
    return render_template("compare.html", result=None)


 
# 💬 SMART LOG CHAT
 
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"answer": "Please enter a question.", "context": []})

    sid = session.get("sid")
    workdir = SESSION_WORKDIR.get(sid)
    if not workdir:
        return jsonify({"answer": "Upload logs first, then ask questions.", "context": []})

    lm = LogMemory(os.path.join(workdir, "mem"))
    chunks = lm.retrieve(question, k=3)

    if not API_KEY:
        return jsonify({"answer": "Gemini API key missing.", "context": chunks})

    from backend.summarizer import genai
    summ = Summarizer(API_KEY)
    prompt = (
        "You are LogSage, an intelligent and friendly log analysis assistant. "
        "Your goal is to help the user understand their logs clearly and simply. "
        "Use short, human-friendly explanations — avoid raw technical log snippets or timestamps unless necessary.\n\n"
        f"Context:\n{'\n---\n'.join(chunks)}\n\n"
        f"User Question: {question}\n"
        "Answer in a concise, professional tone like you’re explaining to a developer teammate."
    )

    try:
        resp = summ.model.generate_content(prompt)
        text = getattr(resp, "text", "").strip() or "No answer generated."
    except Exception as e:
        text = f"LLM error: {e}"

    return jsonify({"answer": text, "context": chunks})

 
if __name__ == "__main__":
   
    import socket
    port = 5050
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(("127.0.0.1", port))
    sock.close()
    if result == 0:  
        port = 5060
    app.run(host="0.0.0.0", port=port, debug=True)
