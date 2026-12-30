from django.contrib import admin
from .models import AntibioticResult, EcbuResult, NfsResult, PvResult

for m in (NfsResult, EcbuResult, PvResult, AntibioticResult):
    admin.site.register(m)
