from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.views.generic import View, ListView, CreateView, UpdateView
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse_lazy
from django.core.exceptions import PermissionDenied

from .models import Usuario
from .forms import UsuarioCreateForm, UsuarioUpdateForm
from .permissions import PerfilRequiredMixin


class LoginView(View):
    template_name = 'accounts/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('home')
        return render(request, self.template_name, {'form': AuthenticationForm()})

    def post(self, request):
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect(request.GET.get('next', 'home'))
        return render(request, self.template_name, {'form': form})


class LogoutView(View):
    def post(self, request):
        logout(request)
        return redirect('accounts:login')


class TrocarSenhaView(LoginRequiredMixin, View):
    template_name = 'accounts/trocar_senha.html'

    def get(self, request):
        return render(request, self.template_name, {'form': PasswordChangeForm(request.user)})

    def post(self, request):
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Senha alterada com sucesso.')
            return redirect('home')
        return render(request, self.template_name, {'form': form})


class UsuarioListView(PerfilRequiredMixin, ListView):
    perfis_permitidos = ['admin']
    model = Usuario
    template_name = 'accounts/usuario_list.html'
    context_object_name = 'usuarios'


class UsuarioCreateView(PerfilRequiredMixin, CreateView):
    perfis_permitidos = ['admin']
    model = Usuario
    form_class = UsuarioCreateForm
    template_name = 'accounts/usuario_form.html'
    success_url = reverse_lazy('accounts:usuario_list')

    def form_valid(self, form):
        messages.success(self.request, 'Usuario criado com sucesso.')
        return super().form_valid(form)


class UsuarioUpdateView(PerfilRequiredMixin, UpdateView):
    perfis_permitidos = ['admin']
    model = Usuario
    form_class = UsuarioUpdateForm
    template_name = 'accounts/usuario_form.html'
    success_url = reverse_lazy('accounts:usuario_list')

    def form_valid(self, form):
        messages.success(self.request, 'Usuario atualizado.')
        return super().form_valid(form)


def toggle_usuario(request, pk):
    if not request.user.is_authenticated or request.user.perfil != 'admin':
        raise PermissionDenied
    usuario = get_object_or_404(Usuario, pk=pk)
    if usuario == request.user:
        messages.error(request, 'Voce nao pode desativar a si mesmo.')
    else:
        usuario.ativo = not usuario.ativo
        usuario.save(update_fields=['ativo'])
        estado = 'ativado' if usuario.ativo else 'desativado'
        messages.success(request, f'Usuario {estado}.')
    return redirect('accounts:usuario_list')
