# arcetweaks-releases

## Módulo de rede (protótipo) — `arce_rede/`

Diagnóstico de rede para jogos: mostra **onde está o lag** (cabo, placa, Wi-Fi,
roteador, fila/bufferbloat ou operadora), mede velocidade real e compara DNS.
**Só leitura** — não altera nenhuma configuração. Sem dependências além do Python.

```powershell
python -m arce_rede --plano 500 --json meu_diagnostico.json
python -m arce_rede --rapido                 # sem o teste com a rede cheia
python -m arce_rede --analisar exemplos/wifi_bufferbloat.json   # reanalisa sem medir
```

- Rode pelo **cabo** e com ninguém usando a internet, para a medição ficar justa.
- O teste com a rede cheia consome ~100–500 MB de dados.

Testes: `python -m unittest discover -s tests -t .`

Decisões, roteiro e LGPD/segurança: [docs/PROPOSTA_MODULO_REDE.md](docs/PROPOSTA_MODULO_REDE.md)
