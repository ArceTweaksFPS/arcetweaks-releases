# Idioma: como o módulo de rede segue o ArceTweaksFPS

## Regra
O módulo de rede **não escolhe idioma sozinho** quando está dentro do app: ele usa
**o idioma atual do ArceTweaksFPS** (`pt`, `en` ou `es` — os mesmos códigos de
`arce/i18n.py`). Se o usuário trocar o idioma do app, o relatório de rede troca junto,
**na hora, sem medir de novo**.

## Por que funciona sem medir de novo
A análise guarda só **códigos e números**, nunca frases:

```json
{"nivel": "problema", "area": "wifi", "codigo": "wifi_sinal_fraco", "params": {"sinal": 40}}
```

O texto é montado só na hora de mostrar, por `arce_rede/textos.py`:

| idioma | resultado |
|---|---|
| pt | Sinal do Wi-Fi fraco (40%) |
| en | Weak Wi-Fi signal (40%) |
| es | Señal de Wi-Fi débil (40%) |

Os números também seguem o idioma: `4,5 ms` em PT/ES, `4.5 ms` em EN.

## Código para ligar no app

```python
from arce_rede import analise, textos
from arce_rede.__main__ import diagnosticar

# 1) Medir (em thread, para não travar a interface). O progresso já sai no idioma do app.
medicoes  = diagnosticar(plano=500, idioma=idioma_atual, log=mostrar_na_tela)
resultado = analise.analisar(medicoes)          # neutro: códigos + números

# 2) Mostrar
tela = textos.traduzir_resultado(resultado, idioma_atual)
# tela["veredito"]["rotulo"], tela["veredito"]["resumo"]
# para cada a em tela["achados"]: a["nivel"], a["titulo"], a["explicacao"], a["solucao"]

# 3) Quando o usuário trocar o idioma no app (no mesmo lugar que hoje refaz as telas):
tela = textos.traduzir_resultado(resultado, novo_idioma)   # só isso — nada é medido de novo
```

`idioma_atual` é o mesmo valor que o app já usa para `t()` de `arce/i18n.py`.
Qualquer formato é aceito (`"pt"`, `"pt-BR"`, `"es_MX"`, `"English"`); idioma
desconhecido cai em português, igual ao padrão do app.

Fora do app (linha de comando), o idioma vem de `--idioma`, da variável
`ARCE_IDIOMA` ou do idioma do Windows.

## Por que os textos ficam em `arce_rede/textos.py` e não em `arce/i18n.py`
- O módulo continua independente e testável (pode virar produto separado ou ir
  para Android sem levar o app junto).
- Os códigos de idioma são os mesmos, então juntar depois é simples, se preferirem
  tudo num lugar só.

## Trava contra texto faltando
`tests/test_textos.py` reprova se:
- algum texto não existir nos 3 idiomas;
- algum idioma tiver marcadores (`{sinal}`, `{plano}`...) diferentes do PT;
- a análise usar um código sem texto;
- palavras em português vazarem no relatório em inglês/espanhol.

**Para adicionar um idioma novo:** acrescentar o código em `IDIOMAS` e o texto em
todas as tabelas de `textos.py` — o teste aponta exatamente o que falta.
