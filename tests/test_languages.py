import unittest
from idiomas import route,targets,voice_for

class Languages(unittest.TestCase):
    def test_both_directions(self):
        self.assertEqual(route("es-en"),("es","en"))
        self.assertEqual(route("en-es"),("en","es"))
        self.assertEqual(route("auto"),(None,""))

    def test_transcription(self):
        for code in ("fr","de","it","pt","es"):
            self.assertEqual(route(code),(code,""))
            self.assertEqual(targets(code),"en")
            self.assertEqual(route(code+"-en"),(code,"en"))

    def test_voices(self):
        self.assertEqual(voice_for("en-es","am_michael"),"ef_dora")
        self.assertEqual(voice_for("es-en","em_alex"),"af_heart")
        self.assertEqual(voice_for("es-en","am_michael"),"am_michael")
        self.assertEqual(voice_for("en-es","em_santa"),"em_santa")

    def test_unsupported_target(self):
        with self.assertRaises(ValueError):
            route("es-fr")

