from django.db import models


class Categoria(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        db_table = 'categorias'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Produto(models.Model):
    codigo_interno = models.CharField(max_length=50, unique=True)
    codigo_barras = models.CharField(max_length=50, blank=True, db_index=True)
    nome = models.CharField(max_length=200, db_index=True)
    descricao = models.TextField(blank=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='produtos')
    marca = models.CharField(max_length=100, blank=True)
    preco_custo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    preco_venda = models.DecimalField(max_digits=12, decimal_places=2)
    estoque_minimo = models.IntegerField(default=0)
    ativo = models.BooleanField(default=True, db_index=True)
    imagem = models.ImageField(upload_to='produtos/', blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'produtos'
        ordering = ['nome']

    def __str__(self):
        return f'{self.codigo_interno} - {self.nome}'

    @property
    def margem_lucro(self):
        if self.preco_custo and self.preco_custo > 0:
            return ((self.preco_venda - self.preco_custo) / self.preco_custo * 100).quantize(__import__('decimal').Decimal('0.01'))
        return None

    @property
    def estoque_atual(self):
        from estoque.models import Estoque
        try:
            return self.estoque.quantidade_atual
        except Estoque.DoesNotExist:
            return 0

    @property
    def estoque_baixo(self):
        return self.estoque_atual <= self.estoque_minimo
