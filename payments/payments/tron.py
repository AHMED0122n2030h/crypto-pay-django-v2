"""
التحقق من شبكة Tron: مطابقة التحويلات الواردة بالمبلغ المميز لكل طلب.
مفيش أى مفاتيح سرية - بنقرا البلوكشين العام بس عن طريق TronGrid.
"""
import requests
from django.conf import settings

from .models import Meta, Order

TRONGRID_BASE = "https://api.trongrid.io"


def _cfg():
    return settings.CRYPTO_PAY


def fetch_incoming_usdt(min_timestamp_ms):
    """يجيب تحويلات USDT الواردة لعنوان الاستقبال بعد وقت معين"""
    cfg = _cfg()
    headers = {"Accept": "application/json"}
    if cfg["TRONGRID_API_KEY"]:
        headers["TRON-PRO-API-KEY"] = cfg["TRONGRID_API_KEY"]
    url = (
        f"{TRONGRID_BASE}/v1/accounts/{cfg['RECEIVING_ADDRESS']}/transactions/trc20"
        f"?only_to=true&contract_address={cfg['USDT_CONTRACT']}"
        f"&min_timestamp={int(min_timestamp_ms)}&limit=200"
    )
    resp = requests.get(url, headers=headers, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    return data.get("data", []) or []


def fire_callback(order):
    """إشعار السلة (webhook) لو الطلب اتعمل بـ callback_url"""
    if not order.callback_url:
        return
    try:
        requests.post(
            order.callback_url,
            json={
                "order_id": order.id,
                "reference": order.reference,
                "status": "paid",
                "amount": str(order.unique_amount),
                "txid": order.txid,
                "paid_at": order.paid_at,
            },
            timeout=10,
        )
    except Exception:
        pass  # فشل الإشعار ميوقفش تأكيد الطلب


def check_blockchain(force=False):
    """
    بيقفل الطلبات المنتهية، ويطابق التحويلات الواردة بالطلبات المعلقة.
    محكوم بمعدل (افتراضياً مرة كل ٢٠ ثانية) إلا لو force=True.
    """
    cfg = _cfg()
    now = Order.now_ms()

    if not force:
        last = int(Meta.get("last_check", "0") or 0)
        if now - last < cfg["MIN_CHECK_INTERVAL_SECONDS"] * 1000:
            return {"skipped": True}
    Meta.set("last_check", str(now))

    result = {"confirmed": 0, "expired": 0, "pending": 0}

    # قفل المنتهى
    expired_qs = Order.objects.filter(status=Order.STATUS_PENDING, expires_at__lt=now)
    result["expired"] = expired_qs.update(status=Order.STATUS_EXPIRED)

    pending = list(Order.objects.filter(status=Order.STATUS_PENDING).order_by("created_at"))
    result["pending"] = len(pending)
    if not pending:
        return result

    min_ts = pending[0].created_at - 120_000  # هامش دقيقتين
    try:
        txs = fetch_incoming_usdt(min_ts)
    except Exception as e:
        result["error"] = f"trongrid: {e}"
        return result

    used_tx = set(
        Order.objects.exclude(txid__isnull=True).values_list("txid", flat=True)
    )
    address = cfg["RECEIVING_ADDRESS"].lower()

    for order in pending:
        expected_raw = int(order.unique_amount * 1_000_000)  # USDT = 6 خانات
        for tx in txs:
            if tx.get("type") != "Transfer":
                continue
            txid = tx.get("transaction_id")
            if not txid or txid in used_tx:
                continue
            if str(tx.get("to", "")).lower() != address:
                continue
            try:
                if int(tx.get("value", -1)) != expected_raw:
                    continue
            except (TypeError, ValueError):
                continue
            ts = tx.get("block_timestamp", 0)
            if ts < order.created_at - 120_000:
                continue
            if ts > order.expires_at + 600_000:
                continue

            updated = Order.objects.filter(id=order.id, status=Order.STATUS_PENDING).update(
                status=Order.STATUS_PAID,
                paid_at=now,
                txid=txid,
                from_address=str(tx.get("from", "")),
            )
            if updated:
                used_tx.add(txid)
                result["confirmed"] += 1
                order.refresh_from_db()
                fire_callback(order)
            break

    return result
