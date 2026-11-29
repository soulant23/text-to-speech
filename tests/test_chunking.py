import unittest

from tts_app.chunking import split_into_chunks


class ChunkingTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(split_into_chunks("   "), [])

    def test_short_sentences_are_merged(self):
        self.assertEqual(
            split_into_chunks("Chào bạn. Tạm biệt!"),
            ["Chào bạn. Tạm biệt!"],
        )

    def test_sentences_stay_separate_when_long_enough(self):
        first = "Chào mừng bạn đến với ứng dụng chuyển văn bản thành giọng nói tiếng Việt."
        second = "Hôm nay chúng ta sẽ cùng nhau thử nghiệm các tính năng mới nhất."
        self.assertEqual(split_into_chunks(f"{first} {second}"), [first, second])

    def test_very_long_sentence_is_split(self):
        text = "Mình rất vui khi được giới thiệu tính năng mới " * 12
        chunks = split_into_chunks(text)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 180 for chunk in chunks))
        self.assertEqual(" ".join(chunks), text.strip())


if __name__ == "__main__":
    unittest.main()
