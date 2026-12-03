# بوابة الدفع بالكريبتو — خدمة Django مستقلة

خدمة مستقلة (microservice) للدفع بـ USDT على شبكة Tron (TRC20)، بتأكيد **تلقائى**
من البلوكشين بدون أى مفاتيح سرية. مبنية Django عشان تتربط بسهولة مع باك إند
Django وفرونت إند Next.js.

## إزاى بتشتغل

١. السلة (أو أى نظام) تعمل طلب دفع بالـ API.
٢. الخدمة ترجع **مبلغ مميز** لكل طلب (مثلا ٤٢.٠٧ بدل ٤٢ بالظبط) + رابط صفحة دفع.
٣. العميل يشوف QR والعنوان والمبلغ وعداد الوقت، ويحول من أى محفظة.
٤. الخدمة تراقب شبكة Tron (TronGrid) وتطابق التحويل بالمبلغ المميز بالظبط،
   وتقفل الطلب "مدفوع" لوحدها وتبعت إشعار (webhook) للسلة.
٥. التأكيد اليدوى متاح من لوحة Django admin كاحتياطى.

## التشغيل محلياً / على أى سيرفر

```bash
pip install -r requirements.txt
cp .env.example .env      # وعدّل القيم
python manage.py migrate
python manage.py createsuperuser   # للوحة الأدمن
gunicorn config.wsgi:application --bind 0.0.0.0:8000
```

قاعدة البيانات الافتراضية SQLite (كافية للخدمة دى). لو حابب PostgreSQL حط
`DATABASE_URL` فى `.env`.

## التأكيد التلقائى (لازم جدولة)

الفحص بيشتغل تلقائياً لما حد يفتح صفحة دفع، بس عشان يقفل الطلب حتى لو العميل
قفل الصفحة، جدول واحدة من دول كل دقيقة:

- **كرون خارجى** (أسهل، شغال على أى استضافة — ممكن من Hostinger cron حتى لو
  الخدمة على سيرفر تانى):
  ```
  curl "https://pay.your-domain.com/cron/check/?key=نفس-CRON_SECRET"
  ```
- **أو cron محلى**: `python manage.py check_chain`
- **أو Celery beat** لو المشروع بيستخدمه: نادِ `check_blockchain(force=True)`
  من `payments.tron`.

## الـ API

### إنشاء طلب (من السلة/الباك إند — المفتاح ميتكشفش للمتصفح)
```
POST /api/orders/
Header: X-API-Key: <PAY_API_KEY>
{"amount": 25.0, "reference": "CART-1234", "note": "...", "callback_url": "https://..."}
```
الرد: `order_id, unique_amount, address, pay_url, expires_at, ...`

### حالة الطلب
```
GET /api/orders/<order_id>/status/
```
الرد: `status` (pending/paid/expired), `txid`, `paid_at`, ...

### صفحة الدفع الجاهزة (اختيارية)
```
GET /pay/<order_id>/
```
صفحة عربى فيها QR وعداد وتحديث تلقائى. ممكن تستخدمها زى ما هى، أو تعرض الـ QR
فى Next.js بنفسك من بيانات الـ API (شوف `examples/`).

### إشعار الدفع (webhook)
لو الطلب اتعمل بـ `callback_url`، الخدمة بتبعت POST عند التأكيد:
`{"order_id", "reference", "status": "paid", "amount", "txid", "paid_at"}`

## الربط مع Next.js

مجلد `examples/` فيه:
- `route.ts` — route handler فى Next.js ينادى الخدمة من السيرفر (يخفى المفتاح).
- `CryptoPay.tsx` — مكون يعرض QR والمبلغ ويحدّث الحالة كل ١٠ ثوانى.

## لوحة التحكم

`/django-admin/` — سجل دخول بالـ superuser وشوف الطلبات وحالتها والـ TXID،
ومنها تعمل تأكيد يدوى لأى طلب (حالات المبالغ الغلط).

## أمان

- مفيش ولا مفتاح سرى ولا seed phrase — الخدمة بتقرا البلوكشين العام بس.
- المبلغ لازم يطابق للمللى، وماتش تانية لنفس الـ TXID ممنوعة.
- غيّر كل أسرار `.env` قبل التشغيل الحقيقى، وخلى DEBUG=false.
- عنوان الاستقبال عام ومتعمد يبان للعملاء — دى طبيعة الدفع بالكريبتو.
