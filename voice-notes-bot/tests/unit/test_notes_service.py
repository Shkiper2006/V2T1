from datetime import datetime

from app.services.notes_service import NotesService


def test_note_format() -> None:
    service = NotesService()
    text = service.format_note("Привет", datetime(2026, 1, 2, 3, 4))
    assert "📅 Дата: 02.01.2026" in text
    assert "⏰ Время: 03:04" in text
    assert "Привет" in text
