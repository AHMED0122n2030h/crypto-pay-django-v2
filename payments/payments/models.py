import time
from decimal import Decimal

from django.db import models, transaction


class Order(models.Model):
    STATUS_PENDING = "pending"
    STATUS_PAID = "paid"
    STATUS_EXPIRED = "expired"
    STATUS_CHOICES = [
        (STATUS_PENDING, "بانتظار الدفع"),
        (STATUS_PAID, "مدفوع"),
        (STATUS_EXPIRED, "منتهى"),
    ]

    id = models.CharField(max_length=32, primary_key=True)
    base_amount = models.DecimalField(max_digits=18, decimal_places=6)
    unique_amount = models.DecimalField(max_digits=18, decimal_places=6, db_index=True)
    note = models.CharField(max_length=255, blank=True, default="")
    reference = models.CharField(max_length=128, blank=True, default="", db_index=True)
    callback_url = models.URLField(max_length=255, blank=True, default="")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    created_at = models.BigIntegerField()          # ملى ثانية
    expires_at = models.BigIntegerField()
    paid_at = models.BigIntegerField(null=True, blank=True)
    txid = models.CharField(max_length=64, null=True, blank=True, unique=True)
    from_address = models.CharField(max_length=34, blank=True, default="")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.id} ({self.unique_amount} - {self.status})"

    @staticmethod
    def now_ms():
        return int(time.time() * 1000)

    @property
    def effective_status(self):
        if self.status == self.STATUS_PENDING and self.now_ms() > self.expires_at:
            return self.STATUS_EXPIRED
        return self.status

    @classmethod
    def new_id(cls):
        import secrets
        return "ORD-{:X}-{}".format(int(time.time()), secrets.token_hex(3).upper())

    @classmethod
    def make_unique_amount(cls, base: Decimal):
        """يضيف كسر مميز غير مستخدم عشان كل دفعة تتميز على البلوكشين"""
        import secrets as _s
        used = set(
            cls.objects.filter(status=cls.STATUS_PENDING).values_list("unique_amount", flat=True)
        )
        for _ in range(40):
            candidate = (base + Decimal(_s.randbelow(99) + 1) / Decimal(100)).quantize(Decimal("0.000001"))
            if candidate not in used:
                return candidate
        for _ in range(40):
            candidate = (base + Decimal(_s.randbelow(999) + 1) / Decimal(1000)).quantize(Decimal("0.000001"))
            if candidate not in used:
                return candidate
        return None

    @classmethod
    @transaction.atomic
    def create_order(cls, base_amount, note="", reference="", callback_url="", window_minutes=60):
        base = Decimal(str(base_amount)).quantize(Decimal("0.000001"))
        unique = cls.make_unique_amount(base)
        if unique is None:
            return None
        now = cls.now_ms()
        return cls.objects.create(
            id=cls.new_id(),
            base_amount=base,
            unique_amount=unique,
            note=note,
            reference=reference,
            callback_url=callback_url,
            status=cls.STATUS_PENDING,
            created_at=now,
            expires_at=now + window_minutes * 60 * 1000,
        )


class Meta(models.Model):
    key = models.CharField(max_length=50, primary_key=True)
    value = models.CharField(max_length=255, blank=True, default="")

    @classmethod
    def get(cls, key, default=""):
        row = cls.objects.filter(key=key).first()
        return row.value if row else default

    @classmethod
    def set(cls, key, value):
        cls.objects.update_or_create(key=key, defaults={"value": str(value)})
