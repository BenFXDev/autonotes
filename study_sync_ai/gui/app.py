import os
import threading
import time
from pathlib import Path

try:
    import customtkinter as ctk
except ImportError:
    import tkinter as tk
    from tkinter import ttk
    ctk = None

from study_sync_ai.ai.engine import AIEngine
from study_sync_ai.database.db_manager import DatabaseManager
from study_sync_ai.exports.exporter import Exporter
from study_sync_ai.recorder import AudioRecorder
from study_sync_ai.storage import StorageManager


class StudySyncApp:
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.storage = StorageManager(str(self.project_root))
        db_path = self.project_root / "database" / "study_sync_ai.db"
        self.db = DatabaseManager(str(db_path))
        self.audio_recorder = AudioRecorder(str(self.storage.recordings_path))
        self.exporter = Exporter(str(self.storage.export_path))
        self.ai = AIEngine(openai_api_key=os.environ.get("OPENAI_API_KEY"))
        self.current_note_id = None
        self.current_recording = None
        self.current_language = "Mixed"
        self._build_interface()

    def _build_interface(self):
        if not ctk:
            raise RuntimeError("customtkinter must be installed to run StudySync AI. Install via pip install customtkinter.")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("dark-blue")
        self.root = ctk.CTk()
        self.root.title("StudySync AI")
        self.root.geometry("1320x820")
        self._build_sidebar()
        self._build_topbar()
        self._build_main_content()

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self.root, width=240, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(self.sidebar, text="StudySync AI", font=ctk.CTkFont(size=22, weight="bold"))
        title.pack(padx=20, pady=(20, 10), anchor="w")

        self.btn_dashboard = ctk.CTkButton(self.sidebar, text="Dashboard", command=self.show_dashboard)
        self.btn_subjects = ctk.CTkButton(self.sidebar, text="Subjects", command=self.show_subjects)
        self.btn_record = ctk.CTkButton(self.sidebar, text="Record New Call", fg_color="#1f6aa5", hover_color="#194f7c", command=self.toggle_recording)
        self.btn_flashcards = ctk.CTkButton(self.sidebar, text="Flashcards", command=self.show_flashcards)
        self.btn_quizzes = ctk.CTkButton(self.sidebar, text="Quizzes", command=self.show_quizzes)
        self.btn_search = ctk.CTkButton(self.sidebar, text="Search Notes", command=self.show_search)

        for btn in [self.btn_dashboard, self.btn_subjects, self.btn_record, self.btn_flashcards, self.btn_quizzes, self.btn_search]:
            btn.pack(fill="x", padx=20, pady=6)

        self.record_status = ctk.CTkLabel(self.sidebar, text="Ready to record", fg_color="transparent", anchor="w")
        self.record_status.pack(fill="x", padx=20, pady=(10, 20))

    def _build_topbar(self):
        topbar = ctk.CTkFrame(self.root, height=80, corner_radius=0)
        topbar.grid(row=0, column=1, sticky="nsew", padx=(0, 0), pady=0)
        topbar.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(topbar, placeholder_text="Search notes, topics, or keywords...", textvariable=self.search_var)
        search_entry.grid(row=0, column=0, padx=20, pady=20, sticky="ew")
        search_button = ctk.CTkButton(topbar, text="Go", width=80, command=self.search_notes)
        search_button.grid(row=0, column=1, padx=(0, 20), pady=20)

    def _build_main_content(self):
        self.main_frame = ctk.CTkFrame(self.root, corner_radius=0)
        self.main_frame.grid(row=1, column=1, sticky="nsew", padx=(0, 0), pady=10)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        self.content_frames = {}
        self._create_dashboard_frame()
        self._create_subjects_frame()
        self._create_flashcards_frame()
        self._create_quizzes_frame()
        self._create_search_frame()

        self.show_dashboard()

    def _create_dashboard_frame(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew")
        self.content_frames["dashboard"] = frame

        header = ctk.CTkLabel(frame, text="Dashboard", font=ctk.CTkFont(size=26, weight="bold"))
        header.pack(padx=20, pady=(20, 10), anchor="w")

        self.dashboard_info = ctk.CTkLabel(frame, text="Create subjects, record meetings, and generate study materials.", wraplength=860, justify="left")
        self.dashboard_info.pack(padx=20, pady=(0, 20), anchor="w")

        self.recent_notes_box = ctk.CTkTextbox(frame, width=860, height=420, state="disabled")
        self.recent_notes_box.pack(padx=20, pady=(0, 10), fill="both", expand=True)

        buttons_frame = ctk.CTkFrame(frame)
        buttons_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(buttons_frame, text="Refresh Notes", command=self.load_recent_notes).pack(side="left", padx=(0, 10))
        ctk.CTkButton(buttons_frame, text="New Subject", command=self.create_subject_dialog).pack(side="left")

    def _create_subjects_frame(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew")
        self.content_frames["subjects"] = frame

        header = ctk.CTkLabel(frame, text="Subjects & Topics", font=ctk.CTkFont(size=26, weight="bold"))
        header.pack(padx=20, pady=(20, 10), anchor="w")

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkButton(toolbar, text="New Subject", command=self.create_subject_dialog).pack(side="left", padx=(0, 10))
        ctk.CTkButton(toolbar, text="New Topic", command=self.create_topic_dialog).pack(side="left")

        split = ctk.CTkFrame(frame)
        split.pack(fill="both", expand=True, padx=20, pady=10)
        split.grid_columnconfigure(1, weight=1)

        left_panel = ctk.CTkFrame(split)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_panel.grid_rowconfigure(1, weight=1)
        right_panel = ctk.CTkFrame(split)
        right_panel.grid(row=0, column=1, sticky="nsew")

        ctk.CTkLabel(left_panel, text="Subjects", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(0, 10), anchor="w")
        self.subject_listbox = ctk.CTkTextbox(left_panel, width=260, height=420, state="disabled")
        self.subject_listbox.pack(fill="both", expand=True)

        ctk.CTkLabel(right_panel, text="Topic Notes", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(0, 10), anchor="w")
        self.topic_text = ctk.CTkTextbox(right_panel, width=760, height=520)
        self.topic_text.pack(fill="both", expand=True)
        ctk.CTkButton(right_panel, text="Refresh Subjects", command=self.display_subjects).pack(pady=(10, 0), anchor="e")

    def _create_flashcards_frame(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew")
        self.content_frames["flashcards"] = frame

        header = ctk.CTkLabel(frame, text="Flashcards", font=ctk.CTkFont(size=26, weight="bold"))
        header.pack(padx=20, pady=(20, 10), anchor="w")

        button_bar = ctk.CTkFrame(frame)
        button_bar.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkButton(button_bar, text="Refresh Cards", command=self.display_flashcards).pack(side="left", padx=(0, 10))
        ctk.CTkButton(button_bar, text="Study Flashcards", command=self.study_flashcards).pack(side="left")

        self.flashcard_box = ctk.CTkTextbox(frame, width=1040, height=550, state="disabled")
        self.flashcard_box.pack(padx=20, pady=(0, 10), fill="both", expand=True)

    def _create_quizzes_frame(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew")
        self.content_frames["quizzes"] = frame

        header = ctk.CTkLabel(frame, text="Quizzes", font=ctk.CTkFont(size=26, weight="bold"))
        header.pack(padx=20, pady=(20, 10), anchor="w")

        button_bar = ctk.CTkFrame(frame)
        button_bar.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkButton(button_bar, text="Generate Quiz", command=self.generate_quiz_dialog).pack(side="left", padx=(0, 10))
        ctk.CTkButton(button_bar, text="Refresh Quizzes", command=self.display_quizzes).pack(side="left")

        self.quiz_box = ctk.CTkTextbox(frame, width=1040, height=550, state="disabled")
        self.quiz_box.pack(padx=20, pady=(0, 10), fill="both", expand=True)

    def _create_search_frame(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew")
        self.content_frames["search"] = frame

        header = ctk.CTkLabel(frame, text="Search Results", font=ctk.CTkFont(size=26, weight="bold"))
        header.pack(padx=20, pady=(20, 10), anchor="w")

        self.search_results = ctk.CTkTextbox(frame, width=1040, height=600, state="disabled")
        self.search_results.pack(padx=20, pady=(0, 10), fill="both", expand=True)

    def show_dashboard(self):
        self._hide_all_frames()
        self.content_frames["dashboard"].grid()
        self.load_recent_notes()

    def show_subjects(self):
        self._hide_all_frames()
        self.content_frames["subjects"].grid()
        self.display_subjects()

    def show_flashcards(self):
        self._hide_all_frames()
        self.content_frames["flashcards"].grid()
        self.display_flashcards()

    def show_quizzes(self):
        self._hide_all_frames()
        self.content_frames["quizzes"].grid()
        self.display_quizzes()

    def show_search(self):
        self._hide_all_frames()
        self.content_frames["search"].grid()

    def _hide_all_frames(self):
        for frame in self.content_frames.values():
            frame.grid_remove()

    def load_recent_notes(self):
        notes = self.db.get_recent_notes(limit=6)
        self.recent_notes_box.configure(state="normal")
        self.recent_notes_box.delete("1.0", "end")
        for note in notes:
            note_id, subject, topic, title, summary, created_at = note
            self.recent_notes_box.insert("end", f"{title} [{subject} / {topic}]\n{summary}\nCreated: {created_at}\n{'-'*72}\n")
        self.recent_notes_box.configure(state="disabled")

    def display_subjects(self):
        subjects = self.db.get_subjects()
        self.subject_listbox.configure(state="normal")
        self.subject_listbox.delete("1.0", "end")
        for subject_id, name in subjects:
            self.subject_listbox.insert("end", f"{name} (ID {subject_id})\n")
        self.subject_listbox.configure(state="disabled")

    def display_flashcards(self):
        cards = self.db.get_flashcards()
        self.flashcard_box.configure(state="normal")
        self.flashcard_box.delete("1.0", "end")
        for card in cards:
            card_id, question, answer, difficulty, topic_tag, mastered = card
            mastery = "Mastered" if mastered else "Learning"
            self.flashcard_box.insert("end", f"Q: {question}\nA: {answer}\nTopic: {topic_tag}\nDifficulty: {difficulty}\nStatus: {mastery}\n{'-'*72}\n")
        self.flashcard_box.configure(state="disabled")

    def display_quizzes(self):
        quizzes = self.db.conn.execute("SELECT id, title, quiz_type, content, created_at FROM quizzes ORDER BY created_at DESC").fetchall()
        self.quiz_box.configure(state="normal")
        self.quiz_box.delete("1.0", "end")
        for quiz_id, title, quiz_type, content, created_at in quizzes:
            self.quiz_box.insert("end", f"{title} [{quiz_type}]\nCreated: {created_at}\n{content}\n{'-'*72}\n")
        self.quiz_box.configure(state="disabled")

    def search_notes(self):
        query = self.search_var.get().strip()
        if not query:
            return
        results = self.db.search_items(query)
        self.search_results.configure(state="normal")
        self.search_results.delete("1.0", "end")
        for note_id, title, summary, keywords in results:
            self.search_results.insert("end", f"{title}\nSummary: {summary}\nKeywords: {keywords}\n{'-'*72}\n")
        self.search_results.configure(state="disabled")
        self.show_search()

    def create_subject_dialog(self):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Create Subject")
        dialog.geometry("360x180")
        label = ctk.CTkLabel(dialog, text="Subject name:")
        label.pack(padx=20, pady=(20, 10), anchor="w")
        subject_name = ctk.StringVar()
        entry = ctk.CTkEntry(dialog, textvariable=subject_name)
        entry.pack(padx=20, pady=(0, 10), fill="x")

        def save_subject():
            name = subject_name.get().strip()
            if name:
                self.db.add_subject(name)
                self.display_subjects()
                dialog.destroy()

        ctk.CTkButton(dialog, text="Create", command=save_subject).pack(pady=20)

    def create_topic_dialog(self):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Create Topic")
        dialog.geometry("360x240")
        label_subject = ctk.CTkLabel(dialog, text="Subject name:")
        label_subject.pack(padx=20, pady=(20, 8), anchor="w")
        subject_name = ctk.StringVar()
        entry_subject = ctk.CTkEntry(dialog, textvariable=subject_name)
        entry_subject.pack(padx=20, pady=(0, 10), fill="x")

        label_topic = ctk.CTkLabel(dialog, text="Topic name:")
        label_topic.pack(padx=20, pady=(10, 8), anchor="w")
        topic_name = ctk.StringVar()
        entry_topic = ctk.CTkEntry(dialog, textvariable=topic_name)
        entry_topic.pack(padx=20, pady=(0, 10), fill="x")

        def save_topic():
            subject = subject_name.get().strip()
            topic = topic_name.get().strip()
            if subject and topic:
                subject_id = self.db.add_subject(subject)
                self.db.add_topic(subject_id, topic)
                self.storage.prepare_subject_topic(subject, topic)
                self.display_subjects()
                dialog.destroy()

        ctk.CTkButton(dialog, text="Create", command=save_topic).pack(pady=20)

    def generate_quiz_dialog(self):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Generate Quiz")
        dialog.geometry("420x260")
        label_title = ctk.CTkLabel(dialog, text="Quiz title:")
        label_title.pack(padx=20, pady=(20, 8), anchor="w")
        title_var = ctk.StringVar()
        entry_title = ctk.CTkEntry(dialog, textvariable=title_var)
        entry_title.pack(padx=20, pady=(0, 10), fill="x")

        label_topic = ctk.CTkLabel(dialog, text="Topic tag:")
        label_topic.pack(padx=20, pady=(10, 8), anchor="w")
        topic_var = ctk.StringVar()
        entry_topic = ctk.CTkEntry(dialog, textvariable=topic_var)
        entry_topic.pack(padx=20, pady=(0, 10), fill="x")

        type_var = ctk.StringVar(value="multiple_choice")
        ctk.CTkOptionMenu(dialog, values=["multiple_choice", "true_false"], variable=type_var).pack(padx=20, pady=(10, 10), fill="x")

        def generate():
            title = title_var.get().strip() or "Study Quiz"
            topic = topic_var.get().strip() or "General"
            raw_note = self.topic_text.get("1.0", "end").strip()
            if not raw_note:
                return
            quiz_data = self.ai.generate_quiz(raw_note, topic, quiz_type=type_var.get())
            content = "\n".join([f"{idx}. {entry['prompt']}" + ("\n   Options: " + ", ".join(entry.get("options", [])) if entry.get("options") else "" ) + f"\n   Answer: {entry['answer']}" for idx, entry in enumerate(quiz_data["questions"], start=1)])
            self.db.save_quiz(note_id=0, title=quiz_data["title"], quiz_type=quiz_data["quiz_type"], content=content)
            self.display_quizzes()
            dialog.destroy()

        ctk.CTkButton(dialog, text="Generate Quiz", command=generate).pack(pady=20)

    def study_flashcards(self):
        cards = self.db.get_flashcards()
        if not cards:
            return
        card_window = ctk.CTkToplevel(self.root)
        card_window.title("Study Flashcards")
        card_window.geometry("720x400")
        index = {"value": 0}

        question_label = ctk.CTkLabel(card_window, text="", font=ctk.CTkFont(size=20, weight="bold"), wraplength=680)
        question_label.pack(padx=20, pady=(30, 10))
        answer_label = ctk.CTkLabel(card_window, text="", wraplength=680)
        answer_label.pack(padx=20, pady=(10, 30))

        def show_card():
            idx = index["value"] % len(cards)
            question_label.configure(text=cards[idx][1])
            answer_label.configure(text="[Answer hidden]")

        def reveal():
            idx = index["value"] % len(cards)
            answer_label.configure(text=cards[idx][2])

        def next_card():
            index["value"] += 1
            show_card()

        button_bar = ctk.CTkFrame(card_window)
        button_bar.pack(pady=10)
        ctk.CTkButton(button_bar, text="Reveal", command=reveal).pack(side="left", padx=10)
        ctk.CTkButton(button_bar, text="Next", command=next_card).pack(side="left", padx=10)
        show_card()

    def toggle_recording(self):
        if self.audio_recorder.is_recording():
            self.stop_recording()
            return
        self.start_recording()

    def start_recording(self):
        title = f"Teams_Call_{int(time.time())}"
        try:
            audio_path = self.audio_recorder.start_recording(title)
        except RuntimeError as error:
            self.record_status.configure(text=str(error), text_color="#ff5555")
            return
        self.current_recording = audio_path
        self.record_status.configure(text="Recording in progress... Click again to stop.", text_color="#34c759")

    def stop_recording(self):
        result = self.audio_recorder.stop_recording()
        if not result:
            self.record_status.configure(text="No recording in progress.", text_color="#f5dd4b")
            return
        audio_path, duration = result
        self.db.save_recording(audio_path, duration)
        self.record_status.configure(text="Processing audio... please wait.", text_color="#f5dd4b")
        thread = threading.Thread(target=self._process_recording, args=(audio_path,), daemon=True)
        thread.start()

    def _process_recording(self, audio_path: str):
        text = self.ai.transcribe_audio(audio_path)
        language = self.ai.detect_language(text)
        summary = self.ai.summarize_text(text)
        keywords = self.ai.extract_keywords(text)
        important_lines = self.ai.detect_high_priority(text)

        self.current_language = language
        note_title = f"Auto Note {time.strftime('%Y%m%d_%H%M%S')}"
        subject_name = "General"
        topic_name = "Meeting Notes"
        subject_id = self.db.add_subject(subject_name)
        topic_id = self.db.add_topic(subject_id, topic_name)
        content = self.ai.format_note(note_title, subject_name, topic_name, text, summary, keywords, important_lines)
        note_id = self.db.save_note(subject_id, topic_id, note_title, content, summary, ", ".join(keywords), language, audio_path, "High" if important_lines else "Normal")
        self.db.save_recording(audio_path, duration=0, note_id=note_id)
        self.storage.prepare_subject_topic(subject_name, topic_name)
        note_folder = self.storage.get_note_folder(subject_name, topic_name)
        note_file = note_folder / f"{self._safe_name(note_title)}.txt"
        note_file.write_text(content, encoding="utf-8")
        self.record_status.configure(text="Recording processed and saved.", text_color="#34c759")
        self.load_recent_notes()

    def export_current_note(self, title: str, content: str, format_type: str):
        try:
            if format_type == "txt":
                return self.exporter.export_note_txt(title, content)
            if format_type == "pdf":
                return self.exporter.export_note_pdf(title, content)
            if format_type == "docx":
                return self.exporter.export_note_docx(title, content)
        except Exception as error:
            self.record_status.configure(text=f"Export failed: {error}")
            return None

    def _safe_name(self, value: str) -> str:
        return "".join(c for c in value if c.isalnum() or c in (" ", "-", "_")).strip().replace(" ", "_")

    def run(self):
        self.root.mainloop()
