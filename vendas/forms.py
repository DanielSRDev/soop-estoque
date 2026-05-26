from django import forms
from .models import Cliente, ItemVenda
from produtos.models import Produto
from decimal import Decimal


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nome', 'cpf_cnpj', 'telefone', 'email', 'endereco', 'ativo']
        widgets = {
            'endereco': forms.Textarea(attrs={'rows': 2}),
        }


class ItemVendaForm(forms.Form):
    produto = forms.ModelChoiceField(
        queryset=Produto.objects.filter(ativo=True),
        widget=forms.Select(attrs={'class': 'select2'}),
    )
    quantidade = forms.IntegerField(min_value=1, initial=1)


class DescontoForm(forms.Form):
    desconto = forms.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal('0'), label='Desconto (R$)'
    )
