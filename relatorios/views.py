from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum, Count, F
import openpyxl
from datetime import timedelta

from vendas.models import Venda, ItemVenda
from estoque.models import Estoque, MovimentacaoEstoque
from accounts.permissions import PerfilRequiredMixin, perfil_required


@login_required
def dashboard(request):
    hoje = timezone.localdate()
    inicio_mes = hoje.replace(day=1)

    vendas_hoje = Venda.objects.filter(
        status='FINALIZADA', finalizado_em__date=hoje
    ).aggregate(total=Sum('valor_total'), qtd=Count('id'))

    vendas_mes = Venda.objects.filter(
        status='FINALIZADA', finalizado_em__date__gte=inicio_mes
    ).aggregate(total=Sum('valor_total'), qtd=Count('id'))

    from estoque.services import produtos_estoque_baixo
    alertas = produtos_estoque_baixo().count()

    ctx = {
        'vendas_hoje': vendas_hoje,
        'vendas_mes': vendas_mes,
        'alertas_estoque': alertas,
    }
    return render(request, 'relatorios/dashboard.html', ctx)


@login_required
@perfil_required('gerente', 'financeiro')
def relatorio_vendas(request):
    data_ini = request.GET.get('data_ini', (timezone.localdate() - timedelta(days=30)).isoformat())
    data_fim = request.GET.get('data_fim', timezone.localdate().isoformat())

    vendas = Venda.objects.filter(
        finalizado_em__date__gte=data_ini,
        finalizado_em__date__lte=data_fim,
        status='FINALIZADA',
    ).select_related('cliente', 'usuario').order_by('-finalizado_em')

    totais = vendas.aggregate(
        total=Sum('valor_total'),
        qtd=Count('id'),
        desconto=Sum('desconto'),
    )

    por_forma = vendas.values('forma_pagamento').annotate(
        total=Sum('valor_total'), qtd=Count('id')
    )

    ctx = {
        'vendas': vendas,
        'totais': totais,
        'por_forma': por_forma,
        'data_ini': data_ini,
        'data_fim': data_fim,
    }
    return render(request, 'relatorios/vendas.html', ctx)


@login_required
@perfil_required('gerente', 'estoquista', 'financeiro')
def relatorio_estoque(request):
    estoques = Estoque.objects.select_related(
        'produto', 'produto__categoria'
    ).order_by('produto__nome')

    ctx = {'estoques': estoques}
    return render(request, 'relatorios/estoque.html', ctx)


@login_required
@perfil_required('gerente', 'estoquista')
def relatorio_movimentacoes(request):
    data_ini = request.GET.get('data_ini', (timezone.localdate() - timedelta(days=7)).isoformat())
    data_fim = request.GET.get('data_fim', timezone.localdate().isoformat())

    movs = MovimentacaoEstoque.objects.filter(
        criado_em__date__gte=data_ini,
        criado_em__date__lte=data_fim,
    ).select_related('produto', 'usuario').order_by('-criado_em')

    ctx = {'movimentacoes': movs, 'data_ini': data_ini, 'data_fim': data_fim}
    return render(request, 'relatorios/movimentacoes.html', ctx)


@login_required
@perfil_required('gerente', 'financeiro')
def exportar_vendas_xlsx(request):
    data_ini = request.GET.get('data_ini', (timezone.localdate() - timedelta(days=30)).isoformat())
    data_fim = request.GET.get('data_fim', timezone.localdate().isoformat())

    vendas = Venda.objects.filter(
        finalizado_em__date__gte=data_ini,
        finalizado_em__date__lte=data_fim,
        status='FINALIZADA',
    ).select_related('cliente', 'usuario')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Vendas'
    ws.append(['ID', 'Data', 'Cliente', 'Vendedor', 'Forma Pagamento', 'Desconto', 'Total'])

    for v in vendas:
        ws.append([
            v.pk,
            v.finalizado_em.strftime('%d/%m/%Y %H:%M') if v.finalizado_em else '',
            v.cliente.nome if v.cliente else 'Consumidor Final',
            v.usuario.nome,
            v.get_forma_pagamento_display(),
            float(v.desconto),
            float(v.valor_total),
        ])

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=vendas_{data_ini}_{data_fim}.xlsx'
    wb.save(response)
    return response


@login_required
@perfil_required('gerente', 'estoquista', 'financeiro')
def exportar_estoque_xlsx(request):
    estoques = Estoque.objects.select_related('produto', 'produto__categoria')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Estoque'
    ws.append(['Codigo', 'Nome', 'Categoria', 'Qtd Atual', 'Estoque Minimo', 'Preco Venda'])

    for e in estoques:
        ws.append([
            e.produto.codigo_interno,
            e.produto.nome,
            e.produto.categoria.nome,
            e.quantidade_atual,
            e.produto.estoque_minimo,
            float(e.produto.preco_venda),
        ])

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=estoque.xlsx'
    wb.save(response)
    return response
