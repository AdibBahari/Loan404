# Handlers.py
import os, json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import ContextTypes
import Db, Utils
from datetime import datetime, timedelta
import json
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

# بارگذاری تنظیمات از محیط
ADMIN_CHANNEL_ID = int(os.getenv("ADMIN_CHANNEL_ID", "-1003155299452"))
CARD_NUMBER = os.getenv("CARD_NUMBER", "6219861901382142")
CARD_OWNER = os.getenv("CARD_OWNER", "نام دارنده")
DATA_EXPIRY_HOURS = int(os.getenv("DATA_EXPIRY_HOURS", "12"))

# بارگذاری استان‌ها
PROVINCES = Utils.load_provinces(os.path.join(os.path.dirname(__file__), "data", "provinces.json"))

# تقسیم لیست به صفحات
def chunk_list(l, n):
    for i in range(0, len(l), n):
        yield l[i:i+n]

# --- تابع show_provinces برای نمایش استان‌ها ---
async def show_provinces(update_or_message, context: ContextTypes.DEFAULT_TYPE, page=0):
    per_page = 10
    provinces_list = list(PROVINCES.keys())
    pages = list(chunk_list(provinces_list, per_page))
    page = max(0, min(page, len(pages)-1))
    page_provs = pages[page]

    kb = [[InlineKeyboardButton(p, callback_data=f"prov|{p}|{page}")] for p in page_provs]
    
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"provnav|{page-1}"))
    if page + 1 < len(pages):
        nav.append(InlineKeyboardButton("➡️ بعدی", callback_data=f"provnav|{page+1}"))
    if nav:
        kb.append(nav)
    
    text = "استان خود را انتخاب کنید:"
    if hasattr(update_or_message, "reply_text"):
        await update_or_message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb))
    elif hasattr(update_or_message, "edit_message_text"):
        await update_or_message.edit_message_text(text, reply_markup=InlineKeyboardMarkup(kb))
# --- استارت و منو اصلی ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    Db.init_db()  # مطمئن شو DB ساخته شده
    Db.add_or_update_user(user.id, user.username, user.first_name, user.last_name)
    kb = [
        [InlineKeyboardButton("💍 ثبت‌نام وام ازدواج", callback_data="loan|marriage")],
        [InlineKeyboardButton("👶 ثبت‌نام وام فرزندآوری", callback_data="loan|childbirth")],
        [InlineKeyboardButton("🔎 پیگیری ثبت‌نام", callback_data="menu|status")],
        [InlineKeyboardButton("💬 پشتیبانی", callback_data="menu|support")]
    ]
    await update.message.reply_text(
        "سلام! چه کاری می‌خوای انجام بدی؟",
        reply_markup=InlineKeyboardMarkup(kb)
    )

# --- مسیریاب کلی callback ---
async def callback_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data

    # منو اصلی: انتخاب نوع وام
    if data.startswith("loan|"):
        loan = data.split("|",1)[1]
        context.user_data.clear()
        context.user_data['loan_type'] = loan
        # ازدواج: تصمیم یک نفر یا زوج
        if loan == "marriage":
            kb = [
                [InlineKeyboardButton("ثبت‌نام یک نفر", callback_data="marriage_mode|one")],
                [InlineKeyboardButton("ثبت‌نام زوجین", callback_data="marriage_mode|both")],
                [InlineKeyboardButton("بازگشت ↩️", callback_data="menu|start")]
            ]
            await q.message.reply_text("نوع ثبت‌نام وام ازدواج را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(kb))
            return

        # فرزندآوری: ابتدا شماره فرزند
        else:
            await q.message.reply_text("شمارهٔ فرزند را وارد کنید (مثال: `1` یا `2`)", parse_mode=ParseMode.MARKDOWN)
            context.user_data['expect'] = 'child_number'
            return

    # منوی وضعیت/پشتیبانی ساده
    if data == "menu|status":
        user_apps = list_user_apps(context, q.from_user.id)
        if not user_apps:
            await q.message.reply_text("شما هنوز درخواستی ثبت نکرده‌اید.")
            return
        text = "*درخواست‌های شما:*\n"
        for a in user_apps:
            text += f"• `#{a['id']}` — وضعیت: *{a['status']}* — هزینهٔ ثبت‌نام: `{a['registration_fee']:,}` تومان\n"
            if a.get('tracking_code'):
                text += f"  • کد رهگیری: `{a['tracking_code']}`\n"
        await q.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
        return

    if data == "menu|support":
        await q.message.reply_text("پیام پشتیبانی خود را ارسال کنید؛ پس از ارسال، پیام شما به مدیر فرستاده می‌شود.")
        context.user_data['expect'] = 'support_msg'
        return

    # --- ازدواج: حالت یک نفر یا زوج ---
    if data.startswith("marriage_mode|"):
        mode = data.split("|",1)[1]
        context.user_data['marriage_mode'] = mode
        # شروع جمع‌آوری مشخصات نفر اول
        await q.message.reply_text("مشخصات نفر اول را وارد کنید:\n*نام و نام خانوادگی*:", parse_mode=ParseMode.MARKDOWN)
        context.user_data['expect'] = 'm_p1_name'
        return

    # --- انتخاب استان (صفحه‌بندی) ---
    if data == "menu|provinces":
        return await show_provinces(q.message, context, page=0)

    if data.startswith("provnav|"):
        page = int(data.split("|",1)[1])
        return await show_provinces(q.message, context, page=page)

    if data.startswith("prov|"):
        parts = data.split("|",2)
        prov = parts[1]
        page = int(parts[2]) if len(parts)>2 else 0
        cities = PROVINCES.get(prov, [])
        per_page = 10
        pages = list(chunk_list(cities, per_page))
        page = max(0, min(page, len(pages)-1))
        page_cities = pages[page]
        kb = [[InlineKeyboardButton(c, callback_data=f"city|{prov}|{page}|{idx}")] for idx,c in enumerate(page_cities)]
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"citynav|{prov}|{page-1}"))
        if page+1 < len(pages):
            nav.append(InlineKeyboardButton("➡️ بعدی", callback_data=f"citynav|{prov}|{page+1}"))
        if nav:
            kb.append(nav)
        await q.message.reply_text(f"شهرهای استان *{prov}* را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)
        return

    if data.startswith("citynav|"):
        parts = data.split("|")
        prov = parts[1]; next_page = int(parts[2])
        cities = PROVINCES.get(prov, [])
        per_page = 10
        pages = list(chunk_list(cities, per_page))
        page_cities = pages[next_page]
        kb = [[InlineKeyboardButton(c, callback_data=f"city|{prov}|{next_page}|{idx}")] for idx,c in enumerate(page_cities)]
        nav = []
        if next_page > 0:
            nav.append(InlineKeyboardButton("⬅️ قبلی", callback_data=f"citynav|{prov}|{next_page-1}"))
        if next_page+1 < len(pages):
            nav.append(InlineKeyboardButton("➡️ بعدی", callback_data=f"citynav|{prov}|{next_page+1}"))
        if nav:
            kb.append(nav)
        await q.edit_message_text(f"شهرهای استان *{prov}*:", reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)
        return

    if data.startswith("city|"):
        parts = data.split("|")
        prov = parts[1]; page = int(parts[2]); idx = int(parts[3])
        cities = PROVINCES.get(prov, [])
        per_page = 10
        pages = list(chunk_list(cities, per_page))
        chosen = pages[page][idx]
        # ذخیره انتخاب استان/شهر در user_data
        context.user_data['province'] = prov
        context.user_data['city'] = chosen
        await q.message.reply_text(f"✅ استان *{prov}* و شهر *{chosen}* ثبت شد.", parse_mode=ParseMode.MARKDOWN)
        # ادامهٔ فلو بر اساس انتظار
        expect = context.user_data.get('expect')
        if expect and expect.startswith('m_'):
            # ادامه فرم ازدواج
            if expect == 'm_province':
                # بعد از استان/شهر برای نفر اول بفرست شماره موبایل
                await q.message.reply_text("شماره موبایل (مثل 09xxxxxxxxx) به نام نفر اول را وارد کنید:")
                context.user_data['expect'] = 'm_p1_mobile'
            return
        if expect and expect.startswith('c_'):
            if expect == 'c_province':
                await q.message.reply_text("نام و نام خانوادگی فرزند را وارد کنید:")
                context.user_data['expect'] = 'c_child_name'
            return
        return

    # --- دکمه‌های مدیریتی در کانال: تایید/رد پرداخت ---
    if data.startswith("admin_verify|"):
        parts = data.split("|")
        if len(parts) < 3:
            await q.message.reply_text("پارامتر نامعتبر.")
            return
        _, app_id_s, action = parts
        try:
            app_id = int(app_id_s)
        except:
            await q.message.reply_text("آی‌دی درخواست نامعتبر.")
            return
        app = Db.get_application(app_id)
        if not app:
            await q.message.reply_text("درخواست پیدا نشد.")
            return
        user_chat = app['user_tg_id']
        if action == "approve":
            # تایید نهایی و ارسال کد رهگیری
            code = Utils.gen_tracking_code(8)
            Db.set_application_status(app_id, "confirmed", tracking_code=code)
            try:
                await q.bot.send_message(chat_id=user_chat, text=f"✅ پرداخت شما برای درخواست `#{app_id}` تأیید شد.\nشما در اولویت ثبت‌نام قرار گرفتید.\n🔢 کد رهگیری: `{code}`", parse_mode=ParseMode.MARKDOWN)
            except:
                pass
            await q.message.reply_text(f"درخواست `#{app_id}` تأیید شد. کد رهگیری: `{code}`", parse_mode=ParseMode.MARKDOWN)
        else:
            Db.set_application_status(app_id, "rejected")
            try:
                await q.bot.send_message(chat_id=user_chat, text=f"⚠️ واریزی شما برای درخواست `#{app_id}` تأیید نشد.\nاطلاعات شما تا *{DATA_EXPIRY_HOURS}* ساعت نگهداری می‌شود؛ در غیر این صورت حذف خواهد شد.", parse_mode=ParseMode.MARKDOWN)
            except:
                pass
            await q.message.reply_text(f"درخواست `#{app_id}` رد شد؛ کاربر مطلع شد.", parse_mode=ParseMode.MARKDOWN)
        return

    # fallback
    await q.message.reply_text("عملیات نامشخص است. /start را بزنید.")

# --- توابع پیام متنی (text handler) برای تکمیل فرم‌ها ---
async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text.strip()
    expect = context.user_data.get('expect')

    # پشتیبانی
    if expect == 'support_msg':
        send_txt = f"📩 پیام پشتیبانی از کاربر:\nنام: {user.full_name}\nآیدی: {user.id}\nمتن:\n{text}"
        try:
            await context.bot.send_message(chat_id=ADMIN_CHANNEL_ID, text=send_txt)
            await update.message.reply_text("پیام شما به پشتیبانی ارسال شد. در اسرع وقت پاسخ داده می‌شود.")
        except:
            await update.message.reply_text("ارسال پیام با خطا مواجه شد.")
        context.user_data.pop('expect', None)
        return

    # --- فرایند ثبت‌نام وام ازدواج: نفر اول ---
    if expect == 'm_p1_name':
        context.user_data['p1_name'] = text
        await update.message.reply_text("کد ملی (۱۰ رقم):")
        context.user_data['expect'] = 'm_p1_national'
        return

    if expect == 'm_p1_national':
        if not (text.isdigit() and len(text) == 10):
            await update.message.reply_text("کد ملی نامعتبر؛ لطفاً ۱۰ رقم وارد کنید.")
            return
        context.user_data['p1_national'] = text
        await update.message.reply_text("تاریخ تولد (YYYY-MM-DD):")
        context.user_data['expect'] = 'm_p1_dob'
        return

    if expect == 'm_p1_dob':
        age = Utils.calc_age(text)
        if age < 0:
            await update.message.reply_text("فرمت تاریخ نامعتبر؛ مثال: `1990-05-23`", parse_mode=ParseMode.MARKDOWN)
            return
        context.user_data['p1_dob'] = text
        context.user_data['p1_age'] = age
        await update.message.reply_text("شماره موبایل (به نام ایشان):")
        context.user_data['expect'] = 'm_p1_mobile'
        return

    if expect == 'm_p1_mobile':
        context.user_data['p1_mobile'] = text
        await update.message.reply_text("کد پستی (۱۰ رقم):")
        context.user_data['expect'] = 'm_p1_postal'
        return

    if expect == 'm_p1_postal':
        context.user_data['p1_postal'] = text
        # حالا استان/شهر
        await show_provinces(update, context, page=0)
        context.user_data['expect'] = 'm_province'
        return

    # --- ادامه (در صورت ثبت زوجین: نفر دوم) ---
    if expect == 'm_p2_name':
        context.user_data['p2_name'] = text
        await update.message.reply_text("کد ملی نفر دوم (۱۰ رقم):")
        context.user_data['expect'] = 'm_p2_national'
        return

    if expect == 'm_p2_national':
        if not (text.isdigit() and len(text) == 10):
            await update.message.reply_text("کد ملی نامعتبر؛ ۱۰ رقم وارد کنید.")
            return
        context.user_data['p2_national'] = text
        await update.message.reply_text("تاریخ تولد نفر دوم (YYYY-MM-DD):")
        context.user_data['expect'] = 'm_p2_dob'
        return

    if expect == 'm_p2_dob':
        age = Utils.calc_age(text)
        if age < 0:
            await update.message.reply_text("فرمت تاریخ نامعتبر.")
            return
        context.user_data['p2_dob'] = text
        context.user_data['p2_age'] = age
        await update.message.reply_text("شماره موبایل به نام نفر دوم:")
        context.user_data['expect'] = 'm_p2_mobile'
        return

    if expect == 'm_p2_mobile':
        context.user_data['p2_mobile'] = text
        await update.message.reply_text("کد پستی نفر دوم:")
        context.user_data['expect'] = 'm_p2_postal'
        return

    # --- فرزندآوری: جمع‌آوری اطلاعات ابتدایی ---
    if expect == 'child_number':
        if not text.isdigit():
            await update.message.reply_text("لطفاً فقط عدد وارد کن (مثال: `1` یا `2`)", parse_mode=ParseMode.MARKDOWN)
            return
        n = int(text)
        context.user_data['child_index'] = n
        await update.message.reply_text("نام و نام خانوادگی والد (پدر یا مادر) را وارد کنید:")
        context.user_data['expect'] = 'c_parent_name'
        return

    if expect == 'c_parent_name':
        context.user_data['father_name'] = text
        await update.message.reply_text("کد ملی والد (۱۰ رقم):")
        context.user_data['expect'] = 'c_parent_national'
        return

    if expect == 'c_parent_national':
        if not (text.isdigit() and len(text)==10):
            await update.message.reply_text("کد ملی نامعتبر؛ لطفاً ۱۰ رقم وارد کنید.")
            return
        context.user_data['father_national'] = text
        await update.message.reply_text("تاریخ تولد والد (YYYY-MM-DD):")
        context.user_data['expect'] = 'c_parent_dob'
        return

    if expect == 'c_parent_dob':
        age = Utils.calc_age(text)
        if age < 0:
            await update.message.reply_text("فرمت تاریخ نامعتبر.")
            return
        context.user_data['father_age'] = age
        await update.message.reply_text("شماره موبایل والد:")
        context.user_data['expect'] = 'c_parent_mobile'
        return

    if expect == 'c_parent_mobile':
        context.user_data['father_mobile'] = text
        await update.message.reply_text("کد پستی محل سکونت (۱۰ رقم):")
        context.user_data['expect'] = 'c_postal'
        return

    if expect == 'c_postal':
        context.user_data['postal'] = text
        # استان/شهر
        await show_provinces(update, context, page=0)
        context.user_data['expect'] = 'c_province'
        return

    if expect == 'c_child_name':
        context.user_data['child_name'] = text
        await update.message.reply_text("کد ملی فرزند (اگر ندارد 0 بنویسید):")
        context.user_data['expect'] = 'c_child_national'
        return

    if expect == 'c_child_national':
        txt = text.strip()
        if txt != "0" and not (txt.isdigit() and len(txt)==10):
            await update.message.reply_text("کد ملی نامعتبر؛ ۱۰ رقم وارد کنید یا 0 اگر ندارد.")
            return
        context.user_data['child_national'] = txt
        await update.message.reply_text("تاریخ تولد فرزند (YYYY-MM-DD):")
        context.user_data['expect'] = 'c_child_dob'
        return

    if expect == 'c_child_dob':
        try:
            datetime.strptime(text, "%Y-%m-%d")
        except:
            await update.message.reply_text("فرمت تاریخ نامعتبر.")
            return
        context.user_data['child_dob'] = text
        # انتخاب بانک
        # برای ساده‌سازی: بانک از DB خوانده یا لیست پیش‌فرض
        banks = ["بانک ملت","بانک ملی","بانک سامان","بانک تجارت"]
        kb = [[InlineKeyboardButton(b, callback_data=f"bank|{b}")] for b in banks]
        await update.message.reply_text("بانک مورد نظر را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(kb))
        context.user_data['expect'] = 'c_wait_bank'
        return

    # اگر پیام ناشناس آمد
    await update.message.reply_text("متوجه نشدم. /start را بزنید یا از منو اقدام کن.")

# --- callback از انتخاب بانک (برای هر دو فلو) ---
async def bank_choice_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data
    if not data.startswith("bank|"):
        await q.message.reply_text("بانک نامعتبر.")
        return
    bank = data.split("|",1)[1]
    context.user_data['bank'] = bank

    loan_type = context.user_data.get('loan_type')
    # محاسبهٔ مبلغ و هزینهٔ ثبت‌نام
    if loan_type == "marriage":
        # برای زوج/یک نفر
        mode = context.user_data.get('marriage_mode','one')
        p1_age = context.user_data.get('p1_age', 30)
        p2_age = context.user_data.get('p2_age')  # ممکنه None
        per_person = 300_000_000
        # شرط جوانی که قبلاً اشاره شد:
        if mode == 'both' and p1_age is not None and p2_age is not None:
            if (p1_age < 25 and p2_age < 23) or (p2_age < 25 and p1_age < 23):
                per_person = 350_000_000
        total_loan = per_person * (2 if mode=='both' else 1)
        reg_fee = 500_000 if mode=='both' else 300_000
        # نگهداری در user_data
        context.user_data['computed'] = {'per_person':per_person, 'total_loan':total_loan, 'registration_fee':reg_fee}
        # نمایش خلاصه
        # ساخت دیکشنری خلاصه
        data_summary = {
            'p1_name': context.user_data.get('p1_name'),
            'p1_national': context.user_data.get('p1_national'),
            'p1_age': context.user_data.get('p1_age'),
            'bank': bank,
            'province': context.user_data.get('province'),
            'city': context.user_data.get('city'),
            'loan_amount': total_loan,
            'registration_fee': reg_fee
        }
        text = Utils.marriage_summary_markdown(data_summary)
        kb = [
            [InlineKeyboardButton("کپی شماره کارت", switch_inline_query_current_chat=CARD_NUMBER)],
            [InlineKeyboardButton("تایید و رفتن به پرداخت", callback_data="action|confirm_payment")],
            [InlineKeyboardButton("لغو ثبت‌نام", callback_data="action|cancel")]
        ]
        await q.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)
        return

    elif loan_type == "childbirth":
        # محاسبهٔ مبلغ بر اساس شماره فرزند
        n = context.user_data.get('child_index',1)
        # جدول نمونه (میلیون) — مقادیر قابل ویرایش در Utils
        child_amounts_million = {1:44,2:88,3:132,4:165}
        child_million = child_amounts_million.get(n, 220 if n>=5 else 44)
        # تبدیل به تومان (در این مثالی که اعداد میلیون هستند)
        loan_amount = child_million * 1_000_000
        reg_fee = 250_000 + max(0, n-1) * 10_000
        context.user_data['computed'] = {'child_million':child_million, 'loan_amount':loan_amount, 'registration_fee':reg_fee}
        data_summary = {
            'father_name': context.user_data.get('father_name'),
            'child_name': context.user_data.get('child_name'),
            'child_national': context.user_data.get('child_national'),
            'bank': bank,
            'province': context.user_data.get('province'),
            'city': context.user_data.get('city'),
            'loan_amount': loan_amount,
            'registration_fee': reg_fee,
            'repayment_years': 7
        }
        text = Utils.child_summary_markdown(data_summary)
        kb = [
            [InlineKeyboardButton("کپی شماره کارت", switch_inline_query_current_chat=CARD_NUMBER)],
            [InlineKeyboardButton("تایید و رفتن به پرداخت", callback_data="action|confirm_payment")],
            [InlineKeyboardButton("لغو ثبت‌نام", callback_data="action|cancel")]
        ]
        await q.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)
        return

# --- کاربر زدن دکمهٔ تایید نهایی و رفتن به پرداخت (شبیه‌سازی کارت‌به‌کارت) ---
async def action_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data
    if data == "action|confirm_payment":
        # ذخیره اولیه اپلیکیشن در DB با وضعیت pending و بازگشت app_id
        loan_type = context.user_data.get('loan_type')
        computed = context.user_data.get('computed', {})
        if loan_type == 'marriage':
            registration_fee = computed.get('registration_fee', 300000)
        else:
            registration_fee = computed.get('registration_fee', 250000)
        # serialize data
        app_data = json.dumps(context.user_data, ensure_ascii=False)
        app_id = Db.save_application(q.from_user.id, loan_type, app_data, registration_fee)
        context.user_data['app_id'] = app_id
        # پیام پرداخت (کپی کارت)
        text = (f"*برای پرداخت ثبت‌نام لطفاً مبلغ* `{registration_fee:,}` *تومان را به کارت زیر واریز کنید:*\n\n"
                f"`{CARD_NUMBER}`\n`به نام {CARD_OWNER}`\n\n"
                "_بعد از واریز، رسید (عکس یا متن رسید) را در همین چت ارسال کنید._")
        await q.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
        return

    if data == "action|cancel":
        context.user_data.clear()
        await q.message.reply_text("عملیات لغو شد. اگر خواستی دوباره /start رو بزن.")
        return

# --- دریافت رسید (عکس/دستاورد/متن) و فوروارد به کانال مدیر ---
async def receipt_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    app_id = context.user_data.get('app_id')
    if not app_id:
        await update.message.reply_text("درخواستی برای ارسال رسید پیدا نشد. ابتدا ثبت‌نام را انجام دهید.")
        return

    file_id = None
    text = None
    forwarded_chat_id = None
    forwarded_message_id = None

    # اگر عکس است
    if update.message.photo:
        # forward the message to admin channel to preserve photo
        fwd = await update.message.forward(chat_id=ADMIN_CHANNEL_ID)
        forwarded_chat_id = fwd.chat_id; forwarded_message_id = fwd.message_id
        file_id = update.message.photo[-1].file_id
    elif update.message.document:
        fwd = await update.message.forward(chat_id=ADMIN_CHANNEL_ID)
        forwarded_chat_id = fwd.chat_id; forwarded_message_id = fwd.message_id
        file_id = update.message.document.file_id
    elif update.message.text:
        text = update.message.text.strip()
        f = await context.bot.send_message(chat_id=ADMIN_CHANNEL_ID, text=f"رسید متن از کاربر {user.full_name} (id:{user.id}):\n\n{text}")
        forwarded_chat_id = f.chat_id; forwarded_message_id = f.message_id
    else:
        await update.message.reply_text("نوع پیام پشتیبانی نمی‌شود. لطفاً عکس یا متن رسید ارسال کنید.")
        return

    # ذخیره رسید در DB و تغییر وضعیت به awaiting_confirmation
    Db.set_application_receipt(app_id, file_id, text, forwarded_chat_id, forwarded_message_id)

    # ارسال پیام کنترل به کانال ادمین با دکمه تایید/رد
    kb = [
        [
            InlineKeyboardButton("تأیید پرداخت ✅", callback_data=f"admin_verify|{app_id}|approve"),
            InlineKeyboardButton("رد پرداخت ❌", callback_data=f"admin_verify|{app_id}|reject")
        ]
    ]
    try:
        await context.bot.send_message(chat_id=ADMIN_CHANNEL_ID, text=f"🔔 رسید برای درخواست `#{app_id}` ارسال شد. بررسی کنید.", reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)
    except Exception as e:
        # log error locally
        pass

    await update.message.reply_text("رسید شما دریافت شد و برای بررسی به مدیر ارسال شد. در صورت تایید اطلاع‌رسانی خواهد شد.")
    # پاک کردن app_id از user_data تا اگر کاربر دوباره چیزی ارسال کند تداخل نشود
    context.user_data.pop('app_id', None)
    return

# --- Job: پاکسازی اپلیکیشن‌های تایید نشده پس از DATA_EXPIRY_HOURS ساعت ---
async def cleanup_job(context):
    hours = DATA_EXPIRY_HOURS
    expired = Db.get_expired_awaiting(hours)
    for app_id in expired:
        # حذف اپلیکیشن
        Db.delete_application(app_id)
    return

# --- کمکی: فهرست اپ‌های کاربر برای پیگیری ---
def list_user_apps(context, user_tg_id):
    # ساده: خواندن همه و فیلتربندی — چون جدول small است، این راه مناسبه
    conn = Db._get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id,loan_type,registration_fee,status,created_at,tracking_code FROM applications WHERE user_tg_id=? ORDER BY created_at DESC", (user_tg_id,))
    rows = cur.fetchall()
    conn.close()
    res = []
    for r in rows:
        res.append({"id":r[0],"loan_type":r[1],"registration_fee":r[2],"status":r[3],"created_at":r[4],"tracking_code":r[5]})
    return res
