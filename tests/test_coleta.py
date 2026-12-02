"""Leitura das saídas dos comandos do Windows (PT-BR e EN) e Linux."""

import json
import unittest

from arce_rede import coleta

PING_WIN_PT = """
Disparando 192.168.0.1 com 32 bytes de dados:
Resposta de 192.168.0.1: bytes=32 tempo=1ms TTL=64
Resposta de 192.168.0.1: bytes=32 tempo<1ms TTL=64
Esgotado o tempo limite do pedido.
Resposta de 192.168.0.1: bytes=32 tempo=3ms TTL=64

Estatísticas do Ping para 192.168.0.1:
    Pacotes: Enviados = 4, Recebidos = 3, Perdidos = 1 (25% de perda),
Aproximar um número redondo de vezes em milissegundos:
    Mínimo = 0ms, Máximo = 3ms, Média = 1ms
"""

PING_WIN_EN = """
Reply from 1.1.1.1: bytes=32 time=12ms TTL=57
Reply from 1.1.1.1: bytes=32 time=14ms TTL=57
    Minimum = 12ms, Maximum = 14ms, Average = 13ms
"""

PING_LINUX = """
64 bytes from 1.1.1.1: icmp_seq=1 ttl=57 time=12.3 ms
64 bytes from 1.1.1.1: icmp_seq=2 ttl=57 time=11.9 ms
rtt min/avg/max/mdev = 11.9/12.1/12.3/0.2 ms
"""

TRACERT_PT = """
Rastreando a rota para one.one.one.one [1.1.1.1]
com no máximo 8 saltos:

  1    <1 ms    <1 ms    <1 ms  192.168.7.1
  2     1 ms     1 ms     1 ms  192.168.1.1
  3     *        *        *     Esgotado o tempo limite do pedido.
  4     4 ms     3 ms     4 ms  100.70.12.1
  5     5 ms     5 ms     5 ms  187.50.1.9

Rastreamento concluído.
"""

TRACEROUTE_LINUX = """traceroute to 1.1.1.1 (1.1.1.1), 8 hops max
 1  192.168.0.1  0.512 ms
 2  10.20.0.1  3.100 ms
 3  *
 4  200.1.2.3  5.000 ms
"""

NETSH_PT = """
Há 1 interface no sistema:

    Nome                   : Wi-Fi
    Descrição              : Intel(R) Wi-Fi 6 AX201 160MHz
    Estado                 : conectado
    SSID                   : CasaNet
    BSSID                  : aa:bb:cc:dd:ee:ff
    Tipo de rede           : Infraestrutura
    Tipo de rádio          : 802.11n
    Autenticação           : WPA2-Personal
    Banda                  : 2,4 GHz
    Canal                  : 6
    Taxa de recepção (Mbps)  : 144,4
    Taxa de transmissão (Mbps) : 130
    Sinal                  : 62%
"""

NETSH_EN_SEM_BANDA = """
    SSID                   : HomeNet
    BSSID                  : aa:bb:cc:dd:ee:ff
    Radio type             : 802.11ax
    Channel                : 44
    Receive rate (Mbps)    : 1201
    Transmit rate (Mbps)   : 1201
    Signal                 : 95%
"""


class TestPing(unittest.TestCase):
    def test_windows_pt_ignora_resumo_e_trata_menor_que_1ms(self):
        self.assertEqual(coleta.parse_ping(PING_WIN_PT), [1.0, 0.5, 3.0])

    def test_windows_en(self):
        self.assertEqual(coleta.parse_ping(PING_WIN_EN), [12.0, 14.0])

    def test_linux(self):
        self.assertEqual(coleta.parse_ping(PING_LINUX), [12.3, 11.9])

    def test_resumo_calcula_perda_e_jitter(self):
        r = coleta.resumir_ping("x", [10, 20, 10, 20], 5)
        self.assertEqual(r["perda_pct"], 20.0)
        self.assertEqual(r["jitter_ms"], 10.0)
        self.assertEqual(r["mediana_ms"], 15.0)

    def test_resumo_sem_resposta(self):
        r = coleta.resumir_ping("x", [], 5)
        self.assertIsNone(r["mediana_ms"])
        self.assertEqual(r["perda_pct"], 100.0)


class TestRota(unittest.TestCase):
    def test_tracert_pt_com_nat_duplo_e_cgnat(self):
        saltos = coleta.parse_traceroute(TRACERT_PT)
        self.assertEqual(saltos, ["192.168.7.1", "192.168.1.1", None, "100.70.12.1", "187.50.1.9"])
        t = coleta.separar_trechos(saltos)
        self.assertEqual(t["saltos_casa"], ["192.168.7.1", "192.168.1.1"])
        self.assertEqual(t["salto_provedor"], "100.70.12.1")  # CGNAT é da operadora
        self.assertTrue(t["nat_duplo"])

    def test_traceroute_linux(self):
        saltos = coleta.parse_traceroute(TRACEROUTE_LINUX)
        self.assertEqual(saltos, ["192.168.0.1", "10.20.0.1", None, "200.1.2.3"])
        t = coleta.separar_trechos(saltos)
        self.assertFalse(t["nat_duplo"])


class TestWifi(unittest.TestCase):
    def test_netsh_portugues(self):
        w = coleta.parse_netsh_wlan(NETSH_PT)
        self.assertEqual(w["ssid"], "CasaNet")
        self.assertEqual(w["padrao"], "802.11n")
        self.assertEqual(w["banda_ghz"], 2.4)
        self.assertEqual(w["canal"], 6)
        self.assertEqual(w["rx_mbps"], 144.4)
        self.assertEqual(w["tx_mbps"], 130.0)
        self.assertEqual(w["sinal_pct"], 62.0)

    def test_netsh_ingles_deduz_banda_pelo_canal(self):
        w = coleta.parse_netsh_wlan(NETSH_EN_SEM_BANDA)
        self.assertEqual(w["ssid"], "HomeNet")
        self.assertEqual(w["banda_ghz"], 5.0)
        self.assertEqual(w["sinal_pct"], 95.0)


class TestInfoWindows(unittest.TestCase):
    def test_powershell_json(self):
        saida = json.dumps({
            "gateway": "192.168.0.1", "adaptador": "Ethernet",
            "descricao": "Realtek PCIe GbE Family Controller",
            "velocidade_bps": 100000000, "tipo_midia": "802.3",
            "driver_versao": "10.1.0", "dns": ["192.168.0.1"],
            "avancado": [{"DisplayName": "Energy-Efficient Ethernet", "DisplayValue": "Enabled"}],
        })
        i = coleta.parse_info_windows(saida)
        self.assertEqual(i["conexao"], "cabo")
        self.assertEqual(i["velocidade_link_mbps"], 100)
        self.assertEqual(i["avancado"]["Energy-Efficient Ethernet"], "Enabled")

    def test_json_invalido(self):
        self.assertEqual(coleta.parse_info_windows("lixo"), {})


if __name__ == "__main__":
    unittest.main()
