from django.contrib import admin
from .models import ExamCategory, Examination, ExamParameter, AnalysisOrder, OrderItem, OrderCounter


class ParameterInline(admin.TabularInline):
    model = ExamParameter
    extra = 1


@admin.register(Examination)
class ExaminationAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "price", "actif")
    inlines = [ParameterInline]


class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(AnalysisOrder)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("numero", "patient", "status", "created_at")
    readonly_fields = ("numero", "created_at", "created_by")
    inlines = [ItemInline]


admin.site.register(ExamCategory)
admin.site.register(OrderCounter)