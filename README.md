# Pol (پل) — Tradutor Persa · Português · Inglês

Tradutor de terminal entre **Persa (فارسی)**, **Português (PT-BR)** e **Inglês**, nos dois sentidos. Ele usa o Google Tradutor (não precisa de chave de API) e tem um modo opcional de **persa puro (پارسی سره)**.

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `tradutor.py` | O programa |
| `persa_puro.json` | Dicionário editável: empréstimo árabe → termo persa |
| `requirements.txt` | Dependências |

## Instalação

Requer Python 3.9 ou mais recente.

```bash
cd tradutor
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

pip install -r requirements.txt
```

### Dependências
- `deep-translator`: acesso ao Google Tradutor
- `rich`: painéis coloridos e formatação no terminal
- `python-bidi` e `arabic-reshaper` (opcionais): só são usados pelo comando `/rtl`

## Execução

```bash
python tradutor.py                              # modo interativo
python tradutor.py "Bom dia, tudo bem?"         # tradução direta (detecção automática)
python tradutor.py -d fa-pt "سلام، حالت چطوره؟"  # sentido fixo
python tradutor.py --sem-puro -d en-fa "Thank you for your answer"
```

## Comandos no modo interativo

| Comando | Efeito |
|---|---|
| *(texto)* | Traduz no modo atual |
| `/auto` | Detecta o idioma e traduz para os outros dois (padrão) |
| `/pt-fa` `/fa-pt` `/en-fa` `/fa-en` `/pt-en` `/en-pt` | Fixa o sentido |
| `/pt-fa <texto>` | Traduz só aquela frase nesse sentido, sem mudar o modo |
| `/puro on\|off` | Liga ou desliga o persa puro (padrão: ligado) |
| `/rtl on\|off` | Corrige a exibição do persa em terminais sem suporte a RTL |
| `/ajuda`, `/sair` | Ajuda / sair (ou Ctrl+D / Ctrl+C) |

As setas ↑/↓ recuperam frases anteriores (Linux/macOS). Traduções repetidas vêm do cache, sem nova consulta.

## Exemplo de uso

```
[auto · puro] › Obrigado pela sua resposta, essa pergunta é nova.
╭─ PT Português ──────────────────────────────────────────────╮
│ Obrigado pela sua resposta, essa pergunta é nova.           │
╰───────────────────────────────── detectado automaticamente ─╯
╭─ EN Inglês ─────────────────────────────────────────────────╮
│ Thank you for your answer, this question is new.            │
╰─────────────────────────────────────────────────────────────╯
╭─ FA Persa · فارسی ──────────────────────────────────────────╮
│                 از پاسخ شما سپاسگزارم، این پرسش نو است.     │
╰───────────────────────────────── persa puro: 3 ajuste(s) ───╯
  ممنونم → سپاسگزارم  سوال → پرسش  جدید → نو

[auto · puro] › /fa-en
✓ Modo: Persa · فارسی → Inglês
[fa-en · puro] › دنیا زیباست
...
```

*(As traduções acima são ilustrativas; o texto exato vem do Google.)*

## Persa puro: como funciona

O Google não tem uma opção para persa "puro". Por isso, depois de traduzir para o persa, o programa substitui palavras de origem árabe usando o `persa_puro.json` (ex.: `سؤال → پرسش`, `جواب → پاسخ`, `دنیا → جهان`, `صبح بخیر → بامداد خوش`). Ele também:

- substitui expressões antes de palavras isoladas;
- preserva sufixos (`قلبم → دلم`, `سؤال‌ها → پرسش‌ها`, `قصه‌ای → داستانی`);
- aceita variações com ou sem tanvin (`مثلاً`/`مثلا`) e com ZWNJ ou espaço;
- mostra embaixo da tradução cada troca que fez, para você conferir.

Para adicionar ou remover termos, edite `persa_puro.json`; não é preciso mexer no código. A lista foi montada de forma conservadora: palavras ambíguas (como `حال`, `تمام`, `عالم`) e verbos compostos ficaram de fora, porque uma troca automática poderia mudar o sentido.

## Persa e RTL no terminal

- O texto é UTF-8 de ponta a ponta. No Windows, o programa ajusta a saída automaticamente; use o **Windows Terminal**, porque o `cmd` antigo exibe mal o persa.
- O persa aparece alinhado à direita. Terminais com suporte a bidi (GNOME Terminal, Konsole, iTerm2, Windows Terminal recente) mostram a ordem certa sozinhos.
- Se as letras aparecerem soltas ou invertidas, use `/rtl on` ou `--rtl`. Se ficar pior, o seu terminal já tratava o RTL, então desligue a opção.
- Ao copiar o texto persa para outro programa, deixe `/rtl` desligado, porque ele altera a ordem dos caracteres só para exibição.

## Observações

- Precisa de internet. O Google pode limitar o uso se houver muitas requisições seguidas.
- A detecção automática PT × EN é local e simples. Se errar, use um sentido fixo (`/en-fa`).
- Para usar outro serviço (DeepL, Azure etc.), troque o método `Motor.traduzir`. Ele é o único ponto que acessa a API.
