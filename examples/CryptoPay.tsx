"use client";
// مثال مكون Next.js لصفحة الدفع: يعمل طلب ويعرض QR ويحدّث الحالة تلقائياً
// npm install qrcode.react
import { useEffect, useState } from "react";
import { QRCodeCanvas } from "qrcode.react";

const API = "https://pay.your-domain.com"; // رابط خدمة الدفع

export default function CryptoPay({ amount, reference, onPaid }) {
  const [order, setOrder] = useState(null);
  const [error, setError] = useState("");

  // إنشاء الطلب من السيرفر بتاعك (مش من المتصفح عشان الـ API_KEY مايتكشفش):
  // الـ Next.js route handler / server action ينادى POST /api/orders/ بالمفتاح
  // ويرجع بيانات الطلب للكومبوننت ده.
  useEffect(() => {
    fetch("/api/crypto/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ amount, reference }),
    })
      .then((r) => r.json())
      .then((j) => (j.ok ? setOrder(j) : setError(j.error || "error")))
      .catch(() => setError("network error"));
  }, [amount, reference]);

  // تحديث الحالة كل ١٠ ثوانى
  useEffect(() => {
    if (!order || order.status !== "pending") return;
    const t = setInterval(async () => {
      const r = await fetch(`${API}/api/orders/${order.order_id}/status/`);
      const j = await r.json();
      if (j.ok && j.status !== "pending") {
        setOrder(j);
        if (j.status === "paid" && onPaid) onPaid(j);
      }
    }, 10000);
    return () => clearInterval(t);
  }, [order, onPaid]);

  if (error) return <p>حصل خطأ: {error}</p>;
  if (!order) return <p>جارى تجهيز الدفع...</p>;
  if (order.status === "paid") return <p>✔ تم استلام الدفع. شكراً!</p>;
  if (order.status === "expired") return <p>انتهت مهلة الطلب.</p>;

  return (
    <div dir="rtl" style={{ textAlign: "center" }}>
      <h2>
        {order.unique_amount} {order.token}
      </h2>
      <p>على شبكة Tron ({order.network})</p>
      <div style={{ background: "#fff", display: "inline-block", padding: 16, borderRadius: 12 }}>
        <QRCodeCanvas value={order.address} size={200} />
      </div>
      <p dir="ltr" style={{ fontFamily: "monospace" }}>{order.address}</p>
      <p>أرسل المبلغ بالظبط — النظام بيأكد تلقائياً</p>
    </div>
  );
}
