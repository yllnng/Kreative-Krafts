from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils import timezone
from .models import StockMovement, Material, SalesTransaction, Product, LowStockAlert


@receiver(post_save, sender=StockMovement)
def update_material_stock(sender, instance, created, **kwargs):
    """
    Automatically update material stock when a StockMovement is created.
    Also creates low-stock alerts if stock falls below minimum level.
    """
    if created:
        material = instance.material
        
        # Update stock based on movement type
        if instance.movement_type == 'stock_in':
            material.current_stock += instance.quantity
        elif instance.movement_type == 'stock_out':
            material.current_stock -= instance.quantity
        elif instance.movement_type == 'adjustment':
            material.current_stock = instance.quantity
        
        # Ensure stock doesn't go below 0
        if material.current_stock < 0:
            material.current_stock = 0
        
        material.save()
        
        # Create low-stock alert if needed
        if material.is_low_stock:
            LowStockAlert.objects.get_or_create(
                material=material,
                status='active',
                defaults={'current_stock_when_alerted': material.current_stock}
            )
        else:
            # Resolve any existing active alerts if stock is replenished
            LowStockAlert.objects.filter(
                material=material,
                status='active'
            ).update(status='resolved', resolved_date=timezone.now())


@receiver(post_delete, sender=StockMovement)
def revert_material_stock(sender, instance, **kwargs):
    """
    Revert material stock if a StockMovement is deleted.
    """
    material = instance.material
    
    if instance.movement_type == 'stock_in':
        material.current_stock -= instance.quantity
    elif instance.movement_type == 'stock_out':
        material.current_stock += instance.quantity
    elif instance.movement_type == 'adjustment':
        # For adjustments, we can't easily revert, so log it
        pass
    
    if material.current_stock < 0:
        material.current_stock = 0
    
    material.save()


@receiver(post_save, sender=SalesTransaction)
def update_product_stock(sender, instance, created, **kwargs):
    """
    Automatically update product stock when a SalesTransaction is created.
    """
    if created:
        product = instance.product
        product.current_stock -= instance.quantity_sold
        
        if product.current_stock < 0:
            product.current_stock = 0
        
        product.save()


@receiver(post_delete, sender=SalesTransaction)
def revert_product_stock(sender, instance, **kwargs):
    """
    Revert product stock if a SalesTransaction is deleted.
    """
    product = instance.product
    product.current_stock += instance.quantity_sold
    product.save()
