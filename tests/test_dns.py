import struct
import unittest

from arce_rede import dns_bench


class TestDns(unittest.TestCase):
    def test_pacote_de_consulta(self):
        pacote = dns_bench.montar_consulta("steampowered.com", 0x1234)
        self.assertEqual(struct.unpack(">H", pacote[:2])[0], 0x1234)
        self.assertIn(b"\x0csteampowered\x03com\x00", pacote)
        self.assertTrue(pacote.endswith(b"\x00\x01\x00\x01"))

    def test_ordenacao_poe_instaveis_no_fim(self):
        r = dns_bench.ordenar([
            {"nome": "A", "mediana_ms": 5, "falhas_pct": 30},
            {"nome": "B", "mediana_ms": 20, "falhas_pct": 0},
            {"nome": "C", "mediana_ms": 10, "falhas_pct": 0},
            {"nome": "D", "mediana_ms": None, "falhas_pct": 100},
        ])
        self.assertEqual([x["nome"] for x in r], ["C", "B", "A", "D"])


if __name__ == "__main__":
    unittest.main()
