"""Textos do módulo de rede em Português, Inglês e Espanhol.

Mesmos códigos de idioma do ArceTweaksFPS (arce/i18n.py): "pt", "en", "es".
O app principal passa o idioma ATUAL dele; se o usuário trocar o idioma,
basta gerar o relatório de novo — o diagnóstico guardado é o mesmo.

Regras para quem for editar:
- Toda chave precisa existir nos 3 idiomas, com os MESMOS {marcadores}
  (o teste tests/test_textos.py reprova se faltar algum).
- Números chegam já formatados no padrão do idioma (4,5 em PT/ES; 4.5 em EN).
"""

from __future__ import annotations

import locale
import os

IDIOMAS = ("pt", "en", "es")
PADRAO = "pt"

_APELIDOS = {
    "portuguese": "pt", "portugues": "pt", "português": "pt", "brazil": "pt",
    "english": "en", "ingles": "en", "inglés": "en", "inglês": "en",
    "spanish": "es", "espanol": "es", "español": "es", "espanhol": "es",
}


def normalizar_idioma(codigo: str | None) -> str:
    """Aceita 'pt', 'pt-BR', 'pt_BR', 'en-US', 'es_MX', 'Portuguese_Brazil'... → 'pt'/'en'/'es'."""
    if not codigo:
        return PADRAO
    c = str(codigo).strip().lower()
    for nome, idioma in _APELIDOS.items():
        if c.startswith(nome):
            return idioma
    c = c.replace("_", "-").split("-")[0][:2]
    return c if c in IDIOMAS else PADRAO


def idioma_do_sistema() -> str:
    """Usado só quando o módulo roda sozinho (fora do app): idioma do Windows."""
    for valor in (os.environ.get("ARCE_IDIOMA"), _locale_atual(), os.environ.get("LANG")):
        if valor:
            return normalizar_idioma(valor)
    return PADRAO


def _locale_atual() -> str | None:
    try:
        return locale.getlocale()[0]
    except (ValueError, TypeError):
        return None


def numero(valor, idioma: str) -> str:
    """12 → '12'; 4.5 → '4,5' (PT/ES) ou '4.5' (EN)."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return str(valor)
    texto = str(int(valor)) if float(valor).is_integer() else f"{valor:.1f}"
    return texto if idioma == "en" else texto.replace(".", ",")


# ======================================================================= termos

TERMOS = {
    "download": {"pt": "baixando", "en": "downloading", "es": "descargando"},
    "upload": {"pt": "enviando", "en": "uploading", "es": "subiendo"},
}

# ======================================================================= interface / relatório

UI = {
    "titulo": {"pt": "ArceTweaks — Diagnóstico de Rede",
               "en": "ArceTweaks — Network Diagnosis",
               "es": "ArceTweaks — Diagnóstico de Red"},
    "conexao": {"pt": "Conexão", "en": "Connection", "es": "Conexión"},
    "cabo": {"pt": "Cabo", "en": "Ethernet cable", "es": "Cable"},
    "wifi": {"pt": "Wi-Fi", "en": "Wi-Fi", "es": "Wi-Fi"},
    "desconhecida": {"pt": "Desconhecida", "en": "Unknown", "es": "Desconocida"},
    "velocidade_link": {"pt": "Velocidade do link: {link} Mbps",
                        "en": "Link speed: {link} Mbps",
                        "es": "Velocidad del enlace: {link} Mbps"},
    "linha_wifi": {"pt": "Wi-Fi: {banda} GHz, canal {canal}, sinal {sinal}%, {padrao}",
                   "en": "Wi-Fi: {banda} GHz, channel {canal}, signal {sinal}%, {padrao}",
                   "es": "Wi-Fi: {banda} GHz, canal {canal}, señal {sinal}%, {padrao}"},
    "velocidade_medida": {"pt": "Velocidade medida: {down} Mbps download / {up} Mbps upload",
                          "en": "Measured speed: {down} Mbps download / {up} Mbps upload",
                          "es": "Velocidad medida: {down} Mbps de bajada / {up} Mbps de subida"},
    "plano": {"pt": " (plano: {plano} Mbps)", "en": " (plan: {plano} Mbps)",
              "es": " (plan: {plano} Mbps)"},
    "fase_ocioso": {"pt": "Latência — rede parada", "en": "Latency — idle network",
                    "es": "Latencia — red en reposo"},
    "fase_download": {"pt": "Latência — rede cheia (download)",
                      "en": "Latency — busy network (download)",
                      "es": "Latencia — red cargada (descarga)"},
    "fase_upload": {"pt": "Latência — rede cheia (upload)",
                    "en": "Latency — busy network (upload)",
                    "es": "Latencia — red cargada (subida)"},
    "trecho_roteador": {"pt": "PC → roteador (casa)", "en": "PC → router (home)",
                        "es": "PC → router (casa)"},
    "trecho_provedor": {"pt": "→ 1º equip. operadora", "en": "→ ISP first hop",
                        "es": "→ 1.er equipo proveedor"},
    "trecho_internet": {"pt": "→ internet", "en": "→ internet", "es": "→ internet"},
    "sem_resposta": {"pt": "sem resposta", "en": "no reply", "es": "sin respuesta"},
    "variacao": {"pt": "variação", "en": "jitter", "es": "variación"},
    "perda": {"pt": "perda", "en": "loss", "es": "pérdida"},
    "dns_titulo": {"pt": "DNS (do mais rápido ao mais lento):",
                   "en": "DNS (fastest to slowest):",
                   "es": "DNS (del más rápido al más lento):"},
    "dns_atual": {"pt": "atual", "en": "current", "es": "actual"},
    "falhas": {"pt": "falhas", "en": "failures", "es": "fallos"},
    "onde_problema": {"pt": "ONDE ESTÁ O PROBLEMA", "en": "WHERE THE PROBLEM IS",
                      "es": "DÓNDE ESTÁ EL PROBLEMA"},
    "o_que_fazer": {"pt": "O que fazer", "en": "What to do", "es": "Qué hacer"},
    "salvo_em": {"pt": "Relatório salvo em {arquivo}", "en": "Report saved to {arquivo}",
                 "es": "Informe guardado en {arquivo}"},
    # progresso (mostrado enquanto mede)
    "passo_1": {"pt": "1/5  Lendo a placa de rede e a conexão...",
                "en": "1/5  Reading the network adapter and connection...",
                "es": "1/5  Leyendo la tarjeta de red y la conexión..."},
    "passo_2": {"pt": "2/5  Mapeando o caminho até a internet (casa → operadora)...",
                "en": "2/5  Mapping the path to the internet (home → ISP)...",
                "es": "2/5  Trazando el camino hasta internet (casa → proveedor)..."},
    "passo_3": {"pt": "3/5  Medindo a latência com a rede parada ({n} amostras)...",
                "en": "3/5  Measuring latency on an idle network ({n} samples)...",
                "es": "3/5  Midiendo la latencia con la red en reposo ({n} muestras)..."},
    "passo_4": {"pt": "4/5  Medindo a latência com a rede cheia ({direcao})...",
                "en": "4/5  Measuring latency under load ({direcao})...",
                "es": "4/5  Midiendo la latencia con la red cargada ({direcao})..."},
    "passo_5": {"pt": "5/5  Comparando servidores DNS...",
                "en": "5/5  Comparing DNS servers...",
                "es": "5/5  Comparando servidores DNS..."},
}

# ======================================================================= veredito

VEREDITOS = {
    "casa": {
        "pt": ("DENTRO DA CASA", "O lag vem de dentro da sua casa (equipamento, cabo, Wi-Fi ou fila do roteador). A operadora não é a culpada — e isso tem solução sem trocar de plano."),
        "en": ("INSIDE YOUR HOME", "The lag comes from inside your home (equipment, cable, Wi-Fi or the router queue). Your ISP is not to blame — and it can be fixed without changing plans."),
        "es": ("DENTRO DE TU CASA", "El lag viene de dentro de tu casa (equipo, cable, Wi-Fi o la cola del router). Tu proveedor no es el culpable, y tiene solución sin cambiar de plan."),
    },
    "provedor": {
        "pt": ("NA OPERADORA", "Sua rede interna está saudável; o problema aparece depois do roteador, na operadora. Use este relatório ao abrir o chamado."),
        "en": ("AT YOUR ISP", "Your home network is healthy; the problem appears after the router, at your ISP. Use this report when you open a support ticket."),
        "es": ("EN TU PROVEEDOR", "Tu red interna está sana; el problema aparece después del router, en tu proveedor. Usa este informe al abrir el reclamo."),
    },
    "ambos": {
        "pt": ("NA CASA E NA OPERADORA", "Há problemas dentro de casa e na operadora. Resolva primeiro os da casa (dependem de você) e depois acione a operadora com este relatório."),
        "en": ("AT HOME AND AT YOUR ISP", "There are problems both inside your home and at your ISP. Fix the home ones first (they are up to you), then contact your ISP with this report."),
        "es": ("EN CASA Y EN TU PROVEEDOR", "Hay problemas dentro de casa y en tu proveedor. Resuelve primero los de casa (dependen de ti) y luego contacta a tu proveedor con este informe."),
    },
    "nenhum": {
        "pt": ("NENHUM PROBLEMA GRAVE", "Nenhum problema grave encontrado. Veja os pontos de atenção para extrair o máximo."),
        "en": ("NO SERIOUS PROBLEMS", "No serious problems found. Check the warnings to get the most out of your connection."),
        "es": ("NINGÚN PROBLEMA GRAVE", "No se encontraron problemas graves. Revisa los puntos de atención para sacar el máximo provecho."),
    },
    "inconclusivo": {
        "pt": ("INCONCLUSIVO", "Não foi possível medir a latência (o ping foi bloqueado ou a internet caiu). Verifique a conexão e rode de novo."),
        "en": ("INCONCLUSIVE", "Latency could not be measured (ping was blocked or the internet went down). Check your connection and run it again."),
        "es": ("NO CONCLUYENTE", "No se pudo medir la latencia (el ping fue bloqueado o se cayó internet). Revisa la conexión y vuelve a ejecutarlo."),
    },
}

# ======================================================================= achados
# código: {idioma: (título, explicação, o que fazer)}

ACHADOS = {
    "cabo_limita_plano": {
        "pt": ("Conexão de cabo negociada a apenas {link} Mbps",
               "Placas e roteadores modernos ligam a 1000 Mbps. Quando fica em 100 Mbps, quase sempre o cabo é antigo (Cat5), está danificado ou mal crimpado, ou a porta do roteador é de 100 Mbps. Seu plano é de {plano} Mbps, então o cabo está travando sua internet.",
               "Troque por um cabo Cat6 (ou Cat5e) e teste outra porta do roteador. Se continuar em 100 Mbps, a placa de rede ou a porta do roteador é o limite."),
        "en": ("Ethernet link negotiated at only {link} Mbps",
               "Modern adapters and routers link at 1000 Mbps. When it stays at 100 Mbps, the cable is almost always old (Cat5), damaged or badly crimped, or the router port is 100 Mbps only. Your plan is {plano} Mbps, so the cable is holding your internet back.",
               "Replace it with a Cat6 (or Cat5e) cable and try another router port. If it stays at 100 Mbps, the network adapter or the router port is the limit."),
        "es": ("Conexión por cable negociada a solo {link} Mbps",
               "Las tarjetas y routers modernos conectan a 1000 Mbps. Cuando se queda en 100 Mbps, casi siempre el cable es viejo (Cat5), está dañado o mal crimpado, o el puerto del router es de 100 Mbps. Tu plan es de {plano} Mbps, así que el cable está frenando tu internet.",
               "Cámbialo por un cable Cat6 (o Cat5e) y prueba otro puerto del router. Si sigue en 100 Mbps, el límite es la tarjeta de red o el puerto del router."),
    },
    "cabo_lento": {
        "pt": ("Conexão de cabo negociada a apenas {link} Mbps",
               "Placas e roteadores modernos ligam a 1000 Mbps. Ficar em 100 Mbps costuma indicar cabo antigo (Cat5), danificado, ou porta de 100 Mbps. Se seu plano for acima de 100 Mbps, isso limita a internet.",
               "Troque por um cabo Cat6 (ou Cat5e) e teste outra porta do roteador."),
        "en": ("Ethernet link negotiated at only {link} Mbps",
               "Modern adapters and routers link at 1000 Mbps. Staying at 100 Mbps usually means an old (Cat5) or damaged cable, or a 100 Mbps port. If your plan is above 100 Mbps, this limits your internet.",
               "Replace it with a Cat6 (or Cat5e) cable and try another router port."),
        "es": ("Conexión por cable negociada a solo {link} Mbps",
               "Las tarjetas y routers modernos conectan a 1000 Mbps. Quedarse en 100 Mbps suele indicar un cable viejo (Cat5), dañado, o un puerto de 100 Mbps. Si tu plan es mayor a 100 Mbps, esto limita tu internet.",
               "Cámbialo por un cable Cat6 (o Cat5e) y prueba otro puerto del router."),
    },
    "cabo_ok": {
        "pt": ("Cabo e placa a {link} Mbps", "O cabo não é gargalo.", ""),
        "en": ("Cable and adapter at {link} Mbps", "The cable is not a bottleneck.", ""),
        "es": ("Cable y tarjeta a {link} Mbps", "El cable no es un cuello de botella.", ""),
    },
    "placa_duplex_fixo": {
        "pt": ("Velocidade da placa fixada manualmente em \"{valor}\"",
               "A placa foi forçada a uma velocidade fixa. Isso pode limitar a conexão ou causar erros se não combinar com o roteador.",
               "Volte a opção para \"Negociação automática\"."),
        "en": ("Adapter speed manually fixed at \"{valor}\"",
               "The adapter was forced to a fixed speed. This can limit the connection or cause errors if it doesn't match the router.",
               "Set the option back to \"Auto Negotiation\"."),
        "es": ("Velocidad de la tarjeta fijada manualmente en \"{valor}\"",
               "La tarjeta fue forzada a una velocidad fija. Esto puede limitar la conexión o causar errores si no coincide con el router.",
               "Vuelve la opción a \"Negociación automática\"."),
    },
    "placa_economia": {
        "pt": ("Economia de energia ativa na placa: \"{nome}\"",
               "Recursos de economia de energia desligam partes da placa nos intervalos do tráfego e podem somar alguns milissegundos e picos de latência.",
               "Desativar \"{nome}\" nas propriedades avançadas da placa."),
        "en": ("Power saving enabled on the adapter: \"{nome}\"",
               "Power-saving features turn parts of the adapter off between bursts of traffic and can add a few milliseconds and latency spikes.",
               "Disable \"{nome}\" in the adapter's advanced properties."),
        "es": ("Ahorro de energía activo en la tarjeta: \"{nome}\"",
               "Las funciones de ahorro de energía apagan partes de la tarjeta entre ráfagas de tráfico y pueden sumar algunos milisegundos y picos de latencia.",
               "Desactiva \"{nome}\" en las propiedades avanzadas de la tarjeta."),
    },
    "wifi_em_uso": {
        "pt": ("Você está jogando pelo Wi-Fi",
               "Mesmo com sinal bom, o Wi-Fi tem mais variação de ping (jitter) e perda de pacotes do que o cabo, porque o ar é compartilhado com vizinhos e outros aparelhos.",
               "Para jogar, o ideal é cabo. Se não for possível, use 5 GHz perto do roteador ou um sistema mesh com ligação por cabo entre os pontos."),
        "en": ("You are gaming over Wi-Fi",
               "Even with good signal, Wi-Fi has more ping variation (jitter) and packet loss than a cable, because the air is shared with neighbors and other devices.",
               "A cable is best for gaming. If that's not possible, use 5 GHz close to the router or a mesh system with wired backhaul."),
        "es": ("Estás jugando por Wi-Fi",
               "Aun con buena señal, el Wi-Fi tiene más variación de ping (jitter) y pérdida de paquetes que el cable, porque el aire se comparte con vecinos y otros dispositivos.",
               "Para jugar, lo ideal es el cable. Si no es posible, usa 5 GHz cerca del router o un sistema mesh con conexión por cable entre los nodos."),
    },
    "wifi_24ghz": {
        "pt": ("Conectado na rede 2,4 GHz",
               "A faixa de 2,4 GHz é lenta e muito congestionada (vizinhos, micro-ondas, Bluetooth). Ela aumenta o ping e a variação.",
               "Conecte na rede de 5 GHz. Se o roteador usa o mesmo nome para as duas, separe os nomes (ex.: \"Casa\" e \"Casa-5G\")."),
        "en": ("Connected to the 2.4 GHz network",
               "The 2.4 GHz band is slow and very crowded (neighbors, microwaves, Bluetooth). It raises ping and jitter.",
               "Connect to the 5 GHz network. If the router uses the same name for both, split them (e.g. \"Home\" and \"Home-5G\")."),
        "es": ("Conectado a la red de 2,4 GHz",
               "La banda de 2,4 GHz es lenta y está muy congestionada (vecinos, microondas, Bluetooth). Aumenta el ping y la variación.",
               "Conéctate a la red de 5 GHz. Si el router usa el mismo nombre para ambas, sepáralas (ej.: \"Casa\" y \"Casa-5G\")."),
    },
    "wifi_sinal_fraco": {
        "pt": ("Sinal do Wi-Fi fraco ({sinal}%)",
               "Com sinal fraco o Wi-Fi reenvia pacotes, e cada reenvio vira lag.",
               "Aproxime o PC do roteador, tire obstáculos ou use repetidor mesh/cabo."),
        "en": ("Weak Wi-Fi signal ({sinal}%)",
               "With a weak signal Wi-Fi keeps resending packets, and every resend becomes lag.",
               "Move the PC closer to the router, remove obstacles, or use a mesh node or a cable."),
        "es": ("Señal de Wi-Fi débil ({sinal}%)",
               "Con señal débil el Wi-Fi reenvía paquetes, y cada reenvío se convierte en lag.",
               "Acerca la PC al router, quita obstáculos o usa un nodo mesh o cable."),
    },
    "wifi_sinal_medio": {
        "pt": ("Sinal do Wi-Fi médio ({sinal}%)",
               "O sinal é utilizável, mas oscila e pode gerar picos de ping.",
               "Se possível, aproxime o PC do roteador."),
        "en": ("Fair Wi-Fi signal ({sinal}%)",
               "The signal is usable, but it fluctuates and can cause ping spikes.",
               "If possible, move the PC closer to the router."),
        "es": ("Señal de Wi-Fi media ({sinal}%)",
               "La señal es utilizable, pero oscila y puede generar picos de ping.",
               "Si es posible, acerca la PC al router."),
    },
    "wifi_nao_acompanha": {
        "pt": ("O Wi-Fi não acompanha o plano de {plano} Mbps",
               "A conexão Wi-Fi está em {taxa} Mbps, o que na prática rende uns {real} Mbps. O gargalo é o Wi-Fi, não a operadora.",
               "Use 5 GHz/Wi-Fi 6, fique mais perto do roteador ou use cabo."),
        "en": ("Wi-Fi can't keep up with your {plano} Mbps plan",
               "The Wi-Fi link is at {taxa} Mbps, which in practice delivers about {real} Mbps. The bottleneck is Wi-Fi, not your ISP.",
               "Use 5 GHz/Wi-Fi 6, get closer to the router, or use a cable."),
        "es": ("El Wi-Fi no alcanza tu plan de {plano} Mbps",
               "La conexión Wi-Fi está en {taxa} Mbps, que en la práctica rinde unos {real} Mbps. El cuello de botella es el Wi-Fi, no tu proveedor.",
               "Usa 5 GHz/Wi-Fi 6, acércate al router o usa cable."),
    },
    "roteador_sem_resposta": {
        "pt": ("O roteador não respondeu ao ping",
               "Alguns roteadores bloqueiam ping; o trecho da casa não pôde ser medido.", ""),
        "en": ("The router did not reply to ping",
               "Some routers block ping; the home segment could not be measured.", ""),
        "es": ("El router no respondió al ping",
               "Algunos routers bloquean el ping; no se pudo medir el tramo de la casa.", ""),
    },
    "casa_lenta_wifi": {
        "pt": ("Latência alta dentro de casa (PC → roteador pelo Wi-Fi)",
               "Até o roteador: {mediana} ms, variação {jitter} ms, perda {perda}%. Pelo Wi-Fi isso deveria ficar abaixo de {limite} ms sem perdas. O problema está ANTES da internet, dentro da casa.",
               "Sinal fraco ou interferência no Wi-Fi: use 5 GHz, aproxime-se do roteador ou use cabo."),
        "en": ("High latency inside your home (PC → router over Wi-Fi)",
               "To the router: {mediana} ms, jitter {jitter} ms, loss {perda}%. Over Wi-Fi this should stay below {limite} ms with no loss. The problem is BEFORE the internet, inside your home.",
               "Weak signal or Wi-Fi interference: use 5 GHz, get closer to the router, or use a cable."),
        "es": ("Latencia alta dentro de casa (PC → router por Wi-Fi)",
               "Hasta el router: {mediana} ms, variación {jitter} ms, pérdida {perda}%. Por Wi-Fi debería quedar por debajo de {limite} ms sin pérdidas. El problema está ANTES de internet, dentro de casa.",
               "Señal débil o interferencia en el Wi-Fi: usa 5 GHz, acércate al router o usa cable."),
    },
    "casa_lenta_cabo": {
        "pt": ("Latência alta dentro de casa (PC → roteador pelo cabo)",
               "Até o roteador: {mediana} ms, variação {jitter} ms, perda {perda}%. Pelo cabo isso deveria ficar abaixo de {limite} ms sem perdas. O problema está ANTES da internet, dentro da casa.",
               "Cabo, porta do roteador ou roteador sobrecarregado: troque o cabo/porta, reinicie e atualize o firmware do roteador."),
        "en": ("High latency inside your home (PC → router over cable)",
               "To the router: {mediana} ms, jitter {jitter} ms, loss {perda}%. Over a cable this should stay below {limite} ms with no loss. The problem is BEFORE the internet, inside your home.",
               "Cable, router port or an overloaded router: swap the cable/port, restart the router and update its firmware."),
        "es": ("Latencia alta dentro de casa (PC → router por cable)",
               "Hasta el router: {mediana} ms, variación {jitter} ms, pérdida {perda}%. Por cable debería quedar por debajo de {limite} ms sin pérdidas. El problema está ANTES de internet, dentro de casa.",
               "Cable, puerto del router o router sobrecargado: cambia el cable/puerto, reinicia el router y actualiza su firmware."),
    },
    "roteador_ok": {
        "pt": ("Trecho PC → roteador saudável ({mediana} ms)", "A rede dentro de casa não está atrasando.", ""),
        "en": ("PC → router segment is healthy ({mediana} ms)", "Your home network is not adding delay.", ""),
        "es": ("Tramo PC → router sano ({mediana} ms)", "La red dentro de casa no está agregando retraso.", ""),
    },
    "nat_duplo": {
        "pt": ("NAT duplo: dois roteadores em sequência",
               "O modem da operadora e o seu roteador estão os dois fazendo roteamento. Isso deixa o NAT \"estrito\" nos jogos (dificulta achar partida e chat de voz) e soma uma fila a mais.",
               "Coloque o modem da operadora em modo bridge, ou o seu roteador em modo access point."),
        "en": ("Double NAT: two routers in a row",
               "Your ISP modem and your own router are both routing. This makes NAT \"strict\" in games (harder matchmaking and voice chat) and adds an extra queue.",
               "Put the ISP modem in bridge mode, or your own router in access point mode."),
        "es": ("Doble NAT: dos routers en cadena",
               "El módem del proveedor y tu router están enrutando los dos. Esto deja el NAT \"estricto\" en los juegos (cuesta encontrar partida y usar chat de voz) y suma una cola más.",
               "Pon el módem del proveedor en modo bridge, o tu router en modo punto de acceso."),
    },
    "provedor_acesso_lento": {
        "pt": ("O primeiro trecho da operadora já soma {acrescimo} ms",
               "Da saída do seu roteador até o primeiro equipamento da operadora a latência deveria ser baixa (fibra: menos de 10 ms). Um valor alto indica rede de acesso congestionada, tecnologia via rádio/cabo coaxial ou problema no sinal da fibra/ONU.",
               "Mostre este relatório ao suporte da operadora e peça verificação do sinal (dBm) da ONU."),
        "en": ("The ISP's first segment already adds {acrescimo} ms",
               "From your router to the ISP's first device, latency should be low (fiber: under 10 ms). A high value points to a congested access network, radio/coax technology, or a fiber/ONT signal problem.",
               "Show this report to your ISP's support and ask them to check the ONT signal level (dBm)."),
        "es": ("El primer tramo del proveedor ya suma {acrescimo} ms",
               "Desde tu router hasta el primer equipo del proveedor la latencia debería ser baja (fibra: menos de 10 ms). Un valor alto indica red de acceso congestionada, tecnología por radio/cable coaxial o un problema en la señal de la fibra/ONT.",
               "Muestra este informe al soporte de tu proveedor y pide que revisen la señal (dBm) de la ONT."),
    },
    "provedor_perda": {
        "pt": ("Perda de pacotes na internet ({perda}%)",
               "Dentro de casa não há perda, mas na internet há. Pacote perdido em jogo é teleporte, tiro que não registra e desconexão. A origem está depois do seu roteador: na operadora.",
               "Registre um chamado na operadora com este relatório (horário + perda medida)."),
        "en": ("Packet loss on the internet ({perda}%)",
               "There is no loss inside your home, but there is on the internet. Lost packets in games mean rubber-banding, shots that don't register and disconnects. The source is after your router: at your ISP.",
               "Open a ticket with your ISP using this report (time + measured loss)."),
        "es": ("Pérdida de paquetes en internet ({perda}%)",
               "Dentro de casa no hay pérdida, pero en internet sí. Un paquete perdido en el juego es teletransporte, disparos que no registran y desconexiones. El origen está después de tu router: en tu proveedor.",
               "Abre un reclamo con tu proveedor usando este informe (hora + pérdida medida)."),
    },
    "provedor_instavel": {
        "pt": ("Ping instável na internet (variação {jitter} ms)",
               "A variação aparece só depois do roteador, então vem da rede da operadora.",
               "Teste em outros horários; se repetir à noite, é congestionamento da operadora."),
        "en": ("Unstable ping on the internet (jitter {jitter} ms)",
               "The variation only appears after the router, so it comes from your ISP's network.",
               "Test at other times of day; if it repeats in the evening, it's ISP congestion."),
        "es": ("Ping inestable en internet (variación {jitter} ms)",
               "La variación aparece solo después del router, así que viene de la red de tu proveedor.",
               "Prueba en otros horarios; si se repite de noche, es congestión del proveedor."),
    },
    "provedor_ok": {
        "pt": ("Operadora estável ({mediana} ms até a internet)", "Não há sinal de problema na operadora neste momento.", ""),
        "en": ("ISP is stable ({mediana} ms to the internet)", "No sign of ISP problems right now.", ""),
        "es": ("Proveedor estable ({mediana} ms hasta internet)", "No hay señales de problemas en tu proveedor en este momento.", ""),
    },
    "bufferbloat_ok": {
        "pt": ("Ping com a rede cheia ({direcao}): nota {nota} (+{acrescimo} ms)",
               "Mesmo com a internet em uso, o ping quase não sobe.", ""),
        "en": ("Ping under load ({direcao}): grade {nota} (+{acrescimo} ms)",
               "Even with the internet in use, ping barely rises.", ""),
        "es": ("Ping con la red cargada ({direcao}): nota {nota} (+{acrescimo} ms)",
               "Aun con internet en uso, el ping casi no sube.", ""),
    },
    "bufferbloat_roteador": {
        "pt": ("Bufferbloat {direcao}: nota {nota} (ping sobe +{acrescimo} ms com a rede cheia)",
               "Seu ping parado é bom, mas dispara quando a internet é usada. É isso que causa lag \"do nada\" quando alguém em casa assiste vídeo, baixa jogo ou faz backup. A fila está no seu roteador/modem, na saída para a internet: os pacotes do jogo ficam esperando na fila.",
               "Ative SQM / Smart Queue / QoS adaptativo no roteador, com limite de ~90% da velocidade real. Se o roteador não tiver, ele é o gargalo — trocar por um com SQM resolve."),
        "en": ("Bufferbloat while {direcao}: grade {nota} (ping rises +{acrescimo} ms under load)",
               "Your idle ping is good, but it spikes when the internet is in use. That's what causes \"random\" lag when someone at home streams video, downloads a game or runs a backup. The queue is in your router/modem, on the way out to the internet: game packets wait in line.",
               "Enable SQM / Smart Queue / adaptive QoS on the router, limited to ~90% of your real speed. If the router doesn't have it, the router is the bottleneck — replacing it with one that has SQM fixes this."),
        "es": ("Bufferbloat {direcao}: nota {nota} (el ping sube +{acrescimo} ms con la red cargada)",
               "Tu ping en reposo es bueno, pero se dispara cuando se usa internet. Eso causa lag \"de la nada\" cuando alguien en casa ve video, descarga un juego o hace un respaldo. La cola está en tu router/módem, en la salida a internet: los paquetes del juego esperan en la fila.",
               "Activa SQM / Smart Queue / QoS adaptativo en el router, con un límite de ~90% de la velocidad real. Si el router no lo tiene, el router es el cuello de botella; cambiarlo por uno con SQM lo resuelve."),
    },
    "bufferbloat_interno": {
        "pt": ("Bufferbloat {direcao}: nota {nota} (ping sobe +{acrescimo} ms com a rede cheia)",
               "Seu ping parado é bom, mas dispara quando a internet é usada. A fila está DENTRO de casa: o próprio trecho até o roteador fica lento quando a rede enche (típico de Wi-Fi saturado).",
               "Use cabo ou 5 GHz e limite a banda de outros aparelhos no roteador."),
        "en": ("Bufferbloat while {direcao}: grade {nota} (ping rises +{acrescimo} ms under load)",
               "Your idle ping is good, but it spikes when the internet is in use. The queue is INSIDE your home: the link to the router itself slows down when the network fills up (typical of saturated Wi-Fi).",
               "Use a cable or 5 GHz and limit other devices' bandwidth on the router."),
        "es": ("Bufferbloat {direcao}: nota {nota} (el ping sube +{acrescimo} ms con la red cargada)",
               "Tu ping en reposo es bueno, pero se dispara cuando se usa internet. La cola está DENTRO de casa: el propio tramo hasta el router se vuelve lento cuando la red se llena (típico de un Wi-Fi saturado).",
               "Usa cable o 5 GHz y limita el ancho de banda de otros dispositivos en el router."),
    },
    "velocidade_ok": {
        "pt": ("Velocidade entregue: {down} de {plano} Mbps", "A operadora está entregando o contratado.", ""),
        "en": ("Delivered speed: {down} of {plano} Mbps", "Your ISP is delivering what you pay for.", ""),
        "es": ("Velocidad entregada: {down} de {plano} Mbps", "Tu proveedor está entregando lo contratado.", ""),
    },
    "velocidade_baixa_casa": {
        "pt": ("Velocidade abaixo do plano: {down} de {plano} Mbps",
               "Sua conexão local (Wi-Fi/cabo) não comporta o plano, então o limite é em casa.", ""),
        "en": ("Speed below your plan: {down} of {plano} Mbps",
               "Your local connection (Wi-Fi/cable) can't carry the plan, so the limit is at home.", ""),
        "es": ("Velocidad por debajo del plan: {down} de {plano} Mbps",
               "Tu conexión local (Wi-Fi/cable) no soporta el plan, así que el límite está en casa.", ""),
    },
    "velocidade_baixa_provedor": {
        "pt": ("Velocidade abaixo do plano: {down} de {plano} Mbps",
               "O cabo e a placa comportam o plano, então a diferença vem da operadora (ou do servidor de teste). Repita em outros horários antes de reclamar.", ""),
        "en": ("Speed below your plan: {down} of {plano} Mbps",
               "Your cable and adapter can carry the plan, so the gap comes from your ISP (or the test server). Repeat at other times before complaining.", ""),
        "es": ("Velocidad por debajo del plan: {down} de {plano} Mbps",
               "El cable y la tarjeta soportan el plan, así que la diferencia viene de tu proveedor (o del servidor de prueba). Repite en otros horarios antes de reclamar.", ""),
    },
    "dns_falhou": {
        "pt": ("Não foi possível testar o DNS", "", ""),
        "en": ("Could not test DNS", "", ""),
        "es": ("No se pudo probar el DNS", "", ""),
    },
    "dns_ok": {
        "pt": ("Seu DNS atual já está entre os mais rápidos",
               "A diferença para o melhor é pequena. Lembrete: DNS acelera a CONEXÃO a sites e servidores, mas não muda o ping durante a partida.", ""),
        "en": ("Your current DNS is already among the fastest",
               "The gap to the best one is small. Reminder: DNS speeds up CONNECTING to sites and servers, but it doesn't change your in-match ping.", ""),
        "es": ("Tu DNS actual ya está entre los más rápidos",
               "La diferencia con el mejor es pequeña. Recuerda: el DNS acelera la CONEXIÓN a sitios y servidores, pero no cambia el ping durante la partida.", ""),
    },
    "dns_trocar": {
        "pt": ("DNS mais rápido disponível: {nome} ({servidor})",
               "Atual: {atual_ms} ms; {nome}: {melhor_ms} ms. Lembrete: DNS acelera a CONEXÃO a sites e servidores, mas não muda o ping durante a partida.",
               "Trocar o DNS para {servidor} (de preferência no roteador, vale para a casa toda)."),
        "en": ("Faster DNS available: {nome} ({servidor})",
               "Current: {atual_ms} ms; {nome}: {melhor_ms} ms. Reminder: DNS speeds up CONNECTING to sites and servers, but it doesn't change your in-match ping.",
               "Switch DNS to {servidor} (ideally on the router, so it applies to the whole home)."),
        "es": ("DNS más rápido disponible: {nome} ({servidor})",
               "Actual: {atual_ms} ms; {nome}: {melhor_ms} ms. Recuerda: el DNS acelera la CONEXIÓN a sitios y servidores, pero no cambia el ping durante la partida.",
               "Cambia el DNS a {servidor} (de preferencia en el router, así aplica a toda la casa)."),
    },
}


# ======================================================================= funções

def _formatar(modelo: str, idioma: str, params: dict) -> str:
    if not modelo:
        return ""
    prontos = {}
    for chave, valor in params.items():
        if chave == "direcao" and valor in TERMOS:
            prontos[chave] = TERMOS[valor][idioma]
        else:
            prontos[chave] = numero(valor, idioma)
    return modelo.format(**prontos)


def t(chave: str, idioma: str, **params) -> str:
    """Texto da interface/relatório no idioma pedido."""
    idioma = normalizar_idioma(idioma)
    return _formatar(UI[chave][idioma], idioma, params)


def texto_achado(achado: dict, idioma: str) -> dict:
    """{'titulo', 'explicacao', 'solucao'} de um achado, no idioma pedido."""
    idioma = normalizar_idioma(idioma)
    titulo, explicacao, solucao = ACHADOS[achado["codigo"]][idioma]
    p = achado.get("params") or {}
    return {"titulo": _formatar(titulo, idioma, p),
            "explicacao": _formatar(explicacao, idioma, p),
            "solucao": _formatar(solucao, idioma, p)}


def texto_veredito(veredito: dict, idioma: str) -> dict:
    rotulo, resumo = VEREDITOS[veredito["local"]][normalizar_idioma(idioma)]
    return {"rotulo": rotulo, "resumo": resumo}


def traduzir_resultado(resultado: dict, idioma: str) -> dict:
    """Diagnóstico pronto para a interface: códigos + textos no idioma pedido."""
    idioma = normalizar_idioma(idioma)
    return {
        "idioma": idioma,
        "veredito": {**resultado["veredito"], **texto_veredito(resultado["veredito"], idioma)},
        "achados": [{**a, **texto_achado(a, idioma)} for a in resultado["achados"]],
    }
