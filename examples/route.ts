// Next.js route handler (App Router): app/api/crypto/create/route.ts
// بينادى خدمة الدفع من السيرفر عشان مفتاح الـ API ميوصلش المتصفح
import { NextResponse } from "next/server";

const API = "https://pay.your-domain.com";
const KEY = process.env.PAY_API_KEY!; // نفس قيمة PAY_API_KEY فى .env بتاع الخدمة

export async function POST(req: Request) {
  const body = await req.json();
  const r = await fetch(`${API}/api/orders/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": KEY },
    body: JSON.stringify({
      amount: body.amount,
      reference: body.reference,
      callback_url: body.callback_url, // اختيارى: ويب هوك يستلم إشعار الدفع
    }),
  });
  const json = await r.json();
  return NextResponse.json(json, { status: r.status });
}
