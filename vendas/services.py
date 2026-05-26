from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal

from .models import Venda, ItemVenda, Pagamento, LogAuditoria
from estoque.services import saida_estoque, devolucao_estoque
from core.middleware import get_current_request


def _log(usuario, acao, tabela, registro_id, antes=None, depois=None):
    request = get_current_request()
    ip = None
    if request:
        ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR'))
    LogAuditoria.objects.create(
        usuario=usuario,
        acao=acao,
        tabela_afetada=tabela,
        registro_id=registro_id,
        dados_antes=antes,
        dados_depois=depois,
        ip=ip,
    )


@transaction.atomic
def criar_venda(usuario, cliente=None):
    venda = Venda.objects.create(usuario=usuario, cliente=cliente)
    _log(usuario, 'CRIAR_VENDA', 'vendas', venda.pk, depois={'status': 'ABERTA'})
    return venda


@transaction.atomic
def adicionar_item(venda, produto, quantidade, valor_unitario=None, desconto=Decimal('0')):
    if venda.status != 'ABERTA':
        raise ValidationError('Nao e possivel adicionar itens a uma venda nao aberta.')

    from estoque.models import Estoque
    estoque, _ = Estoque.objects.get_or_create(produto=produto)
    if estoque.quantidade_atual < quantidade:
        raise ValidationError(
            f'Estoque insuficiente: {produto.nome}. Disponivel: {estoque.quantidade_atual}.'
        )

    preco = valor_unitario or produto.preco_venda
    item, created = ItemVenda.objects.get_or_create(
        venda=venda,
        produto=produto,
        defaults={'quantidade': quantidade, 'valor_unitario': preco, 'desconto': desconto, 'valor_total': 0},
    )
    if not created:
        item.quantidade += quantidade
        item.save()

    venda.calcular_totais()
    return item


@transaction.atomic
def remover_item(venda, item_id):
    if venda.status != 'ABERTA':
        raise ValidationError('Venda nao esta aberta.')
    ItemVenda.objects.filter(pk=item_id, venda=venda).delete()
    venda.calcular_totais()


@transaction.atomic
def aplicar_desconto(venda, valor_desconto, usuario):
    from django.conf import settings
    limite = settings.DESCONTO_MAXIMO.get(usuario.perfil, 0)
    if venda.valor_bruto > 0:
        pct = (valor_desconto / venda.valor_bruto * 100)
        if pct > limite:
            raise ValidationError(f'Desconto maximo para seu perfil: {limite}%.')
    venda.desconto = valor_desconto
    venda.valor_total = venda.valor_bruto - valor_desconto
    venda.save(update_fields=['desconto', 'valor_total'])


@transaction.atomic
def finalizar_venda(venda, forma_pagamento, usuario):
    if venda.status != 'ABERTA':
        raise ValidationError('Venda nao esta aberta.')
    if not venda.itens.exists():
        raise ValidationError('Venda sem itens.')

    for item in venda.itens.select_related('produto').all():
        saida_estoque(item.produto, item.quantidade, usuario, venda=venda, motivo=f'Venda #{venda.pk}')

    venda.status = 'FINALIZADA'
    venda.forma_pagamento = forma_pagamento
    venda.pagamento_status = 'APROVADO'
    venda.finalizado_em = timezone.now()
    venda.save()

    _log(usuario, 'FINALIZAR_VENDA', 'vendas', venda.pk, depois={'status': 'FINALIZADA'})
    return venda


@transaction.atomic
def cancelar_venda(venda, usuario, motivo=''):
    if venda.status not in ('ABERTA', 'FINALIZADA'):
        raise ValidationError('Esta venda nao pode ser cancelada.')

    if venda.status == 'FINALIZADA':
        for item in venda.itens.select_related('produto').all():
            devolucao_estoque(item.produto, item.quantidade, usuario, motivo=f'Cancelamento venda #{venda.pk}', venda=venda)

    antes = {'status': venda.status}
    venda.status = 'CANCELADA'
    venda.save(update_fields=['status'])
    _log(usuario, 'CANCELAR_VENDA', 'vendas', venda.pk, antes=antes, depois={'status': 'CANCELADA', 'motivo': motivo})
    return venda
