"""Executa o diagnóstico completo:  python -m arce_rede --plano 500"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from . import analise, carga, coleta, dns_bench, relatorio


def _pingar_trechos(alvos: dict[str, str | None], amostras: int) -> dict:
    """Pinga roteador, operadora e internet AO MESMO TEMPO (mesmo momento = comparação justa)."""
    with ThreadPoolExecutor(max_workers=3) as ex:
        futuros = {nome: ex.submit(coleta.ping, host, amostras)
                   for nome, host in alvos.items() if host}
        return {nome: f.result() for nome, f in futuros.items()}


def diagnosticar(plano: float | None, alvo: str, rapido: bool, amostras: int, log=print) -> dict:
    log("1/5  Lendo a placa de rede e a conexão...")
    info = coleta.info_rede()

    log("2/5  Mapeando o caminho até a internet (casa → operadora)...")
    trechos = coleta.separar_trechos(coleta.rota(alvo))
    alvos = {"roteador": info.get("gateway") or (trechos["saltos_casa"] or [None])[0],
             "provedor": trechos["salto_provedor"],
             "internet": alvo}

    log(f"3/5  Medindo a latência com a rede parada ({amostras} amostras)...")
    pings = {"ocioso": _pingar_trechos(alvos, amostras)}
    velocidade = {}

    if not rapido:
        for direcao in ("download", "upload"):
            log(f"4/5  Medindo a latência com a rede cheia ({direcao})...")
            c = carga.gerar_carga(direcao, segundos=amostras + 5)
            time.sleep(2)  # deixa a carga encher a fila antes de medir
            pings[direcao] = _pingar_trechos(alvos, amostras)
            velocidade[f"{direcao}_mbps"] = c["terminar"]()

    log("5/5  Comparando servidores DNS...")
    dns = dns_bench.comparar(info.get("dns_atuais") or [])

    return {"versao": 1, "data": time.strftime("%Y-%m-%d %H:%M:%S"),
            "plano_mbps": plano, "alvo": alvo, "info": info, "trechos": trechos,
            "ping": pings, "velocidade": velocidade, "dns": dns}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="arce_rede", description="Diagnóstico de rede para jogos (só leitura).")
    p.add_argument("--plano", type=float, help="velocidade contratada em Mbps (ex.: 500)")
    p.add_argument("--alvo", default="1.1.1.1", help="host para medir a internet (ex.: IP do servidor do jogo)")
    p.add_argument("--rapido", action="store_true", help="pula o teste com a rede cheia (~1 min a menos)")
    p.add_argument("--amostras", type=int, default=15, help="pings por medição (padrão 15)")
    p.add_argument("--json", metavar="ARQUIVO", help="salva medições e diagnóstico em JSON")
    p.add_argument("--analisar", metavar="ARQUIVO", help="só reanalisa um JSON salvo, sem medir")
    a = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if a.analisar:
        with open(a.analisar, encoding="utf-8") as f:
            medicoes = json.load(f)["medicoes"]
    else:
        medicoes = diagnosticar(a.plano, a.alvo, a.rapido, a.amostras)

    resultado = analise.analisar(medicoes)
    print()
    print(relatorio.gerar(medicoes, resultado))

    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"medicoes": medicoes, "diagnostico": resultado}, f, ensure_ascii=False, indent=2)
        print(f"Relatório salvo em {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
