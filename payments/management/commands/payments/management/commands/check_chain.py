"""
فحص البلوكشين من سطر الأوامر - للكرون أو Celery:
    python manage.py check_chain
أو من Celery beat: call_command("check_chain")
"""
from django.core.management.base import BaseCommand

from payments.tron import check_blockchain


class Command(BaseCommand):
    help = "يفحص شبكة Tron ويأكد الطلبات المدفوعة"

    def handle(self, *args, **options):
        result = check_blockchain(force=True)
        self.stdout.write(str(result))
