from django.db import models
from django.conf import settings
from decimal import Decimal


class Cliente(models.Model):
    nome = models.CharField(max_length=200, db_index=True)
    cpf_cnpj = models.CharField(max_length=18, blank=True, db_index=True)
    telefone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    endereco = models.TextField(blank=True)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'clientes'
        ordering = ['nome']

    def __str__(self):
        return self.nome

    @property
    def cpf_cnpj_mascarado(self):
        v = ''.join(filter(str.isdigit, self.cpf_cnpj))
        if len(v) == 11:
            return f'{v[:3]}.***.*{v[8]}-{v[9:]}'
        if len(v) == 14:
            return f'{v[:2]}.***.***/***{v[11]}-{v[12:]}'
        return self.cpf_cnpj


class Venda(models.Model):
    STATUS_CHOICES = [
        ('ABERTA', 'Aberta'),
        ('FINALIZADA', 'Finalizada'),
        ('CANCELADA', 'Cancelada'),
        ('ESTORNADA', 'Estornada'),
    ]
    PAGAMENTO_STATUS_CHOICES = [
        ('PENDENTE', 'Pendente'),
        ('APROVADO', 'Aprovado'),
        ('RECUSADO', 'Recusado'),
        ('CANCELADO', 'Cancelado'),
        ('ESTORNADO', 'Estornado'),
    ]
    FORMA_PAGAMENTO_CHOICES = [
        ('PIX', 'Pix'),
        ('CARTAO_CREDITO', 'Cartao de Credito'),
        ('CARTAO_DEBITO', 'Cartao de Debito'),
        ('DINHEIRO', 'Dinheiro'),
        ('BOLETO', 'Boleto'),
    ]

    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, null=True, blank=True, related_name='vendas'
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='vendas'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ABERTA', db_index=True)
    valor_bruto = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    desconto = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    valor_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    forma_pagamento = models.CharField(max_length=20, choices=FORMA_PAGAMENTO_CHOICES, blank=True)
    pagamento_status = models.CharField(
        max_length=20, choices=PAGAMENTO_STATUS_CHOICES, default='PENDENTE'
    )
    observacao = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)
    finalizado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'vendas'
        ordering = ['-criado_em']

    def __str__(self):
        return f'Venda #{self.pk} - {self.get_status_display()}'

    def calcular_totais(self):
        from django.db.models import Sum
        total = self.itens.aggregate(t=Sum('valor_total'))['t'] or Decimal('0')
        self.valor_bruto = total
        self.valor_total = total - self.desconto
        self.save(update_fields=['valor_bruto', 'valor_total'])


class ItemVenda(models.Model):
    venda = models.ForeignKey(Venda, on_delete=models.CASCADE, related_name='itens')
    produto = models.ForeignKey('produtos.Produto', on_delete=models.PROTECT)
    quantidade = models.IntegerField()
    valor_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    desconto = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    valor_total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = 'itens_venda'

    def save(self, *args, **kwargs):
        self.valor_total = (self.valor_unitario * self.quantidade) - self.desconto
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.quantidade}x {self.produto.nome}'


class Pagamento(models.Model):
    TIPO_CHOICES = [
        ('PIX', 'Pix'),
        ('CARTAO_CREDITO', 'Cartao de Credito'),
        ('CARTAO_DEBITO', 'Cartao de Debito'),
        ('DINHEIRO', 'Dinheiro'),
        ('BOLETO', 'Boleto'),
    ]
    STATUS_CHOICES = [
        ('PENDENTE', 'Pendente'),
        ('APROVADO', 'Aprovado'),
        ('RECUSADO', 'Recusado'),
        ('CANCELADO', 'Cancelado'),
        ('ESTORNADO', 'Estornado'),
    ]

    venda = models.ForeignKey(Venda, on_delete=models.PROTECT, related_name='pagamentos')
    tipo_pagamento = models.CharField(max_length=20, choices=TIPO_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDENTE')
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    gateway = models.CharField(max_length=50, blank=True)
    transaction_id = models.CharField(max_length=255, blank=True, db_index=True)
    nsu = models.CharField(max_length=50, blank=True)
    authorization_code = models.CharField(max_length=50, blank=True)
    qr_code = models.TextField(blank=True)
    pix_copia_cola = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    confirmado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'pagamentos'
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.get_tipo_pagamento_display()} R${self.valor} - {self.get_status_display()}'


class CupomFiscal(models.Model):
    TIPO_CHOICES = [
        ('NFC-E', 'NFC-e'),
        ('SAT', 'SAT'),
        ('NF-E', 'NF-e'),
    ]
    STATUS_CHOICES = [
        ('PENDENTE', 'Pendente'),
        ('AUTORIZADO', 'Autorizado'),
        ('REJEITADO', 'Rejeitado'),
        ('CANCELADO', 'Cancelado'),
    ]

    venda = models.OneToOneField(Venda, on_delete=models.PROTECT, related_name='cupom_fiscal')
    tipo_documento = models.CharField(max_length=10, choices=TIPO_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDENTE')
    chave_acesso = models.CharField(max_length=44, blank=True, db_index=True)
    protocolo = models.CharField(max_length=50, blank=True)
    xml = models.TextField(blank=True)
    danfe_pdf = models.FileField(upload_to='fiscal/danfe/', blank=True, null=True)
    motivo_rejeicao = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cupons_fiscais'
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.tipo_documento} - {self.get_status_display()} - Venda #{self.venda_id}'


class LogAuditoria(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='logs'
    )
    acao = models.CharField(max_length=100, db_index=True)
    tabela_afetada = models.CharField(max_length=100, db_index=True)
    registro_id = models.BigIntegerField(null=True, blank=True)
    dados_antes = models.JSONField(null=True, blank=True)
    dados_depois = models.JSONField(null=True, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'logs_auditoria'
        ordering = ['-criado_em']

    def __str__(self):
        return f'{self.acao} em {self.tabela_afetada} #{self.registro_id}'
