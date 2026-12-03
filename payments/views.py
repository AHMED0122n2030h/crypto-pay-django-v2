import json

from django.conf import settings
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Order
from .tron import check_blockchain


def cfg():
    return settings.CRYPTO_PAY


def order_payload(order, request=None):
    c = cfg()
    return {
        "ok": True,
        "order_id": order.id,
        "status": order.effective_status,
        "amount": str(order.base_amount),
        "unique_amount": str(order.unique_amount),
        "token": c["TOKEN"],
        "network": c["NETWORK"],
        "address": c["RECEIVING_ADDRESS"],
        "reference": order.reference,
        "expires_at": order.expires_at,
        "paid_at": order.paid_at,
        "txid": order.txid,
    }


@csrf_exempt
@require_POST
def create_order(request):
    """
    إنشاء طلب دفع - للسلة أو أى نظام خارجى.
    Header: X-API-Key
    Body JSON: amount (إجبارى), note, reference, callback_url (اختيارية)
    """
    key = request.headers.get("X-API-Key", "")
    if key != cfg()["API_KEY"]:
        return JsonResponse({"ok": False, "error": "unauthorized"}, status=401)

    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "invalid json"}, status=400)

    try:
        amount = float(data.get("amount", 0))
    except (TypeError, ValueError):
        amount = 0
    if amount <= 0:
        return JsonResponse({"ok": False, "error": "amount must be > 0"}, status=400)

    callback = str(data.get("callback_url", ""))[:250]
    if callback and not callback.startswith("https://"):
        return JsonResponse({"ok": False, "error": "callback_url must be https"}, status=400)

    order = Order.create_order(
        base_amount=amount,
        note=str(data.get("note", ""))[:200],
        reference=str(data.get("reference", ""))[:100],
        callback_url=callback,
        window_minutes=cfg()["PAYMENT_WINDOW_MINUTES"],
    )
    if order is None:
        return JsonResponse({"ok": False, "error": "could not allocate unique amount"}, status=500)

    payload = order_payload(order)
    payload["pay_url"] = cfg()["BASE_URL"].rstrip("/") + f"/pay/{order.id}/"
    return JsonResponse(payload)


@require_GET
def order_status(request, order_id):
    """حالة الطلب - بتحفز فحص بلوكشين خفيف (محكوم المعدل)"""
    order = get_object_or_404(Order, id=order_id)
    if order.effective_status == Order.STATUS_PENDING:
        check_blockchain(force=False)
        order.refresh_from_db()
    return JsonResponse(order_payload(order))


@require_GET
def pay_page(request, order_id):
    """صفحة الدفع الجاهزة (اختيارية - ممكن السلة تعرض الـ QR بنفسها من الـ API)"""
    order = get_object_or_404(Order, id=order_id)
    if order.effective_status == Order.STATUS_PENDING:
        check_blockchain(force=False)
        order.refresh_from_db()
    # تنسيق المبلغ بدون فواصل ولا أصفار زائدة (عربى الموقع بيحول النقطة لفاصلة)
    unique_display = format(order.unique_amount, "f").rstrip("0").rstrip(".")
    return render(request, "payments/pay.html", {
        "order": order,
        "unique_display": unique_display,
        "cfg": cfg(),
        "status": order.effective_status,
    })


@require_GET
def cron_check(request):
    """فحص دورى: ناديه من cron خارجى (كل دقيقة) أو Celery beat"""
    key = request.GET.get("key", "")
    if key != cfg()["CRON_SECRET"]:
        return HttpResponseForbidden("forbidden")
    result = check_blockchain(force=True)
    result["ok"] = True
    return JsonResponse(result)


@require_GET
def health(request):
    return JsonResponse({"ok": True, "service": "crypto-pay"})
