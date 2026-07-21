# Utils.py
import json, os, random
from datetime import datetime

def load_provinces(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# ----- مقادیر قابل تنظیم -----
# **مبالغ وام** بصورت پیش‌فرض در اینجا قرار داده شده — در صورت نیاز مقدارها را تغییر بده
MARRIAGE_PER_PERSON_TOMAN = 300_000_000   # مقدار به تومان یا ریال طبق نیازت (اینجا عدد نمونه)
MARRIAGE_YOUNG_PER_PERSON_TOMAN = 350_000_000
CHILD_BASE_TOMAN = 440000000             # مثال: 44 میلیون تومان => 440000000 ریال/تومان هماهنگ کن
# -----------------------------

def calc_age(birthdate_str: str) -> int:
    try:
        b = datetime.strptime(birthdate_str, "%Y-%m-%d")
        today = datetime.now(timezone.utc)
        age = today.year - b.year - ((today.month, today.day) < (b.month, b.day))
        return age
    except:
        return -1

def gen_tracking_code(length: int = 8) -> str:
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return ''.join(random.choice(chars) for _ in range(length))

def format_toman(n:int) -> str:
    # عدد را با جداکننده هزار نمایش می‌دهد (مثال: ۱٬۲۳۴٬۵۶۷)
    return f"{n:,}"

# پیام‌های استایل‌شده (Markdown)
def marriage_summary_markdown(data: dict) -> str:
    return (
f"*📜 خلاصهٔ اطلاعات تسهیلات قرض‌الحسنه ازدواج*\n"
f"_طبق ماده ۶۸ قانون حمایت از خانواده — ابلاغیه بانک مرکزی_\n\n"
f"👤 *نام:* `{data.get('p1_name')}`\n"
f"🆔 *کد ملی:* `{data.get('p1_national')}`\n"
f"🎂 *سن:* _{data.get('p1_age')}_ سال\n"
f"🏦 *بانک انتخابی:* *{data.get('bank')}*\n"
f"📍 *استان/شهر:* *{data.get('province')} / {data.get('city')}*\n"
f"💰 *مبلغ تسهیلات:* *{format_toman(data.get('loan_amount'))}* تومان\n"
f"📅 *مدت بازپرداخت:* _7 سال_\n"
f"💸 *نرخ کارمزد:* _تقریبی ۴٪_\n\n"
f"*هزینهٔ ثبت‌نام:* `{format_toman(data.get('registration_fee'))}` تومان\n"
f"_برای پرداخت، روی دکمهٔ کپی شماره کارت کلیک کنید و سپس رسید را ارسال نمایید._"
)

def child_summary_markdown(data: dict) -> str:
    return (
f"*📜 خلاصهٔ اطلاعات تسهیلات قرض‌الحسنه فرزندآوری*\n"
f"_طبق ماده ۱۰ قانون جوانی جمعیت — ابلاغیه بانک مرکزی_\n\n"
f"👨‍👩‍👧 *والد:* `{data.get('father_name')}`\n"
f"👶 *نام فرزند:* `{data.get('child_name')}`\n"
f"🆔 *کدملی فرزند:* `{data.get('child_national')}`\n"
f"🏦 *بانک انتخابی:* *{data.get('bank')}*\n"
f"📍 *استان/شهر:* *{data.get('province')} / {data.get('city')}*\n"
f"💰 *مبلغ تسهیلات:* *{format_toman(data.get('loan_amount'))}* تومان\n"
f"📅 *مدت بازپرداخت:* _{data.get('repayment_years','7')} سال_\n\n"
f"*هزینهٔ ثبت‌نام:* `{format_toman(data.get('registration_fee'))}` تومان\n"
f"_برای پرداخت، روی دکمهٔ کپی شماره کارت کلیک کنید و سپس رسید را ارسال نمایید._"
)
