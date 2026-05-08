import os
import re
from typing import List, Optional

try:
    import openai
except ImportError:
    openai = None

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
except ImportError:
    TfidfVectorizer = None

try:
    import nltk
    nltk.data.find("tokenizers/punkt")
except (ImportError, LookupError):
    try:
        import nltk
        nltk.download("punkt")
    except Exception:
        pass


class AIEngine:
    def __init__(self, openai_api_key: Optional[str] = None, model_size: str = "large-v3"):
        self.openai_api_key = openai_api_key
        if openai_api_key and openai:
            openai.api_key = openai_api_key
        self.model_size = model_size
        self.whisper_model = None

    def ensure_whisper(self):
        if WhisperModel and not self.whisper_model:
            self.whisper_model = WhisperModel(self.model_size, device="cpu")
        return self.whisper_model

    def transcribe_audio(self, audio_path: str, language: Optional[str] = None) -> str:
        if self.ensure_whisper():
            options = {"language": language} if language else {}
            result = self.whisper_model.transcribe(audio_path, **options)
            text = "\n".join(segment[2] for segment in result[0]) if result else ""
            return text

        if openai and self.openai_api_key:
            try:
                with open(audio_path, "rb") as audio_file:
                    transcript = openai.Audio.transcriptions.create(model="gpt-4o-mini-transcribe", file=audio_file)
                return transcript.get("text", "")
            except Exception:
                try:
                    with open(audio_path, "rb") as audio_file:
                        transcript = openai.audio.transcribe("gpt-4o-mini-transcribe", audio_file)
                    return transcript.get("text", "")
                except Exception:
                    return "[OpenAI transcription failed]"

        return "[Transcription unavailable: install faster-whisper or openai]"

    def summarize_text(self, text: str, length: str = "concise") -> str:
        summary = []
        sentences = re.split(r"(?<=[.!?])\s+", text)
        if not sentences:
            return text[:1000]
        step = max(1, len(sentences) // 5)
        summary = sentences[0:5*step:step]
        return " ".join(summary).strip()

    def generate_flashcards(self, note_text: str, topic: str, language: str = "English", count: int = 6) -> List[dict]:
        keywords = self.extract_keywords(note_text)
        cards = []
        for index in range(min(count, len(keywords))):
            question = f"Explain the term '{keywords[index]}' in {language}."
            answer = f"{keywords[index]}: {self._build_definition(note_text, keywords[index])}"
            cards.append({
                "question": question,
                "answer": answer,
                "difficulty": "Medium",
                "topic_tag": topic,
            })
        if not cards:
            cards.append({
                "question": "What is the key lesson from this session?",
                "answer": self.summarize_text(note_text),
                "difficulty": "Easy",
                "topic_tag": topic,
            })
        return cards

    def generate_quiz(self, note_text: str, topic: str, quiz_type: str = "multiple_choice") -> dict:
        keywords = self.extract_keywords(note_text, top_n=5)
        questions = []
        for idx, kw in enumerate(keywords, start=1):
            if quiz_type == "true_false":
                questions.append({
                    "prompt": f"True or False: {kw} is a key concept in {topic}.",
                    "answer": "True",
                })
            else:
                incorrect = [f"Not {kw}", f"Different than {kw}", f"Unrelated to {topic}"]
                questions.append({
                    "prompt": f"Which statement best describes {kw}?",
                    "options": [f"A definition of {kw}", incorrect[0], incorrect[1], incorrect[2]],
                    "answer": f"A definition of {kw}",
                })
        if not questions:
            questions.append({
                "prompt": "What should you review after this lecture?",
                "options": ["Key definitions", "Homework only", "Irrelevant details", "Entertainment"],
                "answer": "Key definitions",
            })
        return {"title": f"{topic} Review Quiz", "quiz_type": quiz_type, "questions": questions}

    def extract_keywords(self, text: str, top_n: int = 8) -> List[str]:
        cleaned = re.sub(r"[^\w\s-]", " ", text.lower())
        words = [tok for tok in cleaned.split() if len(tok) > 3]
        if TfidfVectorizer and len(words) >= 3:
            try:
                vectorizer = TfidfVectorizer(stop_words="english", max_features=top_n)
                matrix = vectorizer.fit_transform([text])
                return [w for w, _ in sorted(vectorizer.vocabulary_.items(), key=lambda item: matrix[0, item[1]], reverse=True)][:top_n]
            except Exception:
                pass
        freq = {}
        for token in words:
            freq[token] = freq.get(token, 0) + 1
        return [w for w, _ in sorted(freq.items(), key=lambda kv: kv[1], reverse=True)][:top_n]

    def detect_language(self, text: str) -> str:
        if any(word in text.lower() for word in ["ng", "mga", "kapag", "ginawa", "lahat"]):
            return "Tagalog"
        if any(word in text.lower() for word in ["the", "and", "is", "lecture", "computer"]):
            return "English"
        return "Mixed"

    def format_note(self, title: str, subject: str, topic: str, raw_text: str, summary: str, keywords: List[str], important_lines: List[str]) -> str:
        header = f"Title: {title}\nSubject: {subject}\nTopic: {topic}\nDate: {self._now_date()}\nTime: {self._now_time()}\n\n"
        body = "\n".join([f"• {line.strip()}" for line in raw_text.splitlines() if line.strip()])
        details = "\n".join([f"- {line}" for line in important_lines])
        keyword_line = ", ".join(keywords)
        return (
            f"{header}Lesson Notes:\n{body}\n\nDefinitions:\n{details}\n\nKey Terms: {keyword_line}\n\nSummary:\n{summary}\n"
        )

    def _build_definition(self, text: str, keyword: str) -> str:
        sentences = re.split(r"(?<=[.!?])\s+", text)
        for sentence in sentences:
            if keyword.lower() in sentence.lower():
                return sentence.strip()
        return f"A short explanation of {keyword}."

    def _now_date(self) -> str:
        from datetime import datetime

        return datetime.now().strftime("%Y-%m-%d")

    def _now_time(self) -> str:
        from datetime import datetime

        return datetime.now().strftime("%H:%M:%S")

    def detect_high_priority(self, text: str) -> List[str]:
        matches = []
        for line in text.splitlines():
            lower = line.lower()
            if any(marker in lower for marker in ["important", "take note", "this will be in exam", "exam", "remember"]):
                matches.append(line.strip())
        return matches
