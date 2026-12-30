from django.contrib import admin
from .models import CashSession, Expense, Invoice, Payment, Sequence

for m in (CashSession, Expense, Invoice, Payment, Sequence):
    admin.site.register(m)
