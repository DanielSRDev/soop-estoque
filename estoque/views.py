from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError, PermissionDenied

from .models import Estoque, MovimentacaoEstoque
from . import services as estoque_services
from produtos.models import Produto
from accounts.permissions import PerfilRequiredMixin


class EstoqueListView(PerfilRequiredMixin, ListView):
    perfis_permitidos = ['gerente', 'estoquista', 'financeiro']
    template_name = 'estoque/estoque_list.html'
    context_object_name = 'estoques'
    paginate_by = 30

    def get_queryset(self):
        return Estoque.objects.select_related('produto', 'produto__categoria').order_by('produto__nome')


class MovimentacaoListView(PerfilRequiredMixin, ListView):
    perfis_permitidos = ['gerente', 'estoquista', 'financeiro']
    model = MovimentacaoEstoque
    template_name = 'estoque/movimentacao_list.html'
    context_object_name = 'movimentacoes'
    paginate_by = 50

    def get_queryset(self):
        qs = MovimentacaoEstoque.objects.select_related('produto', 'usuario', 'venda')
        produto_id = self.request.GET.get('produto')
        tipo = self.request.GET.get('tipo')
        if produto_id:
            qs = qs.filter(produto_id=produto_id)
        if tipo:
            qs = qs.filter(tipo_movimento=tipo)
        return qs


def _check_estoquista(user):
    if user.perfil not in ('admin', 'gerente', 'estoquista'):
        raise PermissionDenied


@login_required
def entrada_estoque(request, produto_pk):
    _check_estoquista(request.user)
    produto = get_object_or_404(Produto, pk=produto_pk)
    if request.method == 'POST':
        try:
            qtd = int(request.POST.get('quantidade', 0))
            motivo = request.POST.get('motivo', 'Entrada manual')
            estoque_services.entrada_estoque(produto, qtd, request.user, motivo)
            messages.success(request, f'Entrada de {qtd} unidades registrada.')
        except (ValidationError, ValueError) as e:
            messages.error(request, str(e))
    return redirect('estoque:estoque_list')


@login_required
def saida_estoque(request, produto_pk):
    _check_estoquista(request.user)
    produto = get_object_or_404(Produto, pk=produto_pk)
    if request.method == 'POST':
        try:
            qtd = int(request.POST.get('quantidade', 0))
            motivo = request.POST.get('motivo', 'Saida manual')
            estoque_services.saida_estoque(produto, qtd, request.user, motivo)
            messages.success(request, f'Saida de {qtd} unidades registrada.')
        except (ValidationError, ValueError) as e:
            messages.error(request, str(e))
    return redirect('estoque:estoque_list')


@login_required
def ajuste_estoque(request, produto_pk):
    _check_estoquista(request.user)
    produto = get_object_or_404(Produto, pk=produto_pk)
    if request.method == 'POST':
        try:
            nova_qtd = int(request.POST.get('quantidade', 0))
            motivo = request.POST.get('motivo', 'Ajuste de inventario')
            estoque_services.ajuste_estoque(produto, nova_qtd, request.user, motivo)
            messages.success(request, f'Estoque ajustado para {nova_qtd} unidades.')
        except (ValidationError, ValueError) as e:
            messages.error(request, str(e))
    return redirect('estoque:estoque_list')


@login_required
def entrada_massa(request):
    _check_estoquista(request.user)
    produtos = Produto.objects.filter(ativo=True).select_related('categoria').order_by('nome')

    if request.method == 'POST':
        modo = request.POST.get('modo', 'form')

        if modo == 'csv':
            arquivo = request.FILES.get('arquivo_csv')
            if not arquivo:
                messages.error(request, 'Selecione um arquivo CSV.')
                return redirect('estoque:entrada_massa')
            motivo = request.POST.get('motivo', 'Entrada via CSV')
            resultado = estoque_services.entrada_csv(arquivo, request.user, motivo)
        else:
            ids = request.POST.getlist('produto_id')
            qtds = request.POST.getlist('quantidade')
            motivo = request.POST.get('motivo', 'Entrada em massa')
            linhas = []
            for pid, qtd_str in zip(ids, qtds):
                if not pid or not qtd_str:
                    continue
                try:
                    produto = Produto.objects.get(pk=pid, ativo=True)
                    linhas.append({'produto': produto, 'quantidade': int(qtd_str)})
                except (Produto.DoesNotExist, ValueError):
                    pass
            if not linhas:
                messages.error(request, 'Nenhuma linha valida informada.')
                return redirect('estoque:entrada_massa')
            resultado = estoque_services.entrada_em_massa(linhas, request.user, motivo)

        if resultado['ok']:
            messages.success(request, f'{len(resultado["ok"])} produto(s) com estoque atualizado.')
        for e in resultado['erros']:
            messages.error(request, f'{e["produto"]}: {e["erro"]}')
        return redirect('estoque:estoque_list')

    return render(request, 'estoque/entrada_massa.html', {'produtos': produtos})


@login_required
def download_csv_template(request):
    _check_estoquista(request.user)
    from django.http import HttpResponse
    import csv
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename=template_entrada_estoque.csv'
    response.write('﻿')  # BOM para Excel abrir corretamente
    writer = csv.writer(response)
    writer.writerow(['codigo_interno', 'quantidade'])
    for p in Produto.objects.filter(ativo=True).order_by('nome'):
        writer.writerow([p.codigo_interno, 0])
    return response


@login_required
def estoque_baixo(request):
    produtos = estoque_services.produtos_estoque_baixo()
    return render(request, 'estoque/estoque_baixo.html', {'produtos': produtos})
