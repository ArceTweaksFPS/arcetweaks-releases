"""Executa o diagnóstico completo:  python -m arce_rede --plano 500 --idioma es

Dentro do ArceTweaksFPS use as funções diretamente (ver docs/INTEGRACAO_IDIOMA.md):
    medicoes  = diagnosticar(plano, idioma=idioma_atual, log=callback_da_tela)
    resultado = analise.analisar(medicoes)
    tela      = textos.traduzir_resultado(resultado, idioma_atual)   # refazer ao trocar idioma
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from . import analise, carga, coleta, dns_bench, relatorio, textos


def _pingar_trechos(alvos: dict[str, str | None], amostras: int) -> dict:
    """Pinga roteador, operadora e internet AO MESMO TEMPO (mesmo momento = comparação justa)."""
    with ThreadPoolExecutor(max_workers=3) as ex:
        futuros = {nome: ex.submit(coleta.ping, host, amostras)
                   for nome, host in alvos.items() if host}
        return {nome: f.result() for nome, f in futuros.items()}


def diagnosticar(plano: float | None = None, alvo: str = "1.1.1.1", rapido: bool = False,
                 amostras: int = 15, idioma: str = "pt", log=print) -> dict:
    """Mede tudo. As mensagens de progresso saem no idioma pedido.
    O resultado guarda só números/códigos — não depende de idioma."""
    def passo(chave, **p):
        log(textos.t(chave, idioma, **p))

    passo("passo_1")
    info = coleta.info_rede()

    passo("passo_2")
    trechos = coleta.separar_trechos(coleta.rota(alvo))
    alvos = {"roteador": info.get("gateway") or (trechos["saltos_casa"] or [None])[0],
             "provedor": trechos["salto_provedor"],
             "internet": alvo}

    passo("passo_3", n=amostras)
    pings = {"ocioso": _pingar_trechos(alvos, amostras)}
    velocidade = {}

    if not rapido:
        for direcao in ("download", "upload"):
            passo("passo_4", direcao=direcao)
            c = carga.gerar_carga(direcao, segundos=amostras + 5)
            time.sleep(2)  # deixa a carga encher a fila antes de medir
            pings[direcao] = _pingar_trechos(alvos, amostras)
            velocidade[f"{direcao}_mbps"] = c["terminar"]()

    passo("passo_5")
    dns = dns_bench.comparar(info.get("dns_atuais") or [])

    return {"versao": 1, "data": time.strftime("%Y-%m-%d %H:%M:%S"),
            "plano_mbps": plano, "alvo": alvo, "info": info, "trechos": trechos,
            "ping": pings, "velocidade": velocidade, "dns": dns}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="arce_rede", description="Diagnóstico de rede para jogos (só leitura).")
    p.add_argument("--plano", type=float, help="velocidade contratada em Mbps (ex.: 500)")
    p.add_argument("--idioma", help="pt, en ou es (padrão: idioma do Windows)")
    p.add_argument("--alvo", default="1.1.1.1", help="host para medir a internet (ex.: IP do servidor do jogo)")
    p.add_argument("--rapido", action="store_true", help="pula o teste com a rede cheia (~1 min a menos)")
    p.add_argument("--amostras", type=int, default=15, help="pings por medição (padrão 15)")
    p.add_argument("--json", metavar="ARQUIVO", help="salva medições e diagnóstico em JSON")
    p.add_argument("--analisar", metavar="ARQUIVO", help="só reanalisa um JSON salvo, sem medir")
    a = p.parse_args(argv)

    idioma = textos.normalizar_idioma(a.idioma) if a.idioma else textos.idioma_do_sistema()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if a.analisar:
        with open(a.analisar, encoding="utf-8") as f:
            medicoes = json.load(f)["medicoes"]
    else:
        medicoes = diagnosticar(a.plano, a.alvo, a.rapido, a.amostras, idioma=idioma)

    resultado = analise.analisar(medicoes)
    print()
    print(relatorio.gerar(medicoes, resultado, idioma))

    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"medicoes": medicoes, "diagnostico": resultado}, f, ensure_ascii=False, indent=2)
        print(textos.t("salvo_em", idioma, arquivo=a.json))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
