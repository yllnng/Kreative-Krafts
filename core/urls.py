from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

app_name = 'core'

urlpatterns = [
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(next_page='core:login'), name='logout'),
    path('', views.dashboard, name='dashboard'),
    path('materials/', views.materials_list, name='materials_list'),
    path('materials/<int:pk>/', views.material_detail, name='material_detail'),
    path('products/', views.products_list, name='products_list'),
    path('reports/', views.reports, name='reports'),
    
    # Form endpoints
    path('add-supplier/', views.add_supplier, name='add_supplier'),
    path('add-material/', views.add_material, name='add_material'),
    path('add-product/', views.add_product, name='add_product'),
    path('record-stock-movement/', views.record_stock_movement, name='record_stock_movement'),
    path('record-sale/', views.record_sale, name='record_sale'),
]
