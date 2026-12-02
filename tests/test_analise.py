"""Cenários reais de cliente: o diagnóstico aponta o lugar certo?"""

import unittest

from arce_rede import analise


def p(mediana, jitter=0.5, perda=0.0):
    return {"mediana_ms": mediana, "jitter_ms": jitter, "perda_pct": perda, "pior_ms": mediana}


def cenario(**extra):
    base = {
        "plano_mbps": 500,
        "info": {"conexao": "cabo", "velocidade_link_mbps": 1000, "avancado": {}},
        "trechos": {"nat_duplo": False},
        "ping": {
            "ocioso": {"roteador": p(0.5), "provedor": p(3), "internet": p(8)},
            "download": {"roteador": p(0.6), "provedor": p(4), "internet": p(10)},
            "upload": {"roteador": p(0.6), "provedor": p(4), "internet": p(11)},
        },
        "velocidade": {"download_mbps": 480, "upload_mbps": 240},
        "dns": [],
    }
    base.update(extra)
    return base


def codigos(resultado):
    return {a["codigo"] for a in resultado["achados"]}


def areas_com_problema(resultado):
    return {a["area"] for a in resultado["achados"] if a["nivel"] == "problema"}


class TestCenarios(unittest.TestCase):
    def test_rede_saudavel(self):
        r = analise.analisar(cenario())
        self.assertEqual(r["veredito"]["local"], "nenhum")
        self.assertEqual(areas_com_problema(r), set())

    def test_cabo_em_100mbps_com_plano_de_500(self):
        c = cenario(info={"conexao": "cabo", "velocidade_link_mbps": 100, "avancado": {}},
                    velocidade={"download_mbps": 94})
        r = analise.analisar(c)
        self.assertIn("cabo", areas_com_problema(r))
        self.assertEqual(r["veredito"]["local"], "casa")
        # a velocidade baixa deve ser atribuída ao cabo, não à operadora
        velocidade = [a for a in r["achados"] if a["codigo"].startswith("velocidade_baixa")][0]
        self.assertEqual(velocidade["codigo"], "velocidade_baixa_casa")
        self.assertEqual(velocidade["area"], "cabo")

    def test_wifi_24ghz_sinal_fraco(self):
        info = {"conexao": "wifi", "avancado": {},
                "wifi": {"banda_ghz": 2.4, "sinal_pct": 40, "rx_mbps": 72, "tx_mbps": 65}}
        ping = cenario()["ping"]
        ping["ocioso"]["roteador"] = p(12, jitter=9, perda=3)
        r = analise.analisar(cenario(info=info, ping=ping))
        self.assertEqual(areas_com_problema(r), {"wifi"})
        self.assertEqual(r["veredito"]["local"], "casa")

    def test_problema_na_operadora(self):
        ping = cenario()["ping"]
        ping["ocioso"]["provedor"] = p(35)
        ping["ocioso"]["internet"] = p(40, jitter=18, perda=4)
        r = analise.analisar(cenario(ping=ping))
        self.assertEqual(areas_com_problema(r), {"provedor"})
        self.assertEqual(r["veredito"]["local"], "provedor")

    def test_perda_na_internet_com_casa_ruim_nao_culpa_operadora(self):
        ping = cenario()["ping"]
        ping["ocioso"]["roteador"] = p(5, jitter=6, perda=5)
        ping["ocioso"]["internet"] = p(20, jitter=12, perda=5)
        r = analise.analisar(cenario(ping=ping))
        self.assertNotIn("provedor", areas_com_problema(r))
        self.assertEqual(r["veredito"]["local"], "casa")

    def test_bufferbloat_na_fila_do_roteador(self):
        ping = cenario()["ping"]
        ping["download"]["internet"] = p(120)
        r = analise.analisar(cenario(ping=ping))
        bloat = [a for a in r["achados"] if a["area"] == "bufferbloat" and a["nivel"] == "problema"]
        self.assertEqual(len(bloat), 1)
        self.assertEqual(bloat[0]["params"]["nota"], "D")
        self.assertEqual(bloat[0]["codigo"], "bufferbloat_roteador")
        self.assertEqual(r["veredito"]["local"], "casa")

    def test_bufferbloat_no_wifi(self):
        ping = cenario()["ping"]
        ping["upload"]["roteador"] = p(80)
        ping["upload"]["internet"] = p(95)
        r = analise.analisar(cenario(ping=ping))
        bloat = [a for a in r["achados"] if a["area"] == "bufferbloat" and a["nivel"] == "problema"][0]
        self.assertEqual(bloat["codigo"], "bufferbloat_interno")

    def test_economia_de_energia_na_placa(self):
        info = {"conexao": "cabo", "velocidade_link_mbps": 1000,
                "avancado": {"Energy-Efficient Ethernet": "Enabled", "Green Ethernet": "Disabled",
                             "Speed & Duplex": "100 Mbps Full Duplex"}}
        r = analise.analisar(cenario(info=info))
        economia = [a["params"]["nome"] for a in r["achados"] if a["codigo"] == "placa_economia"]
        self.assertEqual(economia, ["Energy-Efficient Ethernet"])  # Green Ethernet está desligado
        self.assertIn("placa_duplex_fixo", codigos(r))

    def test_nat_duplo(self):
        r = analise.analisar(cenario(trechos={"nat_duplo": True}))
        self.assertIn("nat_duplo", codigos(r))

    def test_dns_recomenda_troca_so_se_valer_a_pena(self):
        dns = [
            {"nome": "Cloudflare", "servidor": "1.1.1.1", "mediana_ms": 6, "falhas_pct": 0, "atual": False},
            {"nome": "Atual", "servidor": "192.168.0.1", "mediana_ms": 30, "falhas_pct": 0, "atual": True},
        ]
        r = analise.analisar(cenario(dns=dns))
        trocar = [a for a in r["achados"] if a["codigo"] == "dns_trocar"]
        self.assertEqual(trocar[0]["params"]["nome"], "Cloudflare")
        dns[1]["mediana_ms"] = 8
        dns.sort(key=lambda d: d["mediana_ms"])
        r = analise.analisar(cenario(dns=dns))
        self.assertIn("dns_ok", codigos(r))

    def test_sem_medicao_e_inconclusivo(self):
        vazio = {"mediana_ms": None, "jitter_ms": None, "perda_pct": 100.0}
        c = cenario(ping={"ocioso": {"roteador": vazio, "internet": vazio}}, velocidade={})
        r = analise.analisar(c)
        self.assertEqual(r["veredito"]["local"], "inconclusivo")

    def test_nota_bufferbloat(self):
        self.assertEqual([analise.nota_bufferbloat(x) for x in (2, 20, 50, 150, 300)],
                         ["A", "B", "C", "D", "F"])


if __name__ == "__main__":
    unittest.main()
