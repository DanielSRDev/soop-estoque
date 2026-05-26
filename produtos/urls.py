from django.urls import path
from . import views

app_name = 'produtos'

urlpatterns = [
    path('', views.ProdutoListView.as_view(), name='produto_list'),
    path('novo/', views.ProdutoCreateView.as_view(), name='produto_create'),
    path('<int:pk>/', views.ProdutoDetailView.as_view(), name='produto_detail'),
    path('<int:pk>/editar/', views.ProdutoUpdateView.as_view(), name='produto_update'),
    path('<int:pk>/toggle/', views.toggle_produto, name='produto_toggle'),
    path('categorias/', views.CategoriaListView.as_view(), name='categoria_list'),
    path('categorias/nova/', views.CategoriaCreateView.as_view(), name='categoria_create'),
    path('buscar/', views.buscar_produto, name='buscar'),
]
