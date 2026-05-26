from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Estoque, MovimentacaoEstoque
from produtos.models import Produto


def _registrar_movimentacao(produto, tipo, quantidade, usuario, motivo='', venda=None):
    estoque, _ = Estoque.objects.get_or_create(produto=produto)
    quantidade_antes = estoque.quantidade_atual

    if tipo == 'ENTRADA' or tipo == 'DEVOLUCAO':
        estoque.quantidade_atual += quantidade
    elif tipo == 'SAIDA':
        if estoque.quantidade_atual < quantidade:
            raise ValidationError(
                f'Estoque insuficiente para {produto.nome}. '
                f'Disponivel: {estoque.quantidade_atual}, solicitado: {quantidade}.'
            )
        estoque.quantidade_atual -= quantidade
    elif tipo == 'AJUSTE':
        estoque.quantidade_atual = quantidade

    estoque.save()

    MovimentacaoEstoque.objects.create(
        produto=produto,
        tipo_movimento=tipo,
        quantidade=quantidade,
        motivo=motivo,
        usuario=usuario,
        venda=venda,
        quantidade_antes=quantidade_antes,
        quantidade_depois=estoque.quantidade_atual,
    )
    return estoque


@transaction.atomic
def entrada_estoque(produto, quantidade, usuario, motivo='Entrada manual'):
    if quantidade <= 0:
        raise ValidationError('Quantidade deve ser maior que zero.')
    return _registrar_movimentacao(produto, 'ENTRADA', quantidade, usuario, motivo)


@transaction.atomic
def saida_estoque(produto, quantidade, usuario, motivo='Saida manual', venda=None):
    if quantidade <= 0:
        raise ValidationError('Quantidade deve ser maior que zero.')
    return _registrar_movimentacao(produto, 'SAIDA', quantidade, usuario, motivo, venda)


@transaction.atomic
def ajuste_estoque(produto, nova_quantidade, usuario, motivo='Ajuste de inventario'):
    if nova_quantidade < 0:
        raise ValidationError('Quantidade nao pode ser negativa.')
    return _registrar_movimentacao(produto, 'AJUSTE', nova_quantidade, usuario, motivo)


@transaction.atomic
def devolucao_estoque(produto, quantidade, usuario, motivo='Devolucao', venda=None):
    if quantidade <= 0:
        raise ValidationError('Quantidade deve ser maior que zero.')
    return _registrar_movimentacao(produto, 'DEVOLUCAO', quantidade, usuario, motivo, venda)


@transaction.atomic
def entrada_em_massa(linhas, usuario, motivo='Entrada em massa'):
    """
    linhas: lista de dicts {'produto': Produto, 'quantidade': int}
    Retorna {'ok': [...], 'erros': [...]}
    """
    ok = []
    erros = []
    for item in linhas:
        produto = item.get('produto')
        qtd = item.get('quantidade', 0)
        try:
            if qtd <= 0:
                raise ValidationError('Quantidade deve ser maior que zero.')
            _registrar_movimentacao(produto, 'ENTRADA', qtd, usuario, motivo)
            ok.append({'produto': produto.nome, 'quantidade': qtd})
        except (ValidationError, Exception) as e:
            erros.append({'produto': produto.nome if produto else '?', 'erro': str(e)})
    return {'ok': ok, 'erros': erros}


def entrada_csv(arquivo, usuario, motivo='Entrada via CSV'):
    """
    Processa CSV com colunas: codigo_interno,quantidade
    Retorna resultado de entrada_em_massa.
    """
    import csv, io
    linhas = []
    erros_parse = []
    texto = arquivo.read().decode('utf-8-sig')
    reader = csv.DictReader(io.StringIO(texto))
    for i, row in enumerate(reader, start=2):
        codigo = (row.get('codigo_interno') or '').strip()
        try:
            qtd = int((row.get('quantidade') or '0').strip())
        except ValueError:
            erros_parse.append({'produto': codigo, 'erro': f'Linha {i}: quantidade invalida'})
            continue
        try:
            produto = Produto.objects.get(codigo_interno=codigo, ativo=True)
            linhas.append({'produto': produto, 'quantidade': qtd})
        except Produto.DoesNotExist:
            erros_parse.append({'produto': codigo, 'erro': f'Codigo nao encontrado: {codigo}'})
    resultado = entrada_em_massa(linhas, usuario, motivo)
    resultado['erros'] = erros_parse + resultado['erros']
    return resultado


def produtos_estoque_baixo():
    from django.db.models import F
    return Produto.objects.filter(
        ativo=True,
        estoque__quantidade_atual__lte=F('estoque_minimo'),
    ).select_related('estoque', 'categoria')
