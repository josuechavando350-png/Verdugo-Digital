import unittest
from verdugo.common import VerdugoError
from verdugo.mcp import invoke,tool_definitions


class StudioRequest(unittest.TestCase):
    def test_read_only_preview(self):
        entry=next(d for d in tool_definitions() if d["name"]=="verdugo_3d_preview")
        self.assertTrue(entry["annotations"]["readOnlyHint"])
        self.assertFalse(entry["annotations"]["openWorldHint"])
        self.assertFalse(entry["inputSchema"]["additionalProperties"])
        for form,count in [("U",8),("L",6),("barra",4),("escalón",8)]:
            result=invoke(None,entry["name"],{"request":"Casa en "+form+" de 22,4 por 10 m con 3 pisos"})
            self.assertFalse(result["executed"])
            self.assertEqual(result["building"]["width"],22.4)
            self.assertEqual(len(result["building"]["outline"]),count)

    def test_no_commands_or_external_inputs(self):
        valid="Edificio en U de 23 x 12 m con 4 niveles"
        for bad in [{"request":valid,"execute":True},{"request":valid+" ../file"},{"request":valid+"; export"},
                    {"request":valid.replace("23","60")},{"request":None},{"request":"https://example.org"}]:
            with self.assertRaises(VerdugoError):
                invoke(None,"verdugo_3d_preview",bad)
