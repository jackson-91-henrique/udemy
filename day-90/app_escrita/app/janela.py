"""Janela principal do App Escrita, feita com Tkinter.

Como o tempo funciona nesta janela:
- Cada tecla que escreve chama `_registrar_escrita`, que cancela o
  `after()` pendente com `after_cancel()` e agenda um novo. Assim nunca
  existem dois temporizadores acumulados.
- Enquanto a contagem roda, `_tick` redesenha a barra e o alerta a cada
  50 ms. Quando o prazo chega a zero, o texto pisca em vermelho e some.
"""

from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import ttk
from typing import Optional

from api import inspiracoes, rascunhos
from app import config
from app.cores import PALETA, cor_alerta, cor_texto_legivel, misturar
from app.motor import MotorDeTempo, Situacao
from app.teclas import eh_tecla_de_escrita

FRASE_PADRAO = "Escreva o que vier à cabeça, sem julgar. Revise depois."
ALTURA_BARRA = 10
TECLAS_DE_APAGAR = ("BackSpace", "Delete")


class JanelaEscrita:
    """Monta a interface e liga os eventos às regras de tempo."""

    def __init__(self, raiz: tk.Tk) -> None:
        self.raiz = raiz
        self.motor = MotorDeTempo()
        self.concluido = False  # meta atingida: o texto fica seguro na tela
        self.apagando = False   # piscada final em andamento
        self.modo_hardcore = tk.BooleanVar(master=raiz, value=False)
        self._job_tick: Optional[str] = None
        self._job_piscada: Optional[str] = None
        self._piscadas_restantes = 0
        self._ultima_frase: Optional[str] = None
        self._logo: Optional[tk.PhotoImage] = None
        self._logo_pequeno: Optional[tk.PhotoImage] = None

        self._configurar_janela()
        self._montar_interface()
        self._ligar_eventos()
        self._novo_inspiracao()
        self._atualizar_contadores()
        self._desenhar(self.motor.situacao())
        self.texto.focus_set()

    # ------------------------------------------------------------------
    # Montagem da interface
    # ------------------------------------------------------------------
    def _configurar_janela(self) -> None:
        self.raiz.title(config.TITULO_JANELA)
        self.raiz.geometry(config.TAMANHO_JANELA)
        self.raiz.minsize(*config.TAMANHO_MINIMO)
        self.raiz.configure(bg=PALETA["fundo"])

        if config.LOGO_PNG.exists():
            self._logo = tk.PhotoImage(master=self.raiz, file=str(config.LOGO_PNG))
            self.raiz.iconphoto(True, self._logo)
            self._logo_pequeno = self._logo.subsample(2)
        if config.FAVICON_ICO.exists():
            try:
                self.raiz.iconbitmap(str(config.FAVICON_ICO))
            except tk.TclError:
                pass  # Linux e macOS não aceitam .ico; o PNG já cumpre o papel

    def _montar_interface(self) -> None:
        fundo = PALETA["fundo"]

        # Cabeçalho
        cabecalho = tk.Frame(self.raiz, bg=fundo)
        cabecalho.pack(fill="x", padx=28, pady=(22, 10))
        if self._logo_pequeno is not None:
            tk.Label(cabecalho, image=self._logo_pequeno, bg=fundo).pack(
                side="left", padx=(0, 14)
            )
        titulos = tk.Frame(cabecalho, bg=fundo)
        titulos.pack(side="left")
        tk.Label(
            titulos,
            text=config.NOME_APP,
            font=("Segoe UI Semibold", 20),
            fg=PALETA["texto"],
            bg=fundo,
        ).pack(anchor="w")
        tk.Label(
            titulos,
            text="Escreva sem parar. Se pausar, o texto some.",
            font=("Segoe UI", 10),
            fg=PALETA["suave"],
            bg=fundo,
        ).pack(anchor="w")
        self._botao(cabecalho, "Ajuda e site", self._abrir_site, fantasma=True).pack(
            side="right"
        )

        # Inspiração (não entra no texto, só ajuda a começar)
        cartao = tk.Frame(
            self.raiz,
            bg=PALETA["superficie"],
            highlightthickness=1,
            highlightbackground=PALETA["borda"],
        )
        cartao.pack(fill="x", padx=28, pady=(8, 12))
        linha = tk.Frame(cartao, bg=PALETA["superficie"])
        linha.pack(fill="x", padx=18, pady=12)
        tk.Label(
            linha,
            text="INSPIRAÇÃO",
            font=("Segoe UI Semibold", 9),
            fg=PALETA["destaque_claro"],
            bg=PALETA["superficie"],
        ).pack(side="left")
        self.lbl_inspiracao = tk.Label(
            linha,
            text="",
            font=("Segoe UI", 11, "italic"),
            fg=PALETA["texto"],
            bg=PALETA["superficie"],
            anchor="w",
            justify="left",
            wraplength=640,
        )
        self.lbl_inspiracao.pack(side="left", fill="x", expand=True, padx=14)
        self._botao(linha, "Gerar outra", self._novo_inspiracao).pack(side="right")

        # Banner de tempo: muda de cor conforme o prazo se aproxima
        self.banner = tk.Frame(
            self.raiz,
            bg=PALETA["superficie"],
            highlightthickness=1,
            highlightbackground=PALETA["borda"],
        )
        self.banner.pack(fill="x", padx=28, pady=(0, 12))
        self._topo_banner = tk.Frame(self.banner, bg=PALETA["superficie"])
        self._topo_banner.pack(fill="x", padx=18, pady=(12, 6))
        self.lbl_titulo_banner = tk.Label(
            self._topo_banner,
            text="",
            font=("Segoe UI Semibold", 10),
            bg=PALETA["superficie"],
            fg=PALETA["texto"],
        )
        self.lbl_titulo_banner.pack(side="left")
        self.lbl_contagem = tk.Label(
            self._topo_banner,
            text="",
            font=("Consolas", 13, "bold"),
            bg=PALETA["superficie"],
            fg=PALETA["texto"],
        )
        self.lbl_contagem.pack(side="right")
        self.barra = tk.Canvas(
            self.banner,
            height=ALTURA_BARRA,
            bg=PALETA["borda"],
            highlightthickness=0,
            bd=0,
        )
        self.barra.pack(fill="x", padx=18)
        self._preenchimento = self.barra.create_rectangle(
            0, 0, 0, ALTURA_BARRA, fill=PALETA["destaque"], width=0
        )
        self.lbl_mensagem = tk.Label(
            self.banner,
            text="",
            font=("Segoe UI", 10),
            anchor="w",
            bg=PALETA["superficie"],
            fg=PALETA["suave"],
        )
        self.lbl_mensagem.pack(fill="x", padx=18, pady=(8, 12))

        # Rodapé: contadores e controles (empacotado na base, antes do editor,
        # para continuar visível quando a janela for reduzida)
        rodape = tk.Frame(self.raiz, bg=fundo)
        rodape.pack(side="bottom", fill="x", padx=28, pady=(12, 18))

        linha_controles = tk.Frame(rodape, bg=fundo)
        linha_controles.pack(fill="x")
        self.lbl_palavras = tk.Label(
            linha_controles,
            text="",
            font=("Segoe UI", 10),
            fg=PALETA["suave"],
            bg=fundo,
        )
        self.lbl_palavras.pack(side="left")

        self.spin_meta = tk.Spinbox(
            linha_controles,
            from_=config.META_PALAVRAS_MINIMA,
            to=config.META_PALAVRAS_MAXIMA,
            increment=10,
            width=6,
            font=("Segoe UI", 10),
            bg=PALETA["botao"],
            fg=PALETA["texto"],
            buttonbackground=PALETA["botao"],
            insertbackground=PALETA["texto"],
            relief="flat",
            highlightthickness=0,
            command=self._atualizar_contadores,
        )
        self.spin_meta.delete(0, "end")
        self.spin_meta.insert(0, str(config.META_PALAVRAS_PADRAO))
        self.spin_meta.pack(side="right")
        tk.Label(
            linha_controles,
            text="Meta de palavras",
            font=("Segoe UI", 10),
            fg=PALETA["suave"],
            bg=fundo,
        ).pack(side="right", padx=(18, 8))
        tk.Checkbutton(
            linha_controles,
            text="Modo Hardcore",
            variable=self.modo_hardcore,
            command=self._alternar_hardcore,
            font=("Segoe UI", 10),
            bg=fundo,
            fg=PALETA["texto"],
            selectcolor=PALETA["editor"],
            activebackground=fundo,
            activeforeground=PALETA["texto"],
            highlightthickness=0,
            bd=0,
        ).pack(side="right")

        linha_acoes = tk.Frame(rodape, bg=fundo)
        linha_acoes.pack(fill="x", pady=(10, 0))
        self._botao(
            linha_acoes, "Tentar novamente", self._tentar_novamente, destaque=True
        ).pack(side="right")
        self._botao(linha_acoes, "Salvar .txt", self._salvar).pack(side="right", padx=8)
        self._botao(linha_acoes, "Copiar", self._copiar).pack(side="right")
        self.lbl_status = tk.Label(
            linha_acoes,
            text="",
            font=("Segoe UI", 10),
            fg=PALETA["texto"],
            bg=fundo,
            anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        # Área de escrita: ocupa o espaço que sobrar entre o banner e o rodapé
        moldura = tk.Frame(self.raiz, bg=PALETA["borda"])
        moldura.pack(fill="both", expand=True, padx=28)
        area = tk.Frame(moldura, bg=PALETA["editor"])
        area.pack(fill="both", expand=True, padx=1, pady=1)
        rolagem = ttk.Scrollbar(area, orient="vertical")
        rolagem.pack(side="right", fill="y")
        self.texto = tk.Text(
            area,
            wrap="word",
            undo=True,
            font=("Segoe UI", 15),
            spacing2=6,
            bg=PALETA["editor"],
            fg=PALETA["texto"],
            insertbackground=PALETA["destaque_claro"],
            selectbackground=PALETA["destaque"],
            selectforeground="#FFFFFF",
            bd=0,
            highlightthickness=0,
            padx=26,
            pady=22,
        )
        self.texto.pack(side="left", fill="both", expand=True)
        self.texto.configure(yscrollcommand=rolagem.set)
        rolagem.configure(command=self.texto.yview)

    def _botao(
        self,
        pai: tk.Misc,
        texto: str,
        comando,
        destaque: bool = False,
        fantasma: bool = False,
    ) -> tk.Button:
        if destaque:
            fundo, fundo_hover, cor = PALETA["destaque"], PALETA["destaque_claro"], "#0B1020"
        elif fantasma:
            fundo, fundo_hover, cor = PALETA["fundo"], PALETA["botao"], PALETA["texto"]
        else:
            fundo, fundo_hover, cor = PALETA["botao"], PALETA["botao_hover"], PALETA["texto"]

        botao = tk.Button(
            pai,
            text=texto,
            command=comando,
            font=("Segoe UI Semibold", 10),
            bg=fundo,
            fg=cor,
            activebackground=fundo_hover,
            activeforeground=cor,
            relief="flat",
            bd=0,
            padx=14,
            pady=7,
            cursor="hand2",
            highlightthickness=0,
        )
        botao.bind("<Enter>", lambda _e: botao.configure(bg=fundo_hover))
        botao.bind("<Leave>", lambda _e: botao.configure(bg=fundo))
        return botao

    def _ligar_eventos(self) -> None:
        self.texto.bind("<KeyPress>", self._ao_tecla)
        self.texto.bind("<KeyRelease>", lambda _e: self._atualizar_contadores())
        self.texto.bind("<<Paste>>", self._ao_colar)
        self.texto.bind("<<Cut>>", self._ao_recortar)
        self.barra.bind("<Configure>", lambda _e: self._desenhar(self.motor.situacao()))
        self.raiz.bind("<Control-s>", lambda _e: self._salvar())
        self.raiz.bind("<Control-S>", lambda _e: self._salvar())

    # ------------------------------------------------------------------
    # Entrada do usuário
    # ------------------------------------------------------------------
    def _ao_tecla(self, evento: tk.Event) -> Optional[str]:
        if self.apagando:
            return "break"  # texto travado durante a piscada final
        if self.modo_hardcore.get() and evento.keysym in TECLAS_DE_APAGAR:
            return "break"  # no Hardcore não dá para corrigir
        if eh_tecla_de_escrita(evento.keysym, evento.char):
            self._registrar_escrita()
        return None  # Shift, setas, Ctrl etc. não reiniciam a contagem

    def _ao_colar(self, _evento: tk.Event) -> Optional[str]:
        if self.apagando:
            return "break"
        self._registrar_escrita()
        return None

    def _ao_recortar(self, _evento: tk.Event) -> Optional[str]:
        if self.apagando or self.modo_hardcore.get():
            return "break"
        self._registrar_escrita()
        return None

    def _registrar_escrita(self) -> None:
        """Reinicia a contagem. Existe no máximo um `_tick` agendado."""
        if self.concluido:
            return
        self.motor.registrar_escrita()
        if self._job_tick is not None:
            self.raiz.after_cancel(self._job_tick)
        self._job_tick = self.raiz.after(config.INTERVALO_ATUALIZACAO_MS, self._tick)

    # ------------------------------------------------------------------
    # Ciclo do tempo
    # ------------------------------------------------------------------
    def _tick(self) -> None:
        self._job_tick = None
        if self.apagando:
            return

        palavras = self._atualizar_contadores()
        if not self.concluido and palavras >= self._ler_meta():
            self._concluir()

        situacao = self.motor.situacao()
        if situacao.expirado:
            self._expirar()
            return

        self._desenhar(situacao)
        if situacao.ativo:
            self._job_tick = self.raiz.after(config.INTERVALO_ATUALIZACAO_MS, self._tick)

    def _concluir(self) -> None:
        self.concluido = True
        self.motor.parar()
        self._mensagem("Meta atingida! O texto está seguro: copie ou salve quando quiser.")

    def _expirar(self) -> None:
        self.motor.parar()
        if not self._obter_texto().strip():
            self._desenhar(self.motor.situacao())
            return

        self.apagando = True
        self.texto.configure(state="disabled")
        self._pintar(
            fundo=PALETA["piscada"],
            fg="#FFFFFF",
            suave="#FFE4E6",
            titulo="Tempo esgotado",
            contagem="0.0 s",
            mensagem="Apagando o texto...",
            progresso=0.0,
            barra="#FFFFFF",
            trilha="#7F1D1D",
        )
        self._piscadas_restantes = config.QUANTIDADE_PISCADAS * 2
        self._piscar()

    def _piscar(self) -> None:
        self._job_piscada = None
        if self._piscadas_restantes <= 0:
            self._apagar_texto()
            return
        acesa = self._piscadas_restantes % 2 == 0
        self.texto.configure(bg=PALETA["piscada"] if acesa else PALETA["editor"])
        self._piscadas_restantes -= 1
        self._job_piscada = self.raiz.after(config.DURACAO_PISCADA_MS, self._piscar)

    def _apagar_texto(self) -> None:
        self.apagando = False
        self._limpar_editor()
        self._novo_inspiracao()
        self._desenhar(self.motor.situacao())
        self._mensagem('O texto desapareceu. Digite de novo ou use "Tentar novamente".')

    def _tentar_novamente(self) -> None:
        self._cancelar_agendamentos()
        self.apagando = False
        self.concluido = False
        self.motor.parar()
        self._limpar_editor()
        self._novo_inspiracao()
        self._desenhar(self.motor.situacao())
        self._mensagem("Página limpa. Comece de novo!")
        self.texto.focus_set()

    def _cancelar_agendamentos(self) -> None:
        if self._job_tick is not None:
            self.raiz.after_cancel(self._job_tick)
            self._job_tick = None
        if self._job_piscada is not None:
            self.raiz.after_cancel(self._job_piscada)
            self._job_piscada = None

    # ------------------------------------------------------------------
    # Ações dos botões
    # ------------------------------------------------------------------
    def _copiar(self) -> None:
        texto = self._obter_texto()
        if not texto.strip():
            self._mensagem("Não há texto para copiar ainda.")
            return
        self.raiz.clipboard_clear()
        self.raiz.clipboard_append(texto)
        self._mensagem("Texto copiado. Cole onde quiser com Ctrl+V.")

    def _salvar(self) -> None:
        try:
            arquivo = rascunhos.salvar_rascunho(self._obter_texto())
        except ValueError:
            self._mensagem("Ainda não há texto para salvar.")
        except OSError as erro:
            self._mensagem(f"Não consegui salvar o arquivo: {erro}")
        else:
            self._mensagem(f"Salvo em instance/rascunhos/{arquivo.name}")

    def _abrir_site(self) -> None:
        if not config.SITE_INDEX.exists():
            self._mensagem("Não encontrei o arquivo web/index.html.")
            return
        webbrowser.open(config.SITE_INDEX.as_uri())

    def _novo_inspiracao(self) -> None:
        try:
            frase = inspiracoes.obter_inspiracao(anterior=self._ultima_frase)
        except (OSError, ValueError):
            frase = FRASE_PADRAO
        self._ultima_frase = frase
        self.lbl_inspiracao.configure(text=f"“{frase}”")

    def _alternar_hardcore(self) -> None:
        oculto = self.modo_hardcore.get()
        self.texto.configure(fg=PALETA["editor"] if oculto else PALETA["texto"])
        if oculto:
            self._mensagem("Modo Hardcore: o texto fica oculto e o Backspace está desligado.")
        else:
            self._mensagem("Modo Hardcore desligado. Seu texto volta a aparecer.")

    # ------------------------------------------------------------------
    # Desenho
    # ------------------------------------------------------------------
    def _desenhar(self, situacao: Situacao) -> None:
        if self.apagando:
            return  # a piscada final tem visual próprio

        if self.concluido:
            self._pintar(
                fundo=PALETA["seguro_fundo"],
                fg=PALETA["seguro"],
                suave=PALETA["seguro"],
                titulo="Meta atingida",
                contagem="Seguro",
                mensagem="Seu texto está salvo na tela. Copie ou salve quando quiser.",
                progresso=1.0,
                barra=PALETA["seguro"],
                trilha=PALETA["borda"],
            )
        elif situacao.em_alerta:
            fundo = cor_alerta(situacao.nivel_alerta)
            fg = cor_texto_legivel(fundo)
            segundos = f"{situacao.restante:0.1f}"
            self._pintar(
                fundo=fundo,
                fg=fg,
                suave=fg,
                titulo="Atenção: o tempo está acabando",
                contagem=f"{segundos} s",
                mensagem=f"Continue escrevendo! Sem digitar, o texto some em {segundos} s.",
                progresso=situacao.progresso,
                barra=fg,
                trilha=misturar(fundo, fg, 0.25),
            )
        elif situacao.ativo:
            self._pintar(
                fundo=PALETA["superficie"],
                fg=PALETA["texto"],
                suave=PALETA["suave"],
                titulo="Tempo restante",
                contagem=f"{situacao.restante:0.1f} s",
                mensagem="Ótimo ritmo. Continue escrevendo sem pausas.",
                progresso=situacao.progresso,
                barra=PALETA["seguro"],
                trilha=PALETA["borda"],
            )
        else:
            self._pintar(
                fundo=PALETA["superficie"],
                fg=PALETA["texto"],
                suave=PALETA["suave"],
                titulo="Tempo restante",
                contagem=f"{config.LIMITE_INATIVIDADE:0.1f} s",
                mensagem=(
                    "Comece a escrever. Se parar por "
                    f"{config.LIMITE_INATIVIDADE:g} segundos, o texto some."
                ),
                progresso=1.0,
                barra=PALETA["destaque"],
                trilha=PALETA["borda"],
            )

    def _pintar(
        self,
        *,
        fundo: str,
        fg: str,
        suave: str,
        titulo: str,
        contagem: str,
        mensagem: str,
        progresso: float,
        barra: str,
        trilha: str,
    ) -> None:
        self.banner.configure(bg=fundo)
        self._topo_banner.configure(bg=fundo)
        self.lbl_titulo_banner.configure(text=titulo, bg=fundo, fg=fg)
        self.lbl_contagem.configure(text=contagem, bg=fundo, fg=fg)
        self.lbl_mensagem.configure(text=mensagem, bg=fundo, fg=suave)

        self.barra.configure(bg=trilha)
        largura = max(1, self.barra.winfo_width())
        proporcao = max(0.0, min(1.0, progresso))
        self.barra.coords(self._preenchimento, 0, 0, largura * proporcao, ALTURA_BARRA)
        self.barra.itemconfigure(self._preenchimento, fill=barra)

    # ------------------------------------------------------------------
    # Utilitários
    # ------------------------------------------------------------------
    def _limpar_editor(self) -> None:
        self.texto.configure(state="normal", bg=PALETA["editor"])
        self.texto.delete("1.0", "end")
        self.texto.edit_reset()  # apaga também o histórico de desfazer
        self._atualizar_contadores()

    def _atualizar_contadores(self) -> int:
        texto = self._obter_texto()
        palavras = len(texto.split())
        self.lbl_palavras.configure(
            text=f"{palavras} de {self._ler_meta()} palavras   ·   {len(texto)} caracteres"
        )
        return palavras

    def _ler_meta(self) -> int:
        try:
            valor = int(self.spin_meta.get())
        except ValueError:
            valor = config.META_PALAVRAS_PADRAO
        return max(config.META_PALAVRAS_MINIMA, min(valor, config.META_PALAVRAS_MAXIMA))

    def _obter_texto(self) -> str:
        return self.texto.get("1.0", "end-1c")

    def _mensagem(self, texto: str) -> None:
        self.lbl_status.configure(text=texto)
