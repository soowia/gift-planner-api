from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Gift(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Запланирован"
        BOUGHT = "bought", "Куплен"
        GIVEN = "given", "Подарен"

    name = models.CharField("Подарок", max_length=200)
    recipient = models.CharField("Получатель", max_length=100)
    occasion = models.CharField("Повод", max_length=120)
    price_kopecks = models.PositiveIntegerField(
        "Стоимость в копейках", validators=[MinValueValidator(0), MaxValueValidator(1_000_000_000)]
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(price_kopecks__gte=0, price_kopecks__lte=1_000_000_000), name="gift_price_range"),
            models.CheckConstraint(condition=models.Q(status__in=["planned", "bought", "given"]), name="gift_status_valid"),
        ]
