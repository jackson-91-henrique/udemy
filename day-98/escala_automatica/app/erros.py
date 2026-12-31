class ServicoErro(Exception):
    """Erro de regra de negócio. As rotas convertem em JSON ou texto."""

    def __init__(self, mensagem, codigo="ERRO", status=422, motivos=None, extra=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.codigo = codigo
        self.status = status
        self.motivos = motivos or []
        self.extra = extra or {}

    def to_dict(self):
        dados = {"erro": self.mensagem, "codigo": self.codigo, "motivos": self.motivos}
        dados.update(self.extra)
        return dados
