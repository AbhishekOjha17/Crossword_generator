from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import hosted
from repair import recover

class Adapters(TestCase):
    def test_free_model_guard(self):
        config=dict(id=hosted.FREE[0],pricing=dict(prompt="0",completion="0"))
        self.assertTrue(hosted.check_free(config))
        for fee in ("completion","request","prompt","internal_reasoning"):
            self.assertFalse(hosted.check_free({**config,"pricing":{**config["pricing"],fee:"0.000001"}}))
        self.assertFalse(hosted.check_free({**config,"id":"other/paid"}))
    def test_dotenv_precedence_and_fallback(self):
        with TemporaryDirectory() as folder, mock.patch.dict("os.environ",{"OPENROUTER_API_KEY":"fallback"}):
            path=Path(folder)/".env"
            self.assertEqual(hosted.get_key(path),"fallback")
            path.write_text("# comment\nOPENROUTER_API_KEY=\n",encoding="utf8")
            self.assertEqual(hosted.get_key(path),"fallback")
            path.write_text("OPENROUTER_API_KEY='demo'\n",encoding="utf-8-sig")
            self.assertEqual(hosted.get_key(path),"demo")
    def test_repair_has_no_access_to_hidden_words(self):
        text=[[("Rocha","NNP"),("General","NN")]]
        self.assertEqual(recover('{"picks":["General Rocha","Rio","Invisible"]}',text),["ROCHA"])
        self.assertEqual(recover('{"picks":["Not Visible"]}',text),[])


    def test_provider_keys_are_isolated(self):
        with TemporaryDirectory() as folder, mock.patch.dict("os.environ",{"GROK_API_KEY":"","OPENROUTER_API_KEY":""}):
            path=Path(folder)/".env"
            path.write_text("GROK_API_KEY=example-grok",encoding="utf8")
            self.assertEqual(hosted.get_grok_key(path),"example-grok")
            self.assertFalse(hosted.get_key(path))
            path.write_text("OPENROUTER_API_KEY=example-router",encoding="utf8")
            self.assertFalse(hosted.get_grok_key(path))
            self.assertEqual(hosted.get_key(path),"example-router")
