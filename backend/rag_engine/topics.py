"""Curated topic index: maps common legal questions to the *pointer* (law + article number) of the provision that
answers them. The article text still comes from the stored, fetched library; nothing here is legal text.
Each trigger needs every stem in `all`, at least one in `any` (if given) and none in `none`. Words are matched
against the light stems of the query (see retrieval.stem). Pointers were checked against the loaded text."""

AGG = ["سلاح", "اكراه", "ليل", "كسر", "عصاب", "مسكون", "طرق", "عصا", "الة", "مفتاح"]

TOPICS = [
    # --- Penal Code 58/1937 ---
    dict(id="theft_base", law="العقوبات", arts=["318", "311"], all=["سرق"], none=AGG + ["شروع", "قرابه", "زوج"]),
    dict(id="theft_force", law="العقوبات", arts=["314"], all=["سرق", "اكراه"]),
    dict(id="theft_armed", law="العقوبات", arts=["316", "313", "315"], all=["سرق"], any=["سلاح", "ليل", "طرق"]),
    dict(id="murder_planned", law="العقوبات", arts=["230", "231"], all=["قتل", "عمد"], any=["اصرار", "ترصد"], none=["غير", "دون", "بلا"]),
    dict(id="murder_unplanned", law="العقوبات", arts=["234"], all=["قتل", "عمد"], any=["غير", "دون", "بلا"]),
    dict(id="murder", law="العقوبات", arts=["230", "234"], all=["قتل", "عمد"], none=["اصرار", "ترصد", "غير", "دون", "بلا"]),
    dict(id="beating_armed", law="العقوبات", arts=["243"], all=["ضرب"], any=["سلاح", "عصا", "الة", "اسلحه"]),
    dict(id="injury_negligent", law="العقوبات", arts=["244"], all=["خطا"], any=["اصاب", "جرح", "ايذاء", "ضرب"]),
    dict(id="beating", law="العقوبات", arts=["242", "241"], all=["ضرب"], none=["سلاح", "عصا", "الة", "اسلحه", "خط"]),
    dict(id="defamation", law="العقوبات", arts=["303"], all=["قذف"]),
    dict(id="insult", law="العقوبات", arts=["306"], all=["سب"]),
    dict(id="fraud", law="العقوبات", arts=["336"], any=["نصب", "احتيال"]),
    dict(id="breach_trust", law="العقوبات", arts=["341"], all=["امانه", "خيان"]),
    dict(id="kidnap_deceit", law="العقوبات", arts=["290", "289"], all=["خطف"], any=["تحيل", "اكراه", "تحايل"]),
    dict(id="kidnap", law="العقوبات", arts=["289", "290"], all=["خطف"], none=["تحيل", "اكراه", "تحايل"]),
    dict(id="indecent_assault", law="العقوبات", arts=["268", "269"], all=["هتك", "عرض"]),
    dict(id="self_defence_property", law="العقوبات", arts=["250", "245"], all=["دفاع", "مال"]),
    dict(id="self_defence", law="العقوبات", arts=["245", "246"], all=["دفاع"], any=["شرع", "نفس", "قوه"], none=["مال"]),
    # --- Civil Code 131/1948 ---
    dict(id="prescription_general", law="المدني", arts=["374"], all=["تقادم"], any=["مسقط", "التزام", "دين", "مده", "كم"], none=["جنائ", "جنايه", "جنحه", "جريمه", "اجره", "مباني", "فوائد", "دوري", "طبيب", "محام", "مهندس", "ضريب", "رسوم", "مكسب", "جنائي"]),
    dict(id="prescription_periodic", law="المدني", arts=["375"], all=["تقادم"], any=["اجره", "مباني", "فوائد", "دوري", "ايراد", "راتب"]),
    dict(id="prescription_professionals", law="المدني", arts=["376"], all=["تقادم"], any=["طبيب", "محام", "مهندس", "خبير", "سمسار", "معلم"]),
    dict(id="rent_def", law="المدني", arts=["558"], all=["ايجار"], none=["مده", "موت", "انتهاء", "ينتهي", "تجديد", "اجره"]),
    dict(id="rent_death", law="المدني", arts=["601"], all=["ايجار"], any=["موت", "وفاه", "مات", "يموت"]),
    dict(id="rent_renewal", law="المدني", arts=["599", "600"], all=["ايجار"], any=["بقي", "بقاء", "تجدد", "تجديد", "استمر", "ضمني"]),
    dict(id="rent_end", law="المدني", arts=["598", "599", "600"], all=["ايجار"], any=["انتهاء", "ينتهي", "تنتهي", "انقضاء"], none=["موت", "وفاه", "مات", "بقي", "بقاء", "تجدد", "تجديد", "استمر", "ضمني"]),
    dict(id="rent_term", law="المدني", arts=["563", "559"], all=["ايجار"], any=["مده"], none=["انتهاء", "ينتهي", "تنتهي", "تجديد"]),
    dict(id="rent_price", law="المدني", arts=["561", "562"], all=["ايجار"], any=["اجره", "قيمه", "مبلغ"]),
    dict(id="sale_def", law="المدني", arts=["418"], all=["بيع"], any=["عقد", "تعريف", "هو", "معني"]),
    dict(id="contract_formation", law="المدني", arts=["89", "90", "91"], any=["ينعقد", "انعقاد", "تبادل", "ارادتين", "تكوين"], all=["عقد"]),
    dict(id="tort", law="المدني", arts=["163", "164", "165"], all=["خطا", "تعويض"], none=["عقوب", "جنائ"]),
    dict(id="tort_damage", law="المدني", arts=["163", "165"], all=["ضرر"], any=["تسبب", "مسؤول", "مسئول", "تعويض", "يضر"], none=["عقوب", "جنائ", "ايجار", "عقد", "عامل", "مستاجر"]),
    # --- Criminal Procedure 150/1950 ---
    dict(id="criminal_prescription", law="الإجراءات الجنائية", arts=["15", "16"], all=[["تقادم", "تسقط", "سقوط", "مضي", "تنقضي", "انقضاء"], ["جنائ", "جناي", "جنح", "جريم", "عمومي"]]),
    dict(id="pretrial_detention", law="الإجراءات الجنائية", arts=["134", "142", "143"], all=["حبس", "احتياط"]),
    # --- Labour Law 12/2003 ---
    dict(id="maternity", law="العمل", arts=["91"], any=["وضع", "ولاد", "امومه", "حامل"], all=[]),
    dict(id="dismissal_unfair", law="العمل", arts=["122", "120"], all=["فصل"], any=["تعسف", "تعويض", "مبرر", "سبب", "مشروع"]),
    dict(id="dismissal", law="العمل", arts=["69"], all=["فصل"], any=["عامل", "يجوز", "حالات", "اسباب", "جسيم"], none=["تعسف", "تعويض", "مبرر", "سبب مشروع", "بدون سبب"]),
    dict(id="notice", law="العمل", arts=["111", "115", "118"], all=["اخطار"], any=["انهاء", "عقد", "مده", "مهله"]),
    dict(id="working_hours", law="العمل", arts=["80", "81"], all=["ساع"], any=["عمل", "تشغيل", "عامل"]),
    dict(id="retirement_age", law="العمل", arts=["125", "126"], all=["تقاعد"]),
    # --- Civil Procedure 13/1968 ---
    dict(id="appeal_deadline", law="المرافعات", arts=["227"], all=[["استيناف", "استانف", "استئناف", "طعن"], ["ميعاد", "مده", "مهله", "موعد", "كم", "خلال", "يوم"]]),
    # --- Constitution 2014 ---
    dict(id="state_religion", law="دستور", arts=["2"], any=["دين", "اسلام", "شريعه", "لغه"], all=[], none=["عقد", "عمل"]),
    # --- Personal status 25/1929, 25/1920 ---
    dict(id="custody_age", law="25 لسنة 1929", arts=["20"], all=["حضان"]),
    dict(id="wife_alimony", law="25 لسنة 1920", arts=["1"], all=["نفق", ["زوج", "زوجه"]]),
    # --- Cybercrime 175/2018 ---
    dict(id="illegal_access", law="175 لسنة 2018", arts=["14", "15"], all=[["اختراق", "دخول", "اخترق"]], any=["موقع", "حساب", "نظام", "جهاز", "الكتروني", "اليكتروني", "بريد"], none=["منزل", "مسكن"]),
]
