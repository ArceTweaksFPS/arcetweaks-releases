"""Relatório em texto para o usuário final (o app visual usará os mesmos dados)."""

from __future__ import annotations

ICONES = {"problema": "[X]", "atencao": "[!]", "ok": "[OK]"}
LOCAIS = {"casa": "DENTRO DA CASA", "provedor": "NA OPERADORA",
          "ambos": "NA CASA E NA OPERADORA", "nenhum": "NENHUM PROBLEMA GRAVE",
          "inconclusivo": "INCONCLUSIVO"}


def _linha_ping(rotulo: str, p: dict | None) -> str:
    if not p or p.get("mediana_ms") is None:
        return f"  {rotulo:<28} sem resposta"
    return (f"  {rotulo:<28} {p['mediana_ms']:>6} ms   variação {p['jitter_ms']:>5} ms"
            f"   perda {p['perda_pct']:>4}%")


def gerar(medicoes: dict, resultado: dict) -> str:
    info = medicoes.get("info") or {}
    v = resultado["veredito"]
    linhas = ["=" * 64, "  ArceTweaks — Diagnóstico de Rede", "=" * 64, ""]

    conexao = {"cabo": "Cabo", "wifi": "Wi-Fi"}.get(info.get("conexao"), "Desconhecida")
    linhas.append(f"Conexão: {conexao} — {info.get('descricao') or '?'}")
    if info.get("velocidade_link_mbps"):
        linhas.append(f"Velocidade do link: {info['velocidade_link_mbps']} Mbps")
    w = info.get("wifi") or {}
    if w:
        linhas.append(f"Wi-Fi: {w.get('banda_ghz', '?')} GHz, canal {w.get('canal', '?')}, "
                      f"sinal {w.get('sinal_pct', '?')}%, {w.get('padrao', '?')}")
    vel = medicoes.get("velocidade") or {}
    if vel.get("download_mbps"):
        linhas.append(f"Velocidade medida: {vel['download_mbps']} Mbps download / "
                      f"{vel.get('upload_mbps') or '?'} Mbps upload"
                      + (f" (plano: {medicoes['plano_mbps']:g})" if medicoes.get("plano_mbps") else ""))
    linhas.append("")

    pings = medicoes.get("ping") or {}
    for fase, titulo in (("ocioso", "Rede parada"), ("download", "Rede cheia (download)"),
                         ("upload", "Rede cheia (upload)")):
        if fase not in pings:
            continue
        linhas.append(f"Latência — {titulo}:")
        linhas.append(_linha_ping("PC → roteador (casa)", pings[fase].get("roteador")))
        linhas.append(_linha_ping("→ 1º equip. operadora", pings[fase].get("provedor")))
        linhas.append(_linha_ping("→ internet", pings[fase].get("internet")))
        linhas.append("")

    dns = medicoes.get("dns") or []
    if dns:
        linhas.append("DNS (do mais rápido ao mais lento):")
        for d in dns:
            marca = "  <- atual" if d.get("atual") else ""
            med = f"{d['mediana_ms']} ms" if d["mediana_ms"] is not None else "sem resposta"
            linhas.append(f"  {d['nome']:<12} {d['servidor']:<16} {med:>10}   falhas {d['falhas_pct']}%{marca}")
        linhas.append("")

    linhas += ["-" * 64, f"ONDE ESTÁ O PROBLEMA: {LOCAIS[v['local']]}", v["resumo"], "-" * 64, ""]

    for a in resultado["achados"]:
        linhas.append(f"{ICONES[a['nivel']]} {a['titulo']}")
        if a["nivel"] != "ok" and a["explicacao"]:
            linhas.append(f"     {a['explicacao']}")
        if a.get("solucao"):
            linhas.append(f"     >> O que fazer: {a['solucao']}")
        linhas.append("")
    return "\n".join(linhas)
