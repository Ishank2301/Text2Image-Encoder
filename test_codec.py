import unittest
from codec import text_to_binary, binary_to_image, decode_image


class RoundTrip(unittest.TestCase):
    def test_utf8_and_scaling(self):
        for text in ["A", "a" * 11, "Ishank • नमस्ते 🌎\n"]:
            for size in [1, 2, 7]:
                palette = ((4, 9, 64), (250, 2, 3))
                image = binary_to_image(text_to_binary(text), size, *palette)
                self.assertEqual(decode_image(image, size, *palette), text)

    def test_invalid_palette(self):
        with self.assertRaises(ValueError):
            decode_image(binary_to_image("01000001"), 2, (0, 0, 0), (1, 1, 1))


    def test_limits(self):
        with self.assertRaises(ValueError):
            text_to_binary("ab\0cd")
        with self.assertRaises(ValueError):
            binary_to_image("01000001", 0)
        with self.assertRaises(ValueError):
            binary_to_image("01000001", 1, (0,0,0), (0,0,0))
