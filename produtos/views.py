from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.db.models import Q

from .models import Produto, Categoria
from .forms import ProdutoForm, CategoriaForm
from accounts.permissions import PerfilRequiredMixin


class ProdutoListView(LoginRequiredMixin, ListView):
    model = Produto
    template_name = 'produtos/produto_list.html'
    context_object_name = 'produtos'
    paginate_by = 30

    def get_queryset(self):
        qs = Produto.objects.select_related('categoria', 'estoque')
        q = self.request.GET.get('q')
        cat = self.request.GET.get('categoria')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(Q(nome__icontains=q) | Q(codigo_interno__icontains=q) | Q(codigo_barras__icontains=q))
        if cat:
            qs = qs.filter(categoria_id=cat)
        if status == 'ativo':
            qs = qs.filter(ativo=True)
        elif status == 'inativo':
            qs = qs.filter(ativo=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categorias'] = Categoria.objects.filter(ativo=True)
        return ctx


class ProdutoDetailView(LoginRequiredMixin, DetailView):
    model = Produto
    template_name = 'produtos/produto_detail.html'

    def get_queryset(self):
        return Produto.objects.select_related('categoria', 'estoque')


class ProdutoCreateView(PerfilRequiredMixin, CreateView):
    perfis_permitidos = ['gerente', 'estoquista']
    model = Produto
    form_class = ProdutoForm
    template_name = 'produtos/produto_form.html'
    success_url = reverse_lazy('produtos:produto_list')

    def form_valid(self, form):
        messages.success(self.request, 'Produto cadastrado.')
        return super().form_valid(form)


class ProdutoUpdateView(PerfilRequiredMixin, UpdateView):
    perfis_permitidos = ['gerente', 'estoquista']
    model = Produto
    form_class = ProdutoForm
    template_name = 'produtos/produto_form.html'
    success_url = reverse_lazy('produtos:produto_list')

    def form_valid(self, form):
        messages.success(self.request, 'Produto atualizado.')
        return super().form_valid(form)


@login_required
def toggle_produto(request, pk):
    if request.user.perfil not in ('admin', 'gerente', 'estoquista'):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    produto = get_object_or_404(Produto, pk=pk)
    produto.ativo = not produto.ativo
    produto.save(update_fields=['ativo'])
    estado = 'ativado' if produto.ativo else 'desativado'
    messages.success(request, f'Produto {estado}.')
    return redirect('produtos:produto_list')


class CategoriaListView(PerfilRequiredMixin, ListView):
    perfis_permitidos = ['gerente', 'estoquista']
    model = Categoria
    template_name = 'produtos/categoria_list.html'
    context_object_name = 'categorias'


class CategoriaCreateView(PerfilRequiredMixin, CreateView):
    perfis_permitidos = ['gerente', 'estoquista']
    model = Categoria
    form_class = CategoriaForm
    template_name = 'produtos/categoria_form.html'
    success_url = reverse_lazy('produtos:categoria_list')

    def form_valid(self, form):
        messages.success(self.request, 'Categoria criada.')
        return super().form_valid(form)


@login_required
def buscar_produto(request):
    q = request.GET.get('q', '')
    produtos = Produto.objects.filter(
        Q(nome__icontains=q) | Q(codigo_barras=q) | Q(codigo_interno=q),
        ativo=True,
    ).select_related('estoque')[:10]
    data = [
        {
            'id': p.pk,
            'nome': p.nome,
            'codigo': p.codigo_interno,
            'preco': str(p.preco_venda),
            'estoque': p.estoque_atual,
        }
        for p in produtos
    ]
    return JsonResponse({'resultados': data})
