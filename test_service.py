import unittest
from io import BytesIO
from zipfile import ZipFile
from service import registry, convert


class Service(unittest.TestCase):
    def test_registry_and_roundtrip(self):
        capacities, words = registry()
        self.assertEqual(len(words), 256)
        self.assertEqual(capacities[1], 131072)
        for scale in capacities:
            message = "Ishank • नमस्ते 🌎"
            settings = (scale, "#123456", "#654321")
            png = convert("encode", message.encode(), *settings)
            self.assertEqual(convert("decode", png, *settings)["text"], message)
        with self.assertRaises(ValueError):
            convert("encode", b"x" * (capacities[10]+1), *settings)
        with self.assertRaises(ValueError):
            convert("encode", b"a\x00", *settings)

    def test_document(self):
        archive = BytesIO()
        with ZipFile(archive, "w") as doc:
            doc.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:t>Sample</w:t></w:p></w:document>')
        self.assertEqual(convert("import", archive.getvalue(), 2, "", "")["text"], "Sample")
