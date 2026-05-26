from django.urls import path
from . import views

app_name = 'vendas'

urlpatterns = [
    path('', views.VendaListView.as_view(), name='venda_list'),
    path('nova/', views.nova_venda, name='venda_nova'),
    path('<int:pk>/', views.VendaDetailView.as_view(), name='venda_detail'),
    path('<int:pk>/adicionar-item/', views.adicionar_item, name='adicionar_item'),
    path('<int:pk>/remover-item/<int:item_id>/', views.remover_item, name='remover_item'),
    path('<int:pk>/desconto/', views.aplicar_desconto, name='aplicar_desconto'),
    path('<int:pk>/finalizar/', views.finalizar_venda, name='finalizar_venda'),
    path('<int:pk>/cancelar/', views.cancelar_venda, name='cancelar_venda'),
    path('clientes/', views.ClienteListView.as_view(), name='cliente_list'),
    path('clientes/novo/', views.ClienteCreateView.as_view(), name='cliente_create'),
    path('clientes/<int:pk>/editar/', views.ClienteUpdateView.as_view(), name='cliente_update'),
    path('clientes/<int:pk>/historico/', views.cliente_historico, name='cliente_historico'),
]
