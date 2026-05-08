import os
import time
from pathlib import Path


class StorageManager:
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.subjects_path = self.project_root / "subjects"
        self.recordings_path = self.project_root / "recordings"
        self.export_path = self.project_root / "exports"
        self.flashcards_path = self.project_root / "flashcards"
        self.quizzes_path = self.project_root / "quizzes"
        self.assets_path = self.project_root / "assets"
        self._create_base_folders()

    def _create_base_folders(self):
        for path in [
            self.subjects_path,
            self.recordings_path,
            self.export_path,
            self.flashcards_path,
            self.quizzes_path,
            self.assets_path,
        ]:
            path.mkdir(parents=True, exist_ok=True)

    def prepare_subject_topic(self, subject_name: str, topic_name: str):
        subject_folder = self.subjects_path / self._safe_name(subject_name)
        topic_folder = subject_folder / self._safe_name(topic_name)
        for child in ["Notes", "Flashcards", "Quizzes", "Audio"]:
            (topic_folder / child).mkdir(parents=True, exist_ok=True)
        return topic_folder

    def get_note_folder(self, subject_name: str, topic_name: str):
        topic_folder = self.prepare_subject_topic(subject_name, topic_name)
        return topic_folder / "Notes"

    def get_flashcard_folder(self, subject_name: str, topic_name: str):
        topic_folder = self.prepare_subject_topic(subject_name, topic_name)
        return topic_folder / "Flashcards"

    def get_quiz_folder(self, subject_name: str, topic_name: str):
        topic_folder = self.prepare_subject_topic(subject_name, topic_name)
        return topic_folder / "Quizzes"

    def get_audio_folder(self, subject_name: str, topic_name: str):
        topic_folder = self.prepare_subject_topic(subject_name, topic_name)
        return topic_folder / "Audio"

    def get_recording_path(self, note_title: str):
        timestamp = int(time.time())
        clean_name = self._safe_name(note_title)
        return self.recordings_path / f"{clean_name}_{timestamp}.wav"

    def _safe_name(self, value: str) -> str:
        return "".join(c for c in value if c.isalnum() or c in (" ", "-", "_")).strip().replace(" ", "_")
