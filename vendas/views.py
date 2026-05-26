from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.core.exceptions import ValidationError
from decimal import Decimal

from .models import Venda, ItemVenda, Cliente
from .forms import ItemVendaForm, ClienteForm, DescontoForm
from . import services
from accounts.permissions import PerfilRequiredMixin


class VendaListView(LoginRequiredMixin, ListView):
    model = Venda
    template_name = 'vendas/venda_list.html'
    context_object_name = 'vendas'
    paginate_by = 30

    def get_queryset(self):
        qs = Venda.objects.select_related('cliente', 'usuario')
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        return qs


class VendaDetailView(LoginRequiredMixin, DetailView):
    model = Venda
    template_name = 'vendas/venda_detail.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form_item'] = ItemVendaForm()
        ctx['form_desconto'] = DescontoForm()
        return ctx


@login_required
def nova_venda(request):
    if request.method == 'POST':
        cliente_id = request.POST.get('cliente_id') or None
        cliente = Cliente.objects.filter(pk=cliente_id).first() if cliente_id else None
        venda = services.criar_venda(request.user, cliente=cliente)
        return redirect('vendas:venda_detail', pk=venda.pk)
    clientes = Cliente.objects.filter(ativo=True).order_by('nome')
    return render(request, 'vendas/venda_nova.html', {'clientes': clientes})


@login_required
def adicionar_item(request, pk):
    venda = get_object_or_404(Venda, pk=pk)
    if request.method == 'POST':
        form = ItemVendaForm(request.POST)
        if form.is_valid():
            try:
                services.adicionar_item(
                    venda,
                    form.cleaned_data['produto'],
                    form.cleaned_data['quantidade'],
                )
                if request.htmx:
                    from django.template.response import TemplateResponse
                    return TemplateResponse(request, 'vendas/partials/itens.html', {'venda': venda})
            except ValidationError as e:
                messages.error(request, str(e.message))
    return redirect('vendas:venda_detail', pk=pk)


@login_required
def remover_item(request, pk, item_id):
    venda = get_object_or_404(Venda, pk=pk)
    if request.method == 'POST':
        try:
            services.remover_item(venda, item_id)
        except ValidationError as e:
            messages.error(request, str(e.message))
    return redirect('vendas:venda_detail', pk=pk)


@login_required
def aplicar_desconto(request, pk):
    venda = get_object_or_404(Venda, pk=pk)
    if request.method == 'POST':
        form = DescontoForm(request.POST)
        if form.is_valid():
            try:
                services.aplicar_desconto(venda, form.cleaned_data['desconto'], request.user)
                messages.success(request, 'Desconto aplicado.')
            except ValidationError as e:
                messages.error(request, str(e.message))
    return redirect('vendas:venda_detail', pk=pk)


@login_required
def finalizar_venda(request, pk):
    venda = get_object_or_404(Venda, pk=pk)
    if request.method == 'POST':
        forma = request.POST.get('forma_pagamento')
        try:
            services.finalizar_venda(venda, forma, request.user)
            messages.success(request, f'Venda #{pk} finalizada com sucesso!')
            return redirect('vendas:venda_detail', pk=pk)
        except ValidationError as e:
            messages.error(request, str(e.message))
    return redirect('vendas:venda_detail', pk=pk)


@login_required
def cancelar_venda(request, pk):
    venda = get_object_or_404(Venda, pk=pk)
    if request.method == 'POST':
        motivo = request.POST.get('motivo', '')
        try:
            services.cancelar_venda(venda, request.user, motivo)
            messages.success(request, f'Venda #{pk} cancelada.')
        except ValidationError as e:
            messages.error(request, str(e.message))
    return redirect('vendas:venda_detail', pk=pk)


class ClienteListView(LoginRequiredMixin, ListView):
    model = Cliente
    template_name = 'vendas/cliente_list.html'
    context_object_name = 'clientes'
    paginate_by = 30

    def get_queryset(self):
        qs = Cliente.objects.filter(ativo=True)
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(nome__icontains=q)
        return qs


class ClienteCreateView(LoginRequiredMixin, CreateView):
    model = Cliente
    form_class = ClienteForm
    template_name = 'vendas/cliente_form.html'
    success_url = reverse_lazy('vendas:cliente_list')

    def form_valid(self, form):
        messages.success(self.request, 'Cliente cadastrado.')
        return super().form_valid(form)


class ClienteUpdateView(LoginRequiredMixin, UpdateView):
    model = Cliente
    form_class = ClienteForm
    template_name = 'vendas/cliente_form.html'
    success_url = reverse_lazy('vendas:cliente_list')

    def form_valid(self, form):
        messages.success(self.request, 'Cliente atualizado.')
        return super().form_valid(form)


@login_required
def cliente_historico(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    vendas = Venda.objects.filter(cliente=cliente).order_by('-criado_em')
    return render(request, 'vendas/cliente_historico.html', {'cliente': cliente, 'vendas': vendas})
