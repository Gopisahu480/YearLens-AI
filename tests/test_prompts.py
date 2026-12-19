from services.analyzer import revision_prompt
from services.chat_service import chat_prompt
from services.story_generator import story_prompt

def test_revision():
    assert "March" in revision_prompt("June", "March")

def test_chat():
    assert "workload" in chat_prompt([], "workload")

def test_story():
    assert "public records" in story_prompt()
