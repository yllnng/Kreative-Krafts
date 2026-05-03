from django.contrib import admin
from django.utils.html import format_html
from .models import Supplier, Material, Product, ProductMaterial, StockMovement, SalesTransaction, LowStockAlert


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_person', 'email', 'phone', 'created_at']
    search_fields = ['name', 'email', 'phone']
    list_filter = ['created_at']
    ordering = ['name']


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ['name', 'unit', 'current_stock', 'minimum_stock_level', 'stock_status', 'unit_cost', 'supplier']
    search_fields = ['name', 'description', 'supplier__name']
    list_filter = ['unit', 'supplier', 'created_at']
    readonly_fields = ['created_at', 'updated_at', 'total_stock_value']
    fieldsets = (
        ('Material Information', {
            'fields': ('name', 'description', 'unit', 'supplier')
        }),
        ('Pricing & Stock', {
            'fields': ('unit_cost', 'current_stock', 'minimum_stock_level', 'total_stock_value')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def stock_status(self, obj):
        if obj.is_low_stock:
            return format_html('<span style="color: red; font-weight: bold;">⚠️ LOW STOCK</span>')
        return format_html('<span style="color: green;">✓ OK</span>')
    stock_status.short_description = 'Stock Status'

    def total_stock_value(self, obj):
        if obj.unit_cost is None:
            return "₱ 0.00"
        return f"₱ {obj.current_stock * obj.unit_cost:,.2f}"
    total_stock_value.short_description = 'Total Stock Value'


class ProductMaterialInline(admin.TabularInline):
    model = ProductMaterial
    extra = 1
    fields = ['material', 'quantity_required']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'status', 'current_stock', 'unit_price', 'total_value', 'created_at']
    search_fields = ['name', 'description']
    list_filter = ['status', 'created_at']
    readonly_fields = ['created_at', 'updated_at', 'total_value_display']
    fieldsets = (
        ('Product Information', {
            'fields': ('name', 'description', 'status')
        }),
        ('Inventory & Pricing', {
            'fields': ('current_stock', 'unit_price', 'total_value_display')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    inlines = [ProductMaterialInline]

    def total_value_display(self, obj):
        if obj.unit_price is None:
            return "₱ 0.00"
        return f"₱ {obj.total_value:,.2f}"
    total_value_display.short_description = 'Total Inventory Value'


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ['material', 'movement_type', 'quantity', 'reference_number', 'created_at']
    search_fields = ['material__name', 'reference_number', 'notes']
    list_filter = ['movement_type', 'created_at', 'material']
    readonly_fields = ['created_at']
    fieldsets = (
        ('Movement Details', {
            'fields': ('material', 'movement_type', 'quantity')
        }),
        ('Reference Information', {
            'fields': ('reference_number', 'notes')
        }),
        ('Timestamp', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    ordering = ['-created_at']


@admin.register(SalesTransaction)
class SalesTransactionAdmin(admin.ModelAdmin):
    list_display = ['product', 'quantity_sold', 'unit_price', 'total_amount', 'customer_name', 'transaction_date']
    search_fields = ['product__name', 'customer_name', 'notes']
    list_filter = ['transaction_date', 'product']
    readonly_fields = ['transaction_date', 'total_amount']
    fieldsets = (
        ('Transaction Details', {
            'fields': ('product', 'quantity_sold', 'unit_price', 'total_amount')
        }),
        ('Customer Information', {
            'fields': ('customer_name', 'notes')
        }),
        ('Timestamp', {
            'fields': ('transaction_date',),
            'classes': ('collapse',)
        }),
    )
    ordering = ['-transaction_date']


@admin.register(LowStockAlert)
class LowStockAlertAdmin(admin.ModelAdmin):
    list_display = ['material', 'current_stock_when_alerted', 'status', 'alert_date', 'action_button']
    search_fields = ['material__name']
    list_filter = ['status', 'alert_date']
    readonly_fields = ['material', 'alert_date', 'current_stock_when_alerted']
    fieldsets = (
        ('Alert Details', {
            'fields': ('material', 'current_stock_when_alerted', 'alert_date')
        }),
        ('Status', {
            'fields': ('status', 'resolved_date')
        }),
    )
    ordering = ['-alert_date']

    def action_button(self, obj):
        if obj.status == 'active':
            return format_html('<span style="color: red; font-weight: bold;">🔴 ACTIVE</span>')
        return format_html('<span style="color: green;">✓ RESOLVED</span>')
    action_button.short_description = 'Status'
