"""Relatório em texto no idioma do app (o app visual usa textos.traduzir_resultado)."""

from __future__ import annotations

from .textos import normalizar_idioma, numero, t, texto_achado, texto_veredito

ICONES = {"problema": "[X]", "atencao": "[!]", "ok": "[OK]"}


def _linha_ping(chave: str, p: dict | None, idioma: str) -> str:
    rotulo = t(chave, idioma)
    if not p or p.get("mediana_ms") is None:
        return f"  {rotulo:<28} {t('sem_resposta', idioma)}"
    return (f"  {rotulo:<28} {numero(p['mediana_ms'], idioma):>6} ms   "
            f"{t('variacao', idioma)} {numero(p['jitter_ms'], idioma):>5} ms   "
            f"{t('perda', idioma)} {numero(p['perda_pct'], idioma):>4}%")


def gerar(medicoes: dict, resultado: dict, idioma: str = "pt") -> str:
    """Pode ser chamado de novo a qualquer momento com outro idioma — não mede nada."""
    idioma = normalizar_idioma(idioma)
    info = medicoes.get("info") or {}
    linhas = ["=" * 64, f"  {t('titulo', idioma)}", "=" * 64, ""]

    tipo = info.get("conexao") if info.get("conexao") in ("cabo", "wifi") else "desconhecida"
    linhas.append(f"{t('conexao', idioma)}: {t(tipo, idioma)} — {info.get('descricao') or '?'}")
    if info.get("velocidade_link_mbps"):
        linhas.append(t("velocidade_link", idioma, link=info["velocidade_link_mbps"]))
    w = info.get("wifi") or {}
    if w:
        linhas.append(t("linha_wifi", idioma, banda=w.get("banda_ghz", "?"), canal=w.get("canal", "?"),
                        sinal=w.get("sinal_pct", "?"), padrao=w.get("padrao", "?")))
    vel = medicoes.get("velocidade") or {}
    if vel.get("download_mbps"):
        texto = t("velocidade_medida", idioma, down=vel["download_mbps"], up=vel.get("upload_mbps") or "?")
        if medicoes.get("plano_mbps"):
            texto += t("plano", idioma, plano=medicoes["plano_mbps"])
        linhas.append(texto)
    linhas.append("")

    pings = medicoes.get("ping") or {}
    for fase in ("ocioso", "download", "upload"):
        if fase not in pings:
            continue
        linhas.append(t(f"fase_{fase}", idioma) + ":")
        for trecho in ("roteador", "provedor", "internet"):
            linhas.append(_linha_ping(f"trecho_{trecho}", pings[fase].get(trecho), idioma))
        linhas.append("")

    dns = medicoes.get("dns") or []
    if dns:
        linhas.append(t("dns_titulo", idioma))
        for d in dns:
            nome = t("dns_atual", idioma).capitalize() if d.get("atual") else d["nome"]
            marca = f"  <- {t('dns_atual', idioma)}" if d.get("atual") else ""
            med = (f"{numero(d['mediana_ms'], idioma)} ms" if d["mediana_ms"] is not None
                   else t("sem_resposta", idioma))
            linhas.append(f"  {nome:<12} {d['servidor']:<16} {med:>12}   "
                          f"{t('falhas', idioma)} {numero(d['falhas_pct'], idioma)}%{marca}")
        linhas.append("")

    v = texto_veredito(resultado["veredito"], idioma)
    linhas += ["-" * 64, f"{t('onde_problema', idioma)}: {v['rotulo']}", v["resumo"], "-" * 64, ""]

    for a in resultado["achados"]:
        txt = texto_achado(a, idioma)
        linhas.append(f"{ICONES[a['nivel']]} {txt['titulo']}")
        if a["nivel"] != "ok" and txt["explicacao"]:
            linhas.append(f"     {txt['explicacao']}")
        if txt["solucao"]:
            linhas.append(f"     >> {t('o_que_fazer', idioma)}: {txt['solucao']}")
        linhas.append("")
    return "\n".join(linhas)
