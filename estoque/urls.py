from django.urls import path
from . import views

app_name = 'estoque'

urlpatterns = [
    path('', views.EstoqueListView.as_view(), name='estoque_list'),
    path('movimentacoes/', views.MovimentacaoListView.as_view(), name='movimentacao_list'),
    path('<int:produto_pk>/entrada/', views.entrada_estoque, name='entrada'),
    path('<int:produto_pk>/saida/', views.saida_estoque, name='saida'),
    path('<int:produto_pk>/ajuste/', views.ajuste_estoque, name='ajuste'),
    path('baixo/', views.estoque_baixo, name='estoque_baixo'),
    path('entrada-massa/', views.entrada_massa, name='entrada_massa'),
    path('template-csv/', views.download_csv_template, name='template_csv'),
]
