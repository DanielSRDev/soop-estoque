from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UsuarioManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('E-mail obrigatorio')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('perfil', 'admin')
        return self.create_user(email, password, **extra_fields)


class Usuario(AbstractBaseUser, PermissionsMixin):
    PERFIL_CHOICES = [
        ('admin', 'Administrador'),
        ('gerente', 'Gerente'),
        ('vendedor', 'Vendedor'),
        ('estoquista', 'Estoquista'),
        ('financeiro', 'Financeiro'),
    ]

    email = models.EmailField(unique=True)
    nome = models.CharField(max_length=150)
    perfil = models.CharField(max_length=20, choices=PERFIL_CHOICES, default='vendedor')
    ativo = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nome']

    objects = UsuarioManager()

    class Meta:
        db_table = 'usuarios'
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'

    def __str__(self):
        return f'{self.nome} ({self.get_perfil_display()})'

    @property
    def is_active(self):
        return self.ativo

    @is_active.setter
    def is_active(self, value):
        self.ativo = value

    def tem_permissao(self, permissao):
        permissoes = {
            'admin': ['tudo'],
            'gerente': ['estoque', 'vendas', 'relatorios', 'produtos', 'clientes'],
            'vendedor': ['vendas', 'produtos_consulta', 'clientes'],
            'estoquista': ['estoque', 'produtos'],
            'financeiro': ['relatorios', 'pagamentos', 'caixa'],
        }
        mapa = permissoes.get(self.perfil, [])
        return 'tudo' in mapa or permissao in mapa
