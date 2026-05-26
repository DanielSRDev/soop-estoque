from django.db import models
from django.conf import settings


class Estoque(models.Model):
    produto = models.OneToOneField(
        'produtos.Produto', on_delete=models.PROTECT, related_name='estoque'
    )
    quantidade_atual = models.IntegerField(default=0)
    local_estoque = models.CharField(max_length=100, blank=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'estoque'

    def __str__(self):
        return f'{self.produto.nome}: {self.quantidade_atual}'


class MovimentacaoEstoque(models.Model):
    TIPO_CHOICES = [
        ('ENTRADA', 'Entrada'),
        ('SAIDA', 'Saida'),
        ('AJUSTE', 'Ajuste'),
        ('DEVOLUCAO', 'Devolucao'),
    ]

    produto = models.ForeignKey(
        'produtos.Produto', on_delete=models.PROTECT, related_name='movimentacoes'
    )
    tipo_movimento = models.CharField(max_length=20, choices=TIPO_CHOICES, db_index=True)
    quantidade = models.IntegerField()
    motivo = models.CharField(max_length=255, blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='movimentacoes'
    )
    venda = models.ForeignKey(
        'vendas.Venda', on_delete=models.SET_NULL, null=True, blank=True, related_name='movimentacoes'
    )
    quantidade_antes = models.IntegerField()
    quantidade_depois = models.IntegerField()
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'movimentacoes_estoque'
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.tipo_movimento} {self.quantidade}x {self.produto.nome}'
