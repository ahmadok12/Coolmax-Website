"""Long-form pages (English + Arabic): About us and the Buyer's guide.

Written for search engines, AI answer engines and voice search: every guide section is a question heading
followed by a short direct answer (about 40-60 words), then detail. Facts here must match the rest of the site
(home "why" points, calculator, FAQ, catalogue data). Update both languages together.
"""

ABOUT = {
    "title": {
        "en": "About Coolmax Wholesale: Air Cooler Supplier in Pakistan",
        "ar": "من نحن: كولماكس للجملة، مورد المكيفات الصحراوية",
    },
    "desc": {
        "en": "Coolmax Wholesale supplies Coolmax, Aolan and PureBreeze evaporative air coolers from Okara, Pakistan to buyers in Pakistan, the Gulf and worldwide.",
        "ar": "كولماكس للجملة تورد مكيفات كولماكس وأولان وبيور بريز الصحراوية من أوكارا في باكستان إلى المشترين في الخليج وباكستان وجميع أنحاء العالم.",
    },
    "h1": {"en": "About [[Coolmax Wholesale]]", "ar": "عن [[كولماكس للجملة]]"},
    "lead": {
        "en": "Coolmax Wholesale is a wholesale supplier of evaporative air coolers based in Okara, Pakistan. We sell three brands, Coolmax, Aolan and PureBreeze, to distributors, dealers, contractors and factories in Pakistan, the Gulf and worldwide.",
        "ar": "كولماكس للجملة مورد بالجملة للمكيفات الصحراوية (مبردات الهواء التبخيرية) مقره أوكارا في باكستان. نبيع ثلاث علامات تجارية، كولماكس وأولان وبيور بريز، للموزعين والتجار والمقاولين والمصانع في باكستان والخليج وجميع أنحاء العالم.",
    },
    "facts": [
        {"n": "3", "en": "Brands: Coolmax, Aolan, PureBreeze", "ar": "علامات: كولماكس وأولان وبيور بريز"},
        {"n": "1,000–80,000", "en": "m³/h airflow range", "ar": "م³/ساعة نطاق تدفق الهواء"},
        {"n": "1", "en": "Business day for a price reply", "ar": "يوم عمل للرد بالأسعار"},
        {"n": "EN · AR · UR", "en": "Languages we work in", "ar": "لغات التواصل"},
    ],
    "sections": {
        "en": [
            ("What we do", [
                "We supply evaporative air coolers in bulk: industrial roof and wall units, portable coolers for shops and outdoor areas, home coolers, solar DC coolers and the Aolan Mini Chiller.",
                "Buyers order full or mixed 40HQ containers, or smaller lots for delivery inside Pakistan. Every product page lists the full catalogue specifications and container loading, so you can plan an order before you ask for a price.",
            ]),
            ("Our brands", [
                "Coolmax is our everyday range, from industrial units to home coolers. Aolan (Fujian) Industry has made evaporative coolers in Fuzhou, China since 1998, exports to 70+ countries and regions, and holds CE, SASO and BV approvals. PureBreeze is our new home and BLDC range, first shown at Canton Fair 2026.",
            ]),
            ("Built to your market", [
                "Coolers are sourced from the factory in China, so voltage, airflow, size and colour can be set for your order. Tell us your country and we match the electrical standard and certificates your market needs.",
            ]),
            ("Where we deliver", [
                "We deliver locally across Pakistan and ship to ports in Saudi Arabia, the UAE, Qatar, Kuwait, Oman, Bahrain and the rest of the world. Send your destination port and quantity and we quote with shipping.",
            ]),
        ],
        "ar": [
            ("ماذا نقدم", [
                "نورّد المكيفات الصحراوية بالجملة: وحدات صناعية للأسطح والجدران، ومكيفات متنقلة للمحلات والمساحات المفتوحة، ومكيفات منزلية، ومكيفات تعمل بالطاقة الشمسية، والميني تشيلر من أولان.",
                "يطلب المشترون حاويات 40HQ كاملة أو مختلطة، أو كميات أصغر للتوصيل داخل باكستان. كل صفحة منتج تعرض المواصفات الكاملة من الكتالوج وكميات التحميل، لتخطط لطلبك قبل طلب السعر.",
            ]),
            ("علاماتنا التجارية", [
                "كولماكس هي تشكيلتنا اليومية من الوحدات الصناعية إلى المنزلية. أولان (فوجيان) تصنع المكيفات الصحراوية في فوتشو بالصين منذ 1998، وتصدر إلى أكثر من 70 دولة ومنطقة، وحاصلة على شهادات CE وSASO وBV. بيور بريز هي تشكيلتنا الجديدة للمنازل بمحرك BLDC، عُرضت لأول مرة في معرض كانتون 2026.",
            ]),
            ("مصممة لسوقك", [
                "نوفّر المكيفات من المصنع في الصين، لذلك يمكن تحديد الجهد الكهربائي وقوة الهواء والحجم واللون حسب طلبك. أخبرنا ببلدك ونطابق المعيار الكهربائي والشهادات التي يحتاجها سوقك.",
            ]),
            ("أين نوّرد", [
                "نوصّل داخل باكستان، ونشحن إلى موانئ السعودية والإمارات وقطر والكويت وعُمان والبحرين وبقية دول العالم. أرسل ميناء الوصول والكمية ونرسل لك السعر مع الشحن.",
            ]),
        ],
    },
    "nap_title": {"en": "Business details", "ar": "بيانات النشاط التجاري"},
}

GUIDE = {
    "title": {
        "en": "Evaporative Air Cooler Buying Guide for Wholesale Buyers",
        "ar": "دليل شراء المكيفات الصحراوية لتجار الجملة",
    },
    "desc": {
        "en": "What an evaporative air cooler is, how it works, how much power it uses, which climates suit it, how many units a space needs and how to order wholesale.",
        "ar": "ما هو المكيف الصحراوي، وكيف يعمل، وكم يستهلك من الكهرباء، وأي مناخ يناسبه، وكم وحدة تحتاج مساحتك، وكيف تطلب بالجملة.",
    },
    "h1": {"en": "Evaporative air cooler [[buying guide]]", "ar": "دليل شراء [[المكيفات الصحراوية]]"},
    "lead": {
        "en": "Short, direct answers to the questions importers, dealers and project buyers ask before ordering evaporative air coolers.",
        "ar": "إجابات قصيرة ومباشرة على أسئلة المستوردين والتجار ومشتري المشاريع قبل طلب المكيفات الصحراوية.",
    },
    "updated": {"en": "Updated", "ar": "آخر تحديث"},
    # (id, question, direct answer, extra paragraphs, bullet list)
    "qa": {
        "en": [
            ("what-is", "What is an evaporative air cooler?",
             "An evaporative air cooler, also called a desert cooler or swamp cooler, cools air by passing it through wet cooling pads. The water evaporates, takes heat out of the air, and a fan blows the cooler, fresh air into the room. It has no compressor and no refrigerant gas.",
             [], []),
            ("how-it-works", "How does an evaporative air cooler work?",
             "A pump wets the cooling pads from a water tank or mains supply. The fan pulls hot outside air through the pads, water evaporates, and the air leaves the cooler several degrees colder. Because it always uses outside air, doors or windows should stay partly open so warm air can escape.",
             [], ["Water tank or float-valve mains supply", "Pump and water distributor wet the pads", "Honeycomb cooling pads", "Axial or centrifugal fan blows the cooled air"]),
            ("power", "How much electricity does an evaporative cooler use compared with AC?",
             "An evaporative air cooler uses about one tenth of the electricity of a compressor air conditioner for a similar space. For example, an 18,000 m³/h industrial unit runs on about 1.1 kW. That is why factories, warehouses and halls choose evaporative cooling where AC would cost too much to run.",
             [], []),
            ("climate", "Where do evaporative air coolers work best?",
             "Evaporative coolers work best in hot, dry climates such as the Gulf, Pakistan, North Africa and other desert regions. At 45 °C and 20% humidity, the air leaving the cooler is about 29 °C. In humid areas the cooling effect is smaller, but they still give strong fresh-air ventilation.",
             ["The table below shows the air temperature leaving the cooler for each outdoor temperature and humidity."], []),
            ("how-many", "How many evaporative coolers do I need?",
             "Multiply floor area by ceiling height to get the room volume, then multiply by the air changes per hour: about 30 for shops and homes, 35 for halls and mosques, 45 for factories and kitchens. Divide the total by one cooler's airflow to get the number of units.",
             ["Example: a 1,000 m² hall with a 6 m ceiling is 6,000 m³. At 35 air changes per hour it needs 210,000 m³/h, which is 12 units of 18,000 m³/h."], []),
            ("types", "Which type of evaporative cooler should I buy?",
             "Choose by the space. Industrial roof or wall units suit factories, warehouses and farms. Portable coolers suit shops, workshops, events and outdoor seating. Home coolers suit rooms. Solar DC coolers suit sites with weak or no grid power. The Mini Chiller gives AC-level cooling with evaporative technology.",
             [], ["Industrial mounted: 13,000–80,000 m³/h", "Portable and outdoor: up to 30,000 m³/h", "Home and room coolers: about 1,000–11,000 m³/h", "Solar DC coolers for off-grid sites", "Aolan Mini Chiller: 25–35 kW cooling, COP 5"]),
            ("container", "How many coolers fit in a 40HQ container?",
             "It depends on the model and whether units ship assembled or SKD (partly knocked down). For example, about 40 assembled or 70 SKD Aolan Wind Supremo industrial units fit in one 40HQ. Every product page on this site lists the 40HQ loading for each model.",
             [], []),
            ("voltage", "Which voltage do evaporative air coolers use?",
             "Home and portable models run on 220–240 V single phase. Industrial models run on 380–415 V three phase, with single-phase options up to 18,000 m³/h. Other voltages and plugs can be made to order for your country.",
             [], []),
            ("certified", "Are the coolers SASO and CE certified?",
             "Aolan holds CE, SASO and BV approvals. Certificates depend on the model, so ask us for the certificate of the model you want before you order, especially for Saudi Arabia and other markets that check conformity at customs.",
             [], []),
            ("order", "How do I order evaporative air coolers wholesale?",
             "Send your space, quantity and destination city or port on WhatsApp. We suggest models, quote the wholesale price with container loading, and reply within one business day. After you confirm, we deliver inside Pakistan or ship to your port.",
             [], ["Send your need on WhatsApp or the inquiry form", "Get models, price and container loading", "Confirm the order and receive delivery or shipment"]),
            ("maintenance", "How do I maintain an evaporative air cooler?",
             "Keep the water clean: drain and rinse the tank regularly, clean the pads and pre-dust filter, and check the pump and float valve before the hot season. Replace cooling pads when they are blocked with scale or dust. Drain the cooler when it is not used for a long time.",
             [], []),
        ],
        "ar": [
            ("what-is", "ما هو المكيف الصحراوي؟",
             "المكيف الصحراوي، أو مبرد الهواء التبخيري، يبرّد الهواء بتمريره عبر خلايا تبريد مبللة بالماء. يتبخر الماء ويسحب الحرارة من الهواء، ثم تدفع المروحة الهواء البارد النقي إلى المكان. لا يحتوي على كمبروسر ولا غاز تبريد.",
             [], []),
            ("how-it-works", "كيف يعمل المكيف الصحراوي؟",
             "مضخة تبلل خلايا التبريد بالماء من الخزان أو من خط الماء. تسحب المروحة الهواء الحار من الخارج عبر الخلايا، فيتبخر الماء ويخرج الهواء أبرد بعدة درجات. ولأنه يستخدم هواءً خارجياً دائماً، يجب ترك الأبواب أو النوافذ مفتوحة جزئياً ليخرج الهواء الدافئ.",
             [], ["خزان ماء أو تغذية من خط الماء بعوامة", "مضخة وموزع ماء لتبليل الخلايا", "خلايا تبريد (هوني كومب)", "مروحة محورية أو طاردة مركزية تدفع الهواء البارد"]),
            ("power", "كم يستهلك المكيف الصحراوي من الكهرباء مقارنة بالمكيف العادي؟",
             "يستهلك المكيف الصحراوي نحو عُشر كهرباء المكيف العادي ذي الكمبروسر لمساحة مماثلة. مثال: وحدة صناعية بتدفق 18,000 م³/ساعة تعمل بنحو 1.1 كيلوواط. لذلك تختار المصانع والمستودعات والقاعات التبريد التبخيري حيث تكون تكلفة تشغيل المكيف العادي مرتفعة.",
             [], []),
            ("climate", "أين تعمل المكيفات الصحراوية بأفضل أداء؟",
             "تعمل المكيفات الصحراوية بأفضل أداء في المناخ الحار الجاف مثل الخليج وباكستان وشمال أفريقيا والمناطق الصحراوية. عند 45 درجة ورطوبة 20% يخرج الهواء من المكيف بنحو 29 درجة. وفي المناطق الرطبة يقل التبريد، لكنها تبقى توفر تهوية قوية بهواء نقي.",
             ["الجدول التالي يعرض حرارة الهواء الخارج من المكيف حسب الحرارة الخارجية والرطوبة."], []),
            ("how-many", "كم مكيفاً صحراوياً أحتاج؟",
             "اضرب المساحة في ارتفاع السقف لتحصل على حجم المكان، ثم اضرب الناتج في معدل تغيير الهواء في الساعة: نحو 30 للمحلات والمنازل، و35 للقاعات والمساجد، و45 للمصانع والمطابخ. اقسم الناتج على تدفق هواء المكيف الواحد لتعرف عدد الوحدات.",
             ["مثال: قاعة مساحتها 1,000 م² وارتفاع سقفها 6 م حجمها 6,000 م³. عند 35 تغييراً للهواء في الساعة تحتاج 210,000 م³/ساعة، أي 12 وحدة بتدفق 18,000 م³/ساعة."], []),
            ("types", "أي نوع من المكيفات الصحراوية أشتري؟",
             "اختر حسب المكان. الوحدات الصناعية للأسطح والجدران تناسب المصانع والمستودعات والمزارع. المكيفات المتنقلة تناسب المحلات والورش والمناسبات والجلسات الخارجية. المكيفات المنزلية تناسب الغرف. المكيفات الشمسية تناسب المواقع بلا كهرباء أو بكهرباء ضعيفة. والميني تشيلر يعطي تبريداً بمستوى المكيفات بتقنية تبخيرية.",
             [], ["صناعية مثبتة: 13,000–80,000 م³/ساعة", "متنقلة وخارجية: حتى 30,000 م³/ساعة", "منزلية وللغرف: نحو 1,000–11,000 م³/ساعة", "مكيفات شمسية للمواقع خارج الشبكة", "ميني تشيلر أولان: تبريد 25–35 كيلوواط ومعامل أداء COP 5"]),
            ("container", "كم مكيفاً في حاوية 40HQ؟",
             "يعتمد على الموديل وعلى الشحن مجمّعاً أو مفككاً جزئياً (SKD). مثال: نحو 40 وحدة مجمّعة أو 70 وحدة SKD من مكيف أولان ويند سوبريمو الصناعي في حاوية 40HQ واحدة. كل صفحة منتج في هذا الموقع تذكر كمية التحميل لكل موديل.",
             [], []),
            ("voltage", "ما هو الجهد الكهربائي للمكيفات الصحراوية؟",
             "الموديلات المنزلية والمتنقلة تعمل على 220–240 فولت أحادي الطور. والصناعية على 380–415 فولت ثلاثي الطور، مع خيار أحادي الطور حتى 18,000 م³/ساعة. ويمكن تصنيع جهد ومقابس أخرى حسب بلدك.",
             [], []),
            ("certified", "هل المكيفات حاصلة على شهادات SASO وCE؟",
             "أولان حاصلة على شهادات CE وSASO وBV. تختلف الشهادات حسب الموديل، لذلك اطلب شهادة الموديل الذي تريده قبل الطلب، خاصة للسعودية والأسواق التي تفحص المطابقة في الجمارك.",
             [], []),
            ("order", "كيف أطلب المكيفات الصحراوية بالجملة؟",
             "أرسل المساحة والكمية ومدينة أو ميناء الوصول عبر واتساب. نقترح الموديلات ونرسل سعر الجملة مع كميات التحميل خلال يوم عمل واحد. بعد التأكيد نوصل داخل باكستان أو نشحن إلى ميناء بلدك.",
             [], ["أرسل طلبك عبر واتساب أو نموذج الطلب", "استلم الموديلات والسعر وكميات التحميل", "أكّد الطلب واستلم التوصيل أو الشحنة"]),
            ("maintenance", "كيف أحافظ على المكيف الصحراوي؟",
             "حافظ على نظافة الماء: أفرغ الخزان واشطفه بانتظام، ونظف الخلايا وفلتر الغبار، وافحص المضخة والعوامة قبل موسم الحر. استبدل خلايا التبريد إذا انسدت بالأملاح أو الغبار. وأفرغ المكيف من الماء إذا لم يُستخدم لفترة طويلة.",
             [], []),
        ],
    },
}

# Extra countries for the inquiry form (MARKETS in data_site.py stay the headline markets).
MORE_COUNTRIES = [
    {"en": "Iraq", "ar": "العراق"},
    {"en": "Jordan", "ar": "الأردن"},
    {"en": "Egypt", "ar": "مصر"},
    {"en": "Libya", "ar": "ليبيا"},
    {"en": "Algeria", "ar": "الجزائر"},
    {"en": "Morocco", "ar": "المغرب"},
    {"en": "Sudan", "ar": "السودان"},
    {"en": "Afghanistan", "ar": "أفغانستان"},
    {"en": "Nigeria", "ar": "نيجيريا"},
    {"en": "Kenya", "ar": "كينيا"},
    {"en": "South Africa", "ar": "جنوب أفريقيا"},
    {"en": "Australia", "ar": "أستراليا"},
    {"en": "United States", "ar": "الولايات المتحدة"},
    {"en": "Mexico", "ar": "المكسيك"},
]
