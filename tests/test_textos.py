"""Idioma: o relatório segue o idioma do app (pt/en/es) e nunca fica faltando texto."""

import json
import re
import string
import unittest
from pathlib import Path

from arce_rede import analise, relatorio, textos

EXEMPLO = Path(__file__).resolve().parent.parent / "exemplos" / "wifi_bufferbloat.json"


def _marcadores(modelo: str) -> set[str]:
    return {nome for _, nome, _, _ in string.Formatter().parse(modelo) if nome}


class TestCatalogoCompleto(unittest.TestCase):
    """Trava para quem editar textos: faltou idioma ou marcador diferente = reprova."""

    def _conferir(self, tabela, nome):
        for chave, por_idioma in tabela.items():
            self.assertEqual(set(por_idioma), set(textos.IDIOMAS), f"{nome}[{chave}] sem algum idioma")
            refs = {i: por_idioma[i] if isinstance(por_idioma[i], str) else "".join(por_idioma[i])
                    for i in textos.IDIOMAS}
            base = _marcadores(refs["pt"])
            for idioma, modelo in refs.items():
                self.assertEqual(_marcadores(modelo), base,
                                 f"{nome}[{chave}][{idioma}] com marcadores diferentes do PT")

    def test_ui(self):
        self._conferir(textos.UI, "UI")

    def test_achados(self):
        self._conferir(textos.ACHADOS, "ACHADOS")

    def test_vereditos(self):
        self._conferir(textos.VEREDITOS, "VEREDITOS")

    def test_todo_codigo_da_analise_tem_texto(self):
        fonte = Path(analise.__file__).read_text(encoding="utf-8")
        usados = set(re.findall(r'_achado\(\s*"[a-z]+",\s*"[a-z]+",\s*"([a-z0-9_]+)"', fonte))
        usados |= set(re.findall(r'codigo = "([a-z0-9_]+)" if .* else "([a-z0-9_]+)"', fonte)[0])
        usados |= {"casa_lenta_wifi", "casa_lenta_cabo"}
        self.assertTrue(usados)
        self.assertEqual(usados - set(textos.ACHADOS), set())


class TestNormalizarIdioma(unittest.TestCase):
    def test_codigos_variados(self):
        casos = {"pt": "pt", "pt-BR": "pt", "pt_BR": "pt", "Portuguese_Brazil": "pt",
                 "en": "en", "en-US": "en", "English_United States": "en",
                 "es": "es", "es-MX": "es", "Spanish_Argentina": "es", "Español": "es",
                 None: "pt", "": "pt", "fr": "pt", "de-DE": "pt"}
        for entrada, esperado in casos.items():
            self.assertEqual(textos.normalizar_idioma(entrada), esperado, entrada)

    def test_numeros_no_padrao_do_idioma(self):
        self.assertEqual(textos.numero(4.5, "pt"), "4,5")
        self.assertEqual(textos.numero(4.5, "es"), "4,5")
        self.assertEqual(textos.numero(4.5, "en"), "4.5")
        self.assertEqual(textos.numero(500.0, "en"), "500")
        self.assertEqual(textos.numero("1.1.1.1", "pt"), "1.1.1.1")  # IP não vira vírgula


class TestRelatorioNoIdiomaDoApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.medicoes = json.loads(EXEMPLO.read_text(encoding="utf-8"))["medicoes"]
        cls.resultado = analise.analisar(cls.medicoes)

    def test_cada_idioma_sai_no_seu_idioma(self):
        pt = relatorio.gerar(self.medicoes, self.resultado, "pt")
        en = relatorio.gerar(self.medicoes, self.resultado, "en")
        es = relatorio.gerar(self.medicoes, self.resultado, "es")
        self.assertIn("ONDE ESTÁ O PROBLEMA: DENTRO DA CASA", pt)
        self.assertIn("WHERE THE PROBLEM IS: INSIDE YOUR HOME", en)
        self.assertIn("DÓNDE ESTÁ EL PROBLEMA: DENTRO DE TU CASA", es)
        self.assertIn("Conectado na rede 2,4 GHz", pt)
        self.assertIn("Connected to the 2.4 GHz network", en)
        self.assertIn("Conectado a la red de 2,4 GHz", es)
        # nada de português vazando no inglês/espanhol
        for vazamento in ("O que fazer", "Conexão", "operadora", "roteador"):
            self.assertNotIn(vazamento, en)
            self.assertNotIn(vazamento, es)

    def test_trocar_idioma_nao_muda_o_diagnostico(self):
        """O app troca de idioma → só re-renderiza; achados e veredito são os mesmos."""
        antes = json.dumps(self.resultado, sort_keys=True)
        for idioma in ("es", "en", "pt"):
            tela = textos.traduzir_resultado(self.resultado, idioma)
            self.assertEqual(tela["idioma"], idioma)
            self.assertEqual([a["codigo"] for a in tela["achados"]],
                             [a["codigo"] for a in self.resultado["achados"]])
        self.assertEqual(json.dumps(self.resultado, sort_keys=True), antes)

    def test_direcao_do_bufferbloat_traduzida(self):
        en = relatorio.gerar(self.medicoes, self.resultado, "en")
        es = relatorio.gerar(self.medicoes, self.resultado, "es")
        self.assertIn("Bufferbloat while uploading", en)
        self.assertIn("Bufferbloat subiendo", es)

    def test_todos_os_achados_renderizam_nos_3_idiomas(self):
        params = {"link": 100, "plano": 500, "valor": "100 Mbps", "nome": "EEE", "sinal": 40,
                  "taxa": 144.4, "real": 86, "mediana": 4.5, "jitter": 3.2, "perda": 1.5,
                  "limite": 2, "acrescimo": 25, "direcao": "upload", "nota": "D", "down": 90,
                  "servidor": "1.1.1.1", "atual_ms": 30, "melhor_ms": 8}
        for codigo in textos.ACHADOS:
            for idioma in textos.IDIOMAS:
                txt = textos.texto_achado({"codigo": codigo, "params": params}, idioma)
                self.assertTrue(txt["titulo"])
                self.assertNotIn("{", txt["titulo"] + txt["explicacao"] + txt["solucao"])

    def test_progresso_no_idioma(self):
        self.assertTrue(textos.t("passo_4", "es", direcao="upload").endswith("(subiendo)..."))
        self.assertIn("samples", textos.t("passo_3", "en", n=15))


if __name__ == "__main__":
    unittest.main()
