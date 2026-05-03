from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Sum, F, Q
from django.utils import timezone
from django.http import JsonResponse
from datetime import timedelta
from .models import Material, Product, StockMovement, SalesTransaction, LowStockAlert, Supplier
from .forms import MaterialForm, ProductForm, SupplierForm, StockMovementForm, SalesTransactionForm


class CustomLoginView(LoginView):
    """Custom login view with template context"""
    template_name = 'core/login.html'
    redirect_authenticated_user = True
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Login - Kreative Krafts Inventory Tracker'
        return context


@require_http_methods(["GET"])
@login_required(login_url='core:login')
def dashboard(request):
    """
    Main dashboard view showing inventory overview and alerts.
    """
    # Overall statistics
    total_materials = Material.objects.count()
    total_products = Product.objects.count()
    total_suppliers = Supplier.objects.count()
    
    # Low stock alerts
    low_stock_materials = Material.objects.filter(current_stock__lte=F('minimum_stock_level'))
    active_alerts = LowStockAlert.objects.filter(status='active')
    
    # Recent stock movements (last 10)
    recent_movements = StockMovement.objects.all()[:10]
    
    # Recent sales (last 10)
    recent_sales = SalesTransaction.objects.all()[:10]
    
    # Calculate total inventory value for materials
    materials_value = Material.objects.aggregate(
        total=Sum(F('current_stock') * F('unit_cost'), output_field=None)
    )['total'] or 0
    
    # Calculate total inventory value for products
    products_value = Product.objects.aggregate(
        total=Sum(F('current_stock') * F('unit_price'), output_field=None)
    )['total'] or 0
    
    context = {
        'total_materials': total_materials,
        'total_products': total_products,
        'total_suppliers': total_suppliers,
        'low_stock_materials': low_stock_materials,
        'active_alerts_count': active_alerts.count(),
        'active_alerts': active_alerts[:5],
        'recent_movements': recent_movements,
        'recent_sales': recent_sales,
        'materials_value': materials_value,
        'products_value': products_value,
        'total_inventory_value': materials_value + products_value,
    }
    
    return render(request, 'core/dashboard.html', context)


@require_http_methods(["GET"])
@login_required(login_url='core:login')
def materials_list(request):
    """
    Display all materials with filtering and search.
    """
    materials = Material.objects.all()
    
    # Search
    search_query = request.GET.get('q', '')
    if search_query:
        materials = materials.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query)
        )
    
    # Filter by supplier
    supplier_id = request.GET.get('supplier')
    if supplier_id:
        materials = materials.filter(supplier_id=supplier_id)
    
    # Filter by stock status
    stock_status = request.GET.get('status')
    if stock_status == 'low':
        materials = materials.filter(current_stock__lte=F('minimum_stock_level'))
    elif stock_status == 'ok':
        materials = materials.filter(current_stock__gt=F('minimum_stock_level'))
    
    suppliers = Supplier.objects.all()
    
    context = {
        'materials': materials,
        'suppliers': suppliers,
        'search_query': search_query,
        'selected_supplier': supplier_id,
        'selected_status': stock_status,
    }
    
    return render(request, 'core/materials_list.html', context)


@require_http_methods(["GET"])
@login_required(login_url='core:login')
def products_list(request):
    """
    Display all products with filtering and search.
    """
    products = Product.objects.all()
    
    # Search
    search_query = request.GET.get('q', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query)
        )
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        products = products.filter(status=status)
    
    context = {
        'products': products,
        'search_query': search_query,
        'selected_status': status,
    }
    
    return render(request, 'core/products_list.html', context)


@require_http_methods(["GET"])
@login_required(login_url='core:login')
def material_detail(request, pk):
    """
    Display detailed view of a specific material including stock movements.
    """
    material = Material.objects.get(pk=pk)
    stock_movements = material.stock_movements.all()[:20]
    
    # Calculate 7-day movement
    seven_days_ago = timezone.now() - timedelta(days=7)
    movements_7d = material.stock_movements.filter(created_at__gte=seven_days_ago)
    stock_in_7d = movements_7d.filter(movement_type='stock_in').aggregate(
        total=Sum('quantity')
    )['total'] or 0
    stock_out_7d = movements_7d.filter(movement_type='stock_out').aggregate(
        total=Sum('quantity')
    )['total'] or 0
    
    context = {
        'material': material,
        'stock_movements': stock_movements,
        'stock_in_7d': stock_in_7d,
        'stock_out_7d': stock_out_7d,
    }
    
    return render(request, 'core/material_detail.html', context)


@require_http_methods(["GET"])
@login_required(login_url='core:login')
def reports(request):
    """
    Generate inventory and sales reports.
    """
    # Sales report
    sales_data = SalesTransaction.objects.values('product__name').annotate(
        total_sold=Sum('quantity_sold'),
        total_revenue=Sum('total_amount')
    ).order_by('-total_revenue')
    
    # Material usage
    material_usage = StockMovement.objects.filter(
        movement_type='stock_out'
    ).values('material__name').annotate(
        total_used=Sum('quantity')
    ).order_by('-total_used')
    
    # Low stock summary
    low_stock_summary = Material.objects.filter(
        current_stock__lte=F('minimum_stock_level')
    ).values('name', 'current_stock', 'minimum_stock_level', 'unit')
    
    context = {
        'sales_data': sales_data,
        'material_usage': material_usage,
        'low_stock_summary': low_stock_summary,
    }
    
    return render(request, 'core/reports.html', context)


# ============ FORM VIEWS ============

@require_http_methods(["GET", "POST"])
@login_required(login_url='core:login')
def add_supplier(request):
    """Handle supplier creation via AJAX/form submission"""
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supplier = form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'id': supplier.id,
                    'name': supplier.name,
                    'message': 'Supplier added successfully!'
                })
            return redirect('core:dashboard')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        form = SupplierForm()
    
    return render(request, 'core/forms/supplier_form.html', {'form': form})


@require_http_methods(["GET", "POST"])
@login_required(login_url='core:login')
def add_material(request):
    """Handle material creation via AJAX/form submission"""
    if request.method == 'POST':
        form = MaterialForm(request.POST)
        if form.is_valid():
            material = form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'id': material.id,
                    'name': material.name,
                    'message': 'Material added successfully!'
                })
            return redirect('core:materials_list')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        form = MaterialForm()
    
    return render(request, 'core/forms/material_form.html', {'form': form})


@require_http_methods(["GET", "POST"])
@login_required(login_url='core:login')
def add_product(request):
    """Handle product creation via AJAX/form submission"""
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'id': product.id,
                    'name': product.name,
                    'message': 'Product added successfully!'
                })
            return redirect('core:products_list')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        form = ProductForm()
    
    return render(request, 'core/forms/product_form.html', {'form': form})


@require_http_methods(["GET", "POST"])
@login_required(login_url='core:login')
def record_stock_movement(request):
    """Handle stock movement recording"""
    if request.method == 'POST':
        form = StockMovementForm(request.POST)
        if form.is_valid():
            movement = form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'id': movement.id,
                    'message': 'Stock movement recorded successfully!'
                })
            return redirect('core:materials_list')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        form = StockMovementForm()
    
    return render(request, 'core/forms/stock_movement_form.html', {'form': form})


@require_http_methods(["GET", "POST"])
@login_required(login_url='core:login')
def record_sale(request):
    """Handle sales transaction recording"""
    if request.method == 'POST':
        form = SalesTransactionForm(request.POST)
        if form.is_valid():
            sale = form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'id': sale.id,
                    'message': 'Sale recorded successfully!'
                })
            return redirect('core:reports')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        form = SalesTransactionForm()
    
    return render(request, 'core/forms/sales_form.html', {'form': form})
