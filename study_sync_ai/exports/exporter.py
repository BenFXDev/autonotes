import os

try:
    from docx import Document
except ImportError:
    Document = None

try:
    from fpdf import FPDF
except ImportError:
    FPDF = None


class Exporter:
    def __init__(self, export_base: str):
        self.export_base = export_base
        os.makedirs(self.export_base, exist_ok=True)

    def export_note_txt(self, note_title: str, content: str) -> str:
        safe_name = self._safe_filename(note_title) + ".txt"
        path = os.path.join(self.export_base, safe_name)
        with open(path, "w", encoding="utf-8") as writer:
            writer.write(content)
        return path

    def export_note_pdf(self, note_title: str, content: str) -> str:
        if not FPDF:
            raise RuntimeError("fpdf is not available. Install fpdf to export PDF files.")
        safe_name = self._safe_filename(note_title) + ".pdf"
        path = os.path.join(self.export_base, safe_name)
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.set_font("Arial", size=11)
        for line in content.splitlines():
            pdf.multi_cell(0, 8, line)
        pdf.output(path)
        return path

    def export_note_docx(self, note_title: str, content: str) -> str:
        if not Document:
            raise RuntimeError("python-docx is not available. Install python-docx to export DOCX files.")
        safe_name = self._safe_filename(note_title) + ".docx"
        path = os.path.join(self.export_base, safe_name)
        doc = Document()
        for line in content.splitlines():
            doc.add_paragraph(line)
        doc.save(path)
        return path

    def _safe_filename(self, value: str) -> str:
        return "".join(c for c in value if c.isalnum() or c in (" ", "-", "_")).rstrip().replace(" ", "_")
