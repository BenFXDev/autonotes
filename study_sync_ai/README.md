# StudySync AI

StudySync AI is a desktop study assistant for students. It automates note-taking from meeting audio, generates summaries, flashcards, quizzes, and stores content in a structured subject/topic library.

## Features

- Record meeting audio and transcribe with AI.
- Auto-format notes with title, subject, topic, summary, keywords, and important reminders.
- Generate flashcards and quizzes from notes.
- Create subjects and topics.
- Store notes in an organized folder tree under `subjects/`.
- Export notes to TXT, PDF, and DOCX.
- Search notes by keywords.

## Folder structure

- `main.py` - application launcher.
- `gui/` - user interface implementation.
- `ai/` - AI helpers and transcription logic.
- `database/` - SQLite database manager.
- `exports/` - export utilities.
- `recordings/` - audio recording files.
- `subjects/` - structured study library.
- `flashcards/` - generated flashcards.
- `quizzes/` - generated quiz content.
- `assets/` - application assets.

## Installation

1. Open a terminal in `c:\Users\Administrator\Desktop\JB\study_sync_ai`.
2. Install dependencies:

```powershell
C:/Users/Administrator/AppData/Local/Programs/Python/Python314/python.exe -m pip install -r requirements.txt
```

3. Set your OpenAI API key (optional for enhanced transcription and summarization):

```powershell
$env:OPENAI_API_KEY = "your_api_key_here"
```

4. Run the app:

```powershell
C:/Users/Administrator/AppData/Local/Programs/Python/Python314/python.exe main.py
```

## Notes

- Audio recording uses microphone input via `sounddevice`.
- `faster-whisper` or OpenAI transcription is required for speech-to-text.
- Customize subjects and topics inside the UI.

## Troubleshooting

- If `customtkinter` is missing, install it with:

```powershell
C:/Users/Administrator/AppData/Local/Programs/Python/Python314/python.exe -m pip install customtkinter
```

- If PDF export fails, install `fpdf`.
- If DOCX export fails, install `python-docx`.
