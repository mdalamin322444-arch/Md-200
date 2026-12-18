import os
os.environ.setdefault("DB_PATH", ":memory:")
import unittest
import test_promo  # installs aiogram test doubles when needed
import ai_persona
import ai_brain
from db import db, get_setting, set_setting


class PersonaParsingTests(unittest.TestCase):
    def test_bengali_name_variants(self):
        cases = {
            "আজ থেকে তোমার নাম মাস্টার জন": "মাস্টার জন",
            "এখন থেকে তোমার নাম হবে মাস্টার জন": "মাস্টার জন",
            "নিজের নাম মাস্টার জন রাখো": "মাস্টার জন",
            "নাম মাস্টার জন": "মাস্টার জন",
            "এখন থেকে তোমাকে মাস্টার জন বলে ডাকব": "মাস্টার জন",
            "তোমার নাম কী হবে জানো? মাস্টার জন": "মাস্টার জন",
            "তোমার নাম পরিবর্তন করে মাস্টার জন করো": "মাস্টার জন",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(ai_persona._extract_name(raw), expected)

    def test_english_name_variants(self):
        self.assertEqual(ai_persona._extract_name("change your name to Master John"), "Master John")

    def test_non_name_instructions_are_not_mistaken_for_name(self):
        self.assertIsNone(ai_persona._extract_name("এখন থেকে সংক্ষেপে বাংলায় উত্তর দেবে"))

    def test_old_max_name_is_not_used_as_default(self):
        previous = get_setting("ai_persona_name")
        try:
            set_setting("ai_persona_name", "Max")
            from ai_brain import _persona_name
            self.assertEqual(_persona_name(), "সহকারী")
        finally:
            if previous is None:
                db.execute("DELETE FROM settings WHERE key='ai_persona_name'")
            else:
                set_setting("ai_persona_name", previous)

    def test_saved_name_changes_local_greeting(self):
        previous = get_setting("ai_persona_name")
        try:
            set_setting("ai_persona_name", "মাস্টার জন")
            self.assertIn("মাস্টার জন", ai_brain.get_ai_reply(918273, "হ্যালো"))
        finally:
            if previous is None:
                from db import db
                db.execute("DELETE FROM settings WHERE key='ai_persona_name'")
            else:
                set_setting("ai_persona_name", previous)


    def test_local_ai_reply_uses_selected_language_not_message_language(self):
        previous = get_setting("ai_reply_language")
        previous_name = get_setting("ai_persona_name")
        try:
            set_setting("ai_persona_name", "Helper")
            set_setting("ai_reply_language", "bn")
            bangla = ai_brain.get_ai_reply(918274, "Hello, how are you?")
            self.assertRegex(bangla, r"[\u0980-\u09ff]")
            set_setting("ai_reply_language", "en")
            english = ai_brain.get_ai_reply(918275, "আপনি কেমন আছেন?")
            self.assertRegex(english, r"[A-Za-z]")
            self.assertNotRegex(english, r"[\u0980-\u09ff]")
        finally:
            if previous is None:
                db.execute("DELETE FROM settings WHERE key='ai_reply_language'")
            else:
                set_setting("ai_reply_language", previous)
            if previous_name is None:
                db.execute("DELETE FROM settings WHERE key='ai_persona_name'")
            else:
                set_setting("ai_persona_name", previous_name)

    def test_renaming_persona_preserves_90_day_conversation_memory(self):
        """নাম বদলানো মেমোরি মুছবে না; Memory Clear আলাদা কাজ।"""
        import asyncio
        from types import SimpleNamespace
        from unittest.mock import AsyncMock
        from config import config

        chat_id = 987654321
        db.execute("DELETE FROM ai_memory WHERE chat_id=?", (chat_id,))
        ai_brain._save_persistent_turn(chat_id, "আগের প্রশ্ন", "আগের উত্তর")
        before = db.execute("SELECT COUNT(*) FROM ai_memory WHERE chat_id=?", (chat_id,)).fetchone()[0]

        uid = config.admin_id
        ai_persona._pending[uid] = ("name", "নতুন সহকারী")
        query = SimpleNamespace(
            data="aip:save",
            from_user=SimpleNamespace(id=uid),
            message=SimpleNamespace(edit_text=AsyncMock()),
            answer=AsyncMock(),
        )
        asyncio.run(ai_persona.confirm_persona(query))

        after = db.execute("SELECT COUNT(*) FROM ai_memory WHERE chat_id=?", (chat_id,)).fetchone()[0]
        self.assertEqual(after, before)
        self.assertEqual(get_setting("ai_persona_name"), "নতুন সহকারী")
        db.execute("DELETE FROM ai_memory WHERE chat_id=?", (chat_id,))


if __name__ == "__main__":
    unittest.main()
