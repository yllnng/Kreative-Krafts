from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator

# Supplier Model
class Supplier(models.Model):
    name = models.CharField(max_length=255)
    contact_person = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


# Raw Material Model
class Material(models.Model):
    UNIT_CHOICES = [
        ('pcs', 'Pieces'),
        ('kg', 'Kilogram'),
        ('meter', 'Meter'),
        ('liter', 'Liter'),
        ('box', 'Box'),
        ('roll', 'Roll'),
        ('bundle', 'Bundle'),
        ('sheet', 'Sheet'),
    ]

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    current_stock = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    minimum_stock_level = models.IntegerField(default=10, validators=[MinValueValidator(1)])
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name='materials')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.unit})"

    @property
    def is_low_stock(self):
        return self.current_stock <= self.minimum_stock_level

    @property
    def total_value(self):
        if self.unit_cost is None:
            return 0
        return self.current_stock * self.unit_cost

    class Meta:
        ordering = ['name']


# Finished Product Model
class Product(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('discontinued', 'Discontinued'),
    ]

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    current_stock = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def total_value(self):
        if self.unit_price is None:
            return 0
        return self.current_stock * self.unit_price

    class Meta:
        ordering = ['name']


# Bill of Materials - links materials to products
class ProductMaterial(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='materials_used')
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='used_in_products')
    quantity_required = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    def __str__(self):
        return f"{self.product.name} - {self.material.name}"

    class Meta:
        unique_together = ('product', 'material')


# Stock Movement - tracks all inventory transactions
class StockMovement(models.Model):
    MOVEMENT_TYPE_CHOICES = [
        ('stock_in', 'Stock In'),
        ('stock_out', 'Stock Out'),
        ('adjustment', 'Adjustment'),
    ]

    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='stock_movements')
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPE_CHOICES)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    reference_number = models.CharField(max_length=100, blank=True)  # PO, Invoice, Production Order #
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.material.name} - {self.movement_type} ({self.quantity})"

    class Meta:
        ordering = ['-created_at']


# Sales Transaction Model
class SalesTransaction(models.Model):
    transaction_date = models.DateTimeField(auto_now_add=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='sales')
    quantity_sold = models.IntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    customer_name = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        self.total_amount = self.quantity_sold * self.unit_price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} - {self.quantity_sold} units"

    class Meta:
        ordering = ['-transaction_date']


# Low Stock Alert Model
class LowStockAlert(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('resolved', 'Resolved'),
    ]

    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='low_stock_alerts')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    alert_date = models.DateTimeField(auto_now_add=True)
    resolved_date = models.DateTimeField(null=True, blank=True)
    current_stock_when_alerted = models.IntegerField()

    def __str__(self):
        return f"Alert: {self.material.name} (Stock: {self.current_stock_when_alerted})"

    class Meta:
        ordering = ['-alert_date']
