#!/usr/bin/env python3
"""
Tradutor Persa (فارسی) ⇄ Português (PT-BR) ⇄ Inglês.

Uso interativo:   python tradutor.py
Uso direto:       python tradutor.py -d pt-fa "Bom dia, tudo bem?"
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from deep_translator import GoogleTranslator
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

# --------------------------------------------------------------------------- #
# Configuração geral
# --------------------------------------------------------------------------- #
IDIOMAS = {
    "pt": ("PT", "Português", "green"),
    "en": ("EN", "Inglês", "blue"),
    "fa": ("FA", "Persa · فارسی", "magenta"),
}
PARES = [f"{a}-{b}" for a in IDIOMAS for b in IDIOMAS if a != b]
LIMITE_CARACTERES = 4500  # Google aceita até 5000 por requisição
ARQUIVO_PURO = Path(__file__).with_name("persa_puro.json")

# Garante UTF-8 no terminal (importante no Windows)
for fluxo in (sys.stdout, sys.stderr):
    try:
        fluxo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

console = Console()

# --------------------------------------------------------------------------- #
# Texto persa: normalização, detecção e exibição RTL
# --------------------------------------------------------------------------- #
DIACRITICOS = "ً-ْٰ"          # tanvin, fatha, kasra, shadda...
LETRAS_FA = "؀-ۿﭐ-﷿ﹰ-﻿"
# Só letras (sem pontuação como ، ؟ ؛), usado como fronteira de palavra
LETRAS_PALAVRA = "\u0621-\u063A\u0641-\u064A\u066E-\u06D3\u06FA-\u06FC"
RE_PERSA = re.compile(f"[{LETRAS_FA}]")


def normalizar_persa(texto: str) -> str:
    """Troca formas árabes de letras pelas persas (ي→ی, ك→ک)."""
    return texto.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک")


def tem_persa(texto: str) -> bool:
    return bool(RE_PERSA.search(texto))


_PALAVRAS_PT = set(
    "de que não o a é um uma para com eu você os as do da dos das em no na se por "
    "mais está estou muito obrigado obrigada sim olá bom boa dia noite como mas "
    "isso isto ele ela nós eles meu minha seu sua tudo bem ao também já quando".split()
)
_PALAVRAS_EN = set(
    "the is and to of you i it in that what are this have for my with not be "
    "thanks thank hello good morning night how but he she we they your all well "
    "do does was were will can yes no".split()
)


def detectar_idioma(texto: str) -> str:
    """Detecção local e instantânea: persa pelo alfabeto; PT x EN por heurística."""
    if tem_persa(texto):
        return "fa"
    if re.search(r"[ãõçáéíóúâêôà]", texto.lower()):
        return "pt"
    palavras = re.findall(r"[a-zà-ú']+", texto.lower())
    pt = sum(p in _PALAVRAS_PT for p in palavras)
    en = sum(p in _PALAVRAS_EN for p in palavras)
    return "en" if en > pt else "pt"  # empate → português


def preparar_rtl(texto: str) -> str:
    """Reordena/une letras para terminais sem suporte nativo a RTL."""
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
    except ImportError:
        return texto
    return "\n".join(get_display(arabic_reshaper.reshape(l)) for l in texto.split("\n"))


# --------------------------------------------------------------------------- #
# Persa puro (پارسی سره): substitui empréstimos árabes por termos persas
# --------------------------------------------------------------------------- #
class PersaPuro:
    SUFIXOS = "هایی|هایم|هایت|هایش|ها|ای|ام|ات|اش|یم|ید|ند|مان|تان|شان|ی|م|ت|ش"

    def __init__(self, arquivo: Path = ARQUIVO_PURO):
        self.mapa: dict[str, str] = {}
        self.regex: re.Pattern | None = None
        if arquivo.exists():
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            for chave, valor in dados.get("substituicoes", {}).items():
                self.mapa[self._chave(chave)] = valor
            self._compilar()

    @staticmethod
    def _chave(texto: str) -> str:
        """Forma canônica: sem diacríticos, espaço/ZWNJ unificados."""
        texto = normalizar_persa(texto)
        texto = re.sub(f"[{DIACRITICOS}]", "", texto)
        return re.sub("[\u200c ]+", " ", texto).strip()

    def _compilar(self) -> None:
        def padrao(chave: str) -> str:
            partes = []
            for ch in chave:
                if ch == " ":
                    partes.append("[\u200c ]+")
                else:
                    partes.append(re.escape(ch) + f"[{DIACRITICOS}]*")
            return "".join(partes)

        alternativas = "|".join(padrao(c) for c in sorted(self.mapa, key=len, reverse=True))
        letra = f"[{LETRAS_PALAVRA}{DIACRITICOS}\u200c]"
        self.regex = re.compile(
            f"(?<!{letra})({alternativas})(\u200c?(?:{self.SUFIXOS}))?(?!{letra})"
        )

    @staticmethod
    def _juntar(base: str, sufixo: str) -> str:
        if not sufixo:
            return base
        nu = sufixo.lstrip("\u200c")
        # Ajusta a ligação do sufixo quando a palavra nova termina diferente
        if nu in ("ی", "ای"):
            return base + ("\u200cای" if base[-1] in "هی" else "ی")
        if nu.startswith("ها"):
            return base + "\u200c" + nu
        vogal_final = base[-1] in "هاوی"
        if nu in ("ام", "ات", "اش") and not vogal_final:
            return base + nu[1:]            # ex.: قصه + ام → داستانم
        if nu in ("م", "ت", "ش") and base[-1] == "ه":
            return base + "\u200cا" + nu    # palavra nova termina em ه: ...ه + ام
        return base + sufixo

    def aplicar(self, texto: str) -> tuple[str, list[tuple[str, str]]]:
        """Retorna o texto ajustado e a lista de trocas feitas."""
        if not self.regex:
            return texto, []
        trocas: list[tuple[str, str]] = []

        def substituir(m: re.Match) -> str:
            original, sufixo = m.group(1), m.group(2) or ""
            novo = self._juntar(self.mapa[self._chave(original)], sufixo)
            trocas.append((original + sufixo, novo))
            return novo

        return self.regex.sub(substituir, texto), trocas


# --------------------------------------------------------------------------- #
# Motor de tradução
# --------------------------------------------------------------------------- #
class Motor:
    """Google Tradutor via deep-translator, com cache e divisão de textos longos."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, str, str], str] = {}

    @staticmethod
    def _dividir(texto: str) -> list[str]:
        blocos, atual = [], ""
        for linha in texto.split("\n"):
            if len(atual) + len(linha) + 1 > LIMITE_CARACTERES and atual:
                blocos.append(atual)
                atual = ""
            atual = f"{atual}\n{linha}" if atual else linha
        if atual:
            blocos.append(atual)
        return blocos

    def traduzir(self, texto: str, origem: str, destino: str) -> str:
        chave = (texto, origem, destino)
        if chave not in self._cache:
            tradutor = GoogleTranslator(source=origem, target=destino)
            partes = [tradutor.translate(b) or "" for b in self._dividir(texto)]
            resultado = "\n".join(partes)
            if destino == "fa":
                resultado = normalizar_persa(resultado)
            self._cache[chave] = resultado
        return self._cache[chave]


# --------------------------------------------------------------------------- #
# Interface
# --------------------------------------------------------------------------- #
@dataclass
class Estado:
    modo: str = "auto"   # "auto" ou um par como "pt-fa"
    puro: bool = True    # aplicar persa puro nas traduções para o persa
    rtl: bool = False    # reordenar texto persa para terminais sem bidi


def painel(texto: str, idioma: str, estado: Estado, subtitulo: str = "") -> Panel:
    sigla, nome, cor = IDIOMAS[idioma]
    rtl = idioma == "fa"
    if rtl and estado.rtl:
        texto = preparar_rtl(texto)
    return Panel(
        Text(texto, justify="right" if rtl else "left"),
        title=f"[bold {cor}]{sigla}[/] {nome}",
        title_align="left",
        subtitle=subtitulo or None,
        subtitle_align="right",
        border_style=cor,
        padding=(0, 1),
    )


def traduzir_e_mostrar(texto: str, modo: str, estado: Estado, motor: Motor, puro: PersaPuro) -> None:
    if modo == "auto":
        origem = detectar_idioma(texto)
        destinos = [i for i in IDIOMAS if i != origem]
        rotulo = "detectado automaticamente"
    else:
        origem, destino = modo.split("-")
        destinos = [destino]
        rotulo = "original"

    console.print(painel(texto, origem, estado, rotulo))
    for destino in destinos:
        try:
            with console.status(f"Traduzindo para {IDIOMAS[destino][1]}..."):
                resultado = motor.traduzir(texto, origem, destino)
        except Exception as erro:  # rede, limite de uso, etc.
            msg = str(erro)
            if "Connection" in msg or "Max retries" in msg or "Timeout" in type(erro).__name__:
                msg = "sem conexão com o Google Tradutor. Verifique sua internet."
            console.print(f"[red]✗ Falha ao traduzir para {IDIOMAS[destino][1]}:[/] {msg}")
            continue

        nota = ""
        if destino == "fa" and estado.puro:
            resultado, trocas = puro.aplicar(resultado)
            if trocas:
                nota = f"persa puro: {len(trocas)} ajuste(s)"
        console.print(painel(resultado, destino, estado, nota))
        if nota:
            lista = "  ".join(f"{a} → {b}" for a, b in trocas)
            console.print(Text(f"  {preparar_rtl(lista) if estado.rtl else lista}", style="dim"))
    console.print()


AJUDA = f"""[bold]Como usar[/]
  Digite um texto e pressione Enter para traduzir no modo atual.

[bold]Modos de tradução[/]
  /auto            detecta o idioma e traduz para os outros dois (padrão)
  {'  '.join('/' + p for p in PARES)}
                   fixa um sentido (ex.: /pt-fa)
  /pt-fa <texto>   traduz só esta frase nesse sentido, sem mudar o modo

[bold]Opções[/]
  /puro \\[on|off]   persa puro: troca empréstimos árabes por termos persas
  /rtl  \\[on|off]   corrige a exibição do persa em terminais sem suporte a RTL
  /ajuda           mostra esta ajuda
  /sair            encerra (ou Ctrl+D / Ctrl+C)"""


def alternar(valor_atual: bool, argumento: str) -> bool:
    if argumento in ("on", "sim", "1"):
        return True
    if argumento in ("off", "nao", "não", "0"):
        return False
    return not valor_atual


def modo_interativo(estado: Estado) -> None:
    try:
        import readline  # noqa: F401  (histórico com as setas, quando disponível)
    except ImportError:
        pass

    motor, puro = Motor(), PersaPuro()
    console.print(Panel.fit(
        "[bold]Tradutor Persa · Português · Inglês[/]\n"
        "Digite um texto para traduzir ou [cyan]/ajuda[/] para ver os comandos.",
        border_style="cyan",
    ))

    while True:
        opcoes = f"{'puro' if estado.puro else 'padrão'}{' · rtl' if estado.rtl else ''}"
        try:
            linha = console.input(f"[bold cyan][{estado.modo} · {opcoes}][/] › ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\nAté logo! · بدرود")
            return
        if not linha:
            continue

        if not linha.startswith("/"):
            traduzir_e_mostrar(linha, estado.modo, estado, motor, puro)
            continue

        comando, _, resto = linha[1:].partition(" ")
        comando, resto = comando.lower(), resto.strip()

        if comando in PARES:
            if resto:
                traduzir_e_mostrar(resto, comando, estado, motor, puro)
            else:
                estado.modo = comando
                o, d = comando.split("-")
                console.print(f"[green]✓[/] Modo: {IDIOMAS[o][1]} → {IDIOMAS[d][1]}")
        elif comando == "auto":
            estado.modo = "auto"
            console.print("[green]✓[/] Modo automático")
        elif comando == "puro":
            estado.puro = alternar(estado.puro, resto.lower())
            console.print(f"[green]✓[/] Persa puro {'ligado' if estado.puro else 'desligado'}")
        elif comando == "rtl":
            estado.rtl = alternar(estado.rtl, resto.lower())
            console.print(f"[green]✓[/] Correção RTL {'ligada' if estado.rtl else 'desligada'}")
        elif comando in ("ajuda", "help", "?"):
            console.print(AJUDA)
        elif comando in ("sair", "q", "exit", "quit"):
            console.print("Até logo! · بدرود")
            return
        else:
            console.print(f"[yellow]Comando desconhecido: /{comando}[/] — digite /ajuda")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Tradutor Persa ⇄ Português ⇄ Inglês. Sem texto, abre o modo interativo."
    )
    parser.add_argument("texto", nargs="*", help="texto a traduzir (opcional)")
    parser.add_argument("-d", "--direcao", choices=["auto", *PARES], default="auto",
                        help="sentido da tradução (padrão: auto)")
    parser.add_argument("--sem-puro", action="store_true",
                        help="não substituir empréstimos árabes no persa")
    parser.add_argument("--rtl", action="store_true",
                        help="corrigir exibição do persa em terminais sem suporte a RTL")
    args = parser.parse_args()

    estado = Estado(modo=args.direcao, puro=not args.sem_puro, rtl=args.rtl)
    if args.texto:
        traduzir_e_mostrar(" ".join(args.texto), args.direcao, estado, Motor(), PersaPuro())
    else:
        modo_interativo(estado)


if __name__ == "__main__":
    main()
