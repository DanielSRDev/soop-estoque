from django.urls import path
from . import views

app_name = 'relatorios'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('vendas/', views.relatorio_vendas, name='vendas'),
    path('estoque/', views.relatorio_estoque, name='estoque'),
    path('movimentacoes/', views.relatorio_movimentacoes, name='movimentacoes'),
    path('exportar/vendas/', views.exportar_vendas_xlsx, name='exportar_vendas'),
    path('exportar/estoque/', views.exportar_estoque_xlsx, name='exportar_estoque'),
]
