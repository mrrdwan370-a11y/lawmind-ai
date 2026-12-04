from django.core.management.base import BaseCommand
from legal_library.models import Category

CATS = [
 ("constitution","الدستور المصري","Egyptian Constitution"),("civil","القانون المدني","Civil Law"),("criminal","القانون الجنائي","Criminal Law"),
 ("criminal-procedure","الإجراءات الجنائية","Criminal Procedure"),("civil-commercial-procedure","المرافعات المدنية والتجارية","Civil and Commercial Procedure"),
 ("commercial","القانون التجاري","Commercial Law"),("labor","قانون العمل","Labor Law"),("administrative","القانون الإداري","Administrative Law"),
 ("constitutional","القانون الدستوري","Constitutional Law"),("personal-status","الأحوال الشخصية","Personal Status Law"),("tax","القانون الضريبي","Tax Law"),
 ("investment","قانون الاستثمار","Investment Law"),("companies","قانون الشركات","Companies Law"),("ip","الملكية الفكرية","Intellectual Property Law"),
 ("cybercrime","مكافحة الجرائم المعلوماتية","Cybercrime Law"),("evidence","قانون الإثبات","Evidence Law"),("real-estate","العقارات والملكية","Real Estate and Property Law"),
 ("consumer","حماية المستهلك","Consumer Protection Law"),("insurance","التأمينات والضمان الاجتماعي","Insurance and Social Security Law"),
 ("traffic","المرور","Traffic Law"),("environment","البيئة","Environmental Law"),("international","القانون الدولي","International Law"),
 ("regulations","اللوائح التنفيذية","Regulations and Executive Regulations"),("decrees","القرارات الوزارية","Ministerial Decrees"),
 ("judicial","المبادئ والأحكام القضائية","Official Judicial Principles and Decisions"),("books","الكتب والأبحاث المرخصة","Licensed Legal Books and Academic Research"),
]

class Command(BaseCommand):
    help = "Create the initial Egyptian legal categories (names only, no legal content)."
    def handle(self, *a, **k):
        for i, (s, ar, en) in enumerate(CATS):
            Category.objects.update_or_create(slug=s, defaults=dict(name_ar=ar, name_en=en, order=i))
        self.stdout.write(f"{len(CATS)} categories ready")
