import google.generativeai as genai
import re

class Summarizer:
    def __init__(self, api_key):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("models/gemini-2.5-pro")

    def summarize(self, events, anomalies):
        if not events:
            return "No events found in logs."

        logs = "\n".join([f'{e["ts_raw"]} [{e["level"]}] {e["message"]}' for e in events[:500]])

        prompt = f"""
        Analyze these system logs and detected anomalies.
        Format the answer in professional, readable paragraphs using clear numbered points and sections.
        Do NOT use markdown symbols like '*', '###', or '---'.
        Instead, produce plain text suitable for direct HTML display.
        Sections should include:
        1. Summary of Failures
        2. Timeline of Key Events
        3. Root Cause Analysis
        4. Recommendations for Fix
        Logs:
        {logs}
        """

        try:
            response = self.model.generate_content(prompt)
            text = response.text if hasattr(response, "text") else "No summary generated."
            return self._clean_output(text)
        except Exception as e:
            return f"LLM summary error: {e}"

    def _clean_output(self, text):
        """
        Removes markdown artifacts and converts output to HTML-like formatting.
        """
        # Remove Markdown stars and hashes
        text = re.sub(r"[*#]+", "", text)

        # Convert numbered lists to <ol><li> HTML
        text = re.sub(r"(\n\d+\.\s+)", r"</li><li>", text)
        text = "<ul><li>" + text + "</li></ul>"

        # Clean up duplicate list markers
        text = text.replace("<li></li>", "")
        text = re.sub(r"\n+", "<br>", text)
        text = text.replace("</li><li><br>", "</li><li>")

        # Wrap section titles in <b>
        text = re.sub(r"(?<=\n)([A-Z][A-Za-z ]+):", r"<br><b>\1:</b>", text)
        text = text.strip()

        # Return HTML-safe clean output
        return text
