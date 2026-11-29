"""Readable English and Bangla labels for the coded categorical inputs.

The Kaggle copy of the dataset re-numbers each categorical column as 1..n, following the
ascending order of the official UCI codes. This was verified against known category
counts (for example Course 2 = UCI 171 "Animation and Multimedia Design" with 215
students and no first-semester units; Course 12 = UCI 9500 "Nursing" with 766 students;
Application mode 1/8/12 = UCI 1/17/39 with 1,708/872/785 students).

Sources for the English labels:
* UCI Machine Learning Repository, dataset 697, variables table (application mode,
  course, previous qualification, parents' qualifications).
* Realinho et al. (2022), Data 7(11):146, Table A7 (occupations).
* Three mother-only occupation codes (UCI 125, 173, 191) use the UCI variable description.

Bangla labels are translations of the English labels for the interface only. Stored
records always keep the numeric code, so no data changes when the language changes.
"""

from __future__ import annotations

# (uci_code, english, bangla)
COURSE = [
    (33, "Biofuel Production Technologies", "জৈব জ্বালানি উৎপাদন প্রযুক্তি"),
    (171, "Animation and Multimedia Design", "অ্যানিমেশন ও মাল্টিমিডিয়া ডিজাইন"),
    (8014, "Social Service (evening attendance)", "সমাজসেবা (সান্ধ্যকালীন)"),
    (9003, "Agronomy", "কৃষিবিজ্ঞান"),
    (9070, "Communication Design", "কমিউনিকেশন ডিজাইন"),
    (9085, "Veterinary Nursing", "ভেটেরিনারি নার্সিং"),
    (9119, "Informatics Engineering", "ইনফরমেটিক্স ইঞ্জিনিয়ারিং"),
    (9130, "Equinculture", "অশ্বপালন বিদ্যা"),
    (9147, "Management", "ব্যবস্থাপনা"),
    (9238, "Social Service", "সমাজসেবা"),
    (9254, "Tourism", "পর্যটন"),
    (9500, "Nursing", "নার্সিং"),
    (9556, "Oral Hygiene", "মুখগহ্বর স্বাস্থ্যবিধি"),
    (9670, "Advertising and Marketing Management", "বিজ্ঞাপন ও বিপণন ব্যবস্থাপনা"),
    (9773, "Journalism and Communication", "সাংবাদিকতা ও যোগাযোগ"),
    (9853, "Basic Education", "মৌলিক শিক্ষা"),
    (9991, "Management (evening attendance)", "ব্যবস্থাপনা (সান্ধ্যকালীন)"),
]

APPLICATION_MODE = [
    (1, "1st phase – general contingent", "১ম ধাপ – সাধারণ কোটা"),
    (2, "Ordinance No. 612/93", "অধ্যাদেশ নং ৬১২/৯৩"),
    (5, "1st phase – special contingent (Azores Island)", "১ম ধাপ – বিশেষ কোটা (আজোরেস দ্বীপ)"),
    (7, "Holders of other higher courses", "অন্য উচ্চশিক্ষা কোর্সধারী"),
    (10, "Ordinance No. 854-B/99", "অধ্যাদেশ নং ৮৫৪-বি/৯৯"),
    (15, "International student (bachelor)", "আন্তর্জাতিক শিক্ষার্থী (স্নাতক)"),
    (16, "1st phase – special contingent (Madeira Island)", "১ম ধাপ – বিশেষ কোটা (মাদেইরা দ্বীপ)"),
    (17, "2nd phase – general contingent", "২য় ধাপ – সাধারণ কোটা"),
    (18, "3rd phase – general contingent", "৩য় ধাপ – সাধারণ কোটা"),
    (26, "Ordinance No. 533-A/99, item b2 (different plan)", "অধ্যাদেশ নং ৫৩৩-এ/৯৯, ধারা বি২ (ভিন্ন পরিকল্পনা)"),
    (27, "Ordinance No. 533-A/99, item b3 (other institution)", "অধ্যাদেশ নং ৫৩৩-এ/৯৯, ধারা বি৩ (অন্য প্রতিষ্ঠান)"),
    (39, "Over 23 years old", "২৩ বছরের বেশি বয়সী"),
    (42, "Transfer", "স্থানান্তর"),
    (43, "Change of course", "কোর্স পরিবর্তন"),
    (44, "Technological specialization diploma holders", "প্রযুক্তিগত বিশেষায়ন ডিপ্লোমাধারী"),
    (51, "Change of institution/course", "প্রতিষ্ঠান/কোর্স পরিবর্তন"),
    (53, "Short cycle diploma holders", "স্বল্পমেয়াদি ডিপ্লোমাধারী"),
    (57, "Change of institution/course (international)", "প্রতিষ্ঠান/কোর্স পরিবর্তন (আন্তর্জাতিক)"),
]

PREVIOUS_QUALIFICATION = [
    (1, "Secondary education", "মাধ্যমিক শিক্ষা"),
    (2, "Higher education – bachelor's degree", "উচ্চশিক্ষা – ব্যাচেলর ডিগ্রি"),
    (3, "Higher education – degree", "উচ্চশিক্ষা – ডিগ্রি"),
    (4, "Higher education – master's", "উচ্চশিক্ষা – মাস্টার্স"),
    (5, "Higher education – doctorate", "উচ্চশিক্ষা – ডক্টরেট"),
    (6, "Frequency of higher education", "উচ্চশিক্ষায় অংশগ্রহণ"),
    (9, "12th year of schooling – not completed", "দ্বাদশ শ্রেণি – অসম্পূর্ণ"),
    (10, "11th year of schooling – not completed", "একাদশ শ্রেণি – অসম্পূর্ণ"),
    (12, "Other – 11th year of schooling", "অন্যান্য – একাদশ শ্রেণি"),
    (14, "10th year of schooling", "দশম শ্রেণি"),
    (15, "10th year of schooling – not completed", "দশম শ্রেণি – অসম্পূর্ণ"),
    (19, "Basic education 3rd cycle (9th/10th/11th year) or equiv.", "মৌলিক শিক্ষা ৩য় চক্র (৯ম/১০ম/১১শ বর্ষ) বা সমমান"),
    (38, "Basic education 2nd cycle (6th/7th/8th year) or equiv.", "মৌলিক শিক্ষা ২য় চক্র (৬ষ্ঠ/৭ম/৮ম বর্ষ) বা সমমান"),
    (39, "Technological specialization course", "প্রযুক্তিগত বিশেষায়ন কোর্স"),
    (40, "Higher education – degree (1st cycle)", "উচ্চশিক্ষা – ডিগ্রি (১ম চক্র)"),
    (42, "Professional higher technical course", "পেশাগত উচ্চতর কারিগরি কোর্স"),
    (43, "Higher education – master (2nd cycle)", "উচ্চশিক্ষা – মাস্টার্স (২য় চক্র)"),
]

_PARENT_QUALIFICATION_ALL = {
    1: ("Secondary education – 12th year or equiv.", "মাধ্যমিক শিক্ষা – দ্বাদশ শ্রেণি বা সমমান"),
    2: ("Higher education – bachelor's degree", "উচ্চশিক্ষা – ব্যাচেলর ডিগ্রি"),
    3: ("Higher education – degree", "উচ্চশিক্ষা – ডিগ্রি"),
    4: ("Higher education – master's", "উচ্চশিক্ষা – মাস্টার্স"),
    5: ("Higher education – doctorate", "উচ্চশিক্ষা – ডক্টরেট"),
    6: ("Frequency of higher education", "উচ্চশিক্ষায় অংশগ্রহণ"),
    9: ("12th year of schooling – not completed", "দ্বাদশ শ্রেণি – অসম্পূর্ণ"),
    10: ("11th year of schooling – not completed", "একাদশ শ্রেণি – অসম্পূর্ণ"),
    11: ("7th year (old system)", "সপ্তম শ্রেণি (পুরোনো পদ্ধতি)"),
    12: ("Other – 11th year of schooling", "অন্যান্য – একাদশ শ্রেণি"),
    13: ("2nd year complementary high school course", "পরিপূরক উচ্চ বিদ্যালয় কোর্সের ২য় বর্ষ"),
    14: ("10th year of schooling", "দশম শ্রেণি"),
    18: ("General commerce course", "সাধারণ বাণিজ্য কোর্স"),
    19: ("Basic education 3rd cycle (9th/10th/11th year) or equiv.", "মৌলিক শিক্ষা ৩য় চক্র (৯ম/১০ম/১১শ বর্ষ) বা সমমান"),
    20: ("Complementary high school course", "পরিপূরক উচ্চ বিদ্যালয় কোর্স"),
    22: ("Technical-professional course", "কারিগরি-পেশাগত কোর্স"),
    25: ("Complementary high school course – not concluded", "পরিপূরক উচ্চ বিদ্যালয় কোর্স – অসমাপ্ত"),
    26: ("7th year of schooling", "সপ্তম শ্রেণি"),
    27: ("2nd cycle of the general high school course", "সাধারণ উচ্চ বিদ্যালয় কোর্সের ২য় চক্র"),
    29: ("9th year of schooling – not completed", "নবম শ্রেণি – অসম্পূর্ণ"),
    30: ("8th year of schooling", "অষ্টম শ্রেণি"),
    31: ("General course of administration and commerce", "প্রশাসন ও বাণিজ্যের সাধারণ কোর্স"),
    33: ("Supplementary accounting and administration", "সম্পূরক হিসাবরক্ষণ ও প্রশাসন"),
    34: ("Unknown", "অজানা"),
    35: ("Can't read or write", "পড়তে বা লিখতে পারেন না"),
    36: ("Can read without having a 4th year of schooling", "চতুর্থ শ্রেণি ছাড়াই পড়তে পারেন"),
    37: ("Basic education 1st cycle (4th/5th year) or equiv.", "মৌলিক শিক্ষা ১ম চক্র (৪র্থ/৫ম বর্ষ) বা সমমান"),
    38: ("Basic education 2nd cycle (6th/7th/8th year) or equiv.", "মৌলিক শিক্ষা ২য় চক্র (৬ষ্ঠ/৭ম/৮ম বর্ষ) বা সমমান"),
    39: ("Technological specialization course", "প্রযুক্তিগত বিশেষায়ন কোর্স"),
    40: ("Higher education – degree (1st cycle)", "উচ্চশিক্ষা – ডিগ্রি (১ম চক্র)"),
    41: ("Specialized higher studies course", "বিশেষায়িত উচ্চতর অধ্যয়ন কোর্স"),
    42: ("Professional higher technical course", "পেশাগত উচ্চতর কারিগরি কোর্স"),
    43: ("Higher education – master (2nd cycle)", "উচ্চশিক্ষা – মাস্টার্স (২য় চক্র)"),
    44: ("Higher education – doctorate (3rd cycle)", "উচ্চশিক্ষা – ডক্টরেট (৩য় চক্র)"),
}
MOTHER_QUALIFICATION_CODES = [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 14, 18, 19, 22, 26, 27, 29, 30, 34, 35, 36, 37, 38, 39,
                              40, 41, 42, 43, 44]
FATHER_QUALIFICATION_CODES = [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 18, 19, 20, 22, 25, 26, 27, 29, 30, 31, 33, 34,
                              35, 36, 37, 38, 39, 40, 41, 42, 43, 44]

_OCCUPATION_ALL = {
    0: ("Student", "শিক্ষার্থী"),
    1: ("Legislative and executive bodies, directors and executive managers",
        "আইনসভা ও নির্বাহী সংস্থার প্রতিনিধি, পরিচালক ও নির্বাহী ব্যবস্থাপক"),
    2: ("Specialists in intellectual and scientific activities", "বুদ্ধিবৃত্তিক ও বৈজ্ঞানিক কার্যক্রমের বিশেষজ্ঞ"),
    3: ("Intermediate-level technicians and professions", "মধ্যম স্তরের কারিগর ও পেশাজীবী"),
    4: ("Administrative staff", "প্রশাসনিক কর্মী"),
    5: ("Personal services, security and safety workers, and sellers", "ব্যক্তিগত সেবা ও নিরাপত্তা কর্মী এবং বিক্রেতা"),
    6: ("Farmers and skilled workers in agriculture, fisheries and forestry", "কৃষক এবং কৃষি, মৎস্য ও বনায়নের দক্ষ কর্মী"),
    7: ("Skilled workers in industry, construction and craftsmen", "শিল্প ও নির্মাণের দক্ষ কর্মী এবং কারুশিল্পী"),
    8: ("Installation and machine operators and assembly workers", "স্থাপনা ও যন্ত্র পরিচালক এবং সংযোজন কর্মী"),
    9: ("Unskilled workers", "অদক্ষ শ্রমিক"),
    10: ("Armed forces professions", "সশস্ত্র বাহিনীর পেশা"),
    90: ("Other situation", "অন্যান্য অবস্থা"),
    99: ("(blank)", "(ফাঁকা)"),
    101: ("Armed forces officers", "সশস্ত্র বাহিনীর কর্মকর্তা"),
    102: ("Armed forces sergeants", "সশস্ত্র বাহিনীর সার্জেন্ট"),
    103: ("Other armed forces personnel", "সশস্ত্র বাহিনীর অন্যান্য সদস্য"),
    112: ("Directors of administrative and commercial services", "প্রশাসনিক ও বাণিজ্যিক সেবার পরিচালক"),
    114: ("Hotel, catering, trade and other services directors", "হোটেল, খাদ্যসেবা, বাণিজ্য ও অন্যান্য সেবার পরিচালক"),
    121: ("Specialists in the physical sciences, mathematics, engineering and related techniques",
          "ভৌতবিজ্ঞান, গণিত, প্রকৌশল ও সংশ্লিষ্ট কৌশলের বিশেষজ্ঞ"),
    122: ("Health professionals", "স্বাস্থ্য পেশাজীবী"),
    123: ("Teachers", "শিক্ষক"),
    124: ("Specialists in finance, accounting, administrative organization, and public and commercial relations",
          "অর্থ, হিসাবরক্ষণ, প্রশাসনিক সংগঠন এবং জন ও বাণিজ্যিক সম্পর্কের বিশেষজ্ঞ"),
    125: ("Specialists in information and communication technologies (ICT)", "তথ্য ও যোগাযোগ প্রযুক্তি (আইসিটি) বিশেষজ্ঞ"),
    131: ("Intermediate-level science and engineering technicians and professions",
          "মধ্যম স্তরের বিজ্ঞান ও প্রকৌশল কারিগর ও পেশাজীবী"),
    132: ("Intermediate-level health technicians and professionals", "মধ্যম স্তরের স্বাস্থ্য কারিগর ও পেশাজীবী"),
    134: ("Intermediate-level technicians from legal, social, sports, cultural and similar services",
          "আইন, সামাজিক, ক্রীড়া, সাংস্কৃতিক ও অনুরূপ সেবার মধ্যম স্তরের কারিগর"),
    135: ("Information and communication technology technicians", "তথ্য ও যোগাযোগ প্রযুক্তি কারিগর"),
    141: ("Office workers, secretaries in general and data processing operators",
          "অফিস কর্মী, সাধারণ সচিব ও ডেটা প্রক্রিয়াকরণ কর্মী"),
    143: ("Data, accounting, statistical, financial services and registry-related operators",
          "ডেটা, হিসাবরক্ষণ, পরিসংখ্যান, আর্থিক সেবা ও নিবন্ধন-সংক্রান্ত কর্মী"),
    144: ("Other administrative support staff", "অন্যান্য প্রশাসনিক সহায়ক কর্মী"),
    151: ("Personal service workers", "ব্যক্তিগত সেবা কর্মী"),
    152: ("Sellers", "বিক্রেতা"),
    153: ("Personal care workers and the like", "ব্যক্তিগত পরিচর্যা কর্মী ও অনুরূপ"),
    154: ("Protection and security services personnel", "সুরক্ষা ও নিরাপত্তা সেবা কর্মী"),
    161: ("Market-oriented farmers and skilled agricultural and animal production workers",
          "বাজারমুখী কৃষক এবং দক্ষ কৃষি ও পশুপালন কর্মী"),
    163: ("Farmers, livestock keepers, fishermen, hunters and gatherers (subsistence)",
          "জীবিকানির্ভর কৃষক, পশুপালক, জেলে, শিকারি ও সংগ্রাহক"),
    171: ("Skilled construction workers and the like, except electricians", "দক্ষ নির্মাণ কর্মী ও অনুরূপ (বৈদ্যুতিক কর্মী ছাড়া)"),
    172: ("Skilled workers in metallurgy, metalworking and similar", "ধাতুবিদ্যা, ধাতব কাজ ও অনুরূপ ক্ষেত্রের দক্ষ কর্মী"),
    173: ("Skilled workers in printing, precision instruments, jewellery, artisans and the like",
          "মুদ্রণ, সূক্ষ্ম যন্ত্র, অলংকার, কারিগর ও অনুরূপ দক্ষ কর্মী"),
    174: ("Skilled workers in electricity and electronics", "বিদ্যুৎ ও ইলেকট্রনিক্সের দক্ষ কর্মী"),
    175: ("Workers in food processing, woodworking, clothing and other industries and crafts",
          "খাদ্য প্রক্রিয়াকরণ, কাঠ, পোশাক ও অন্যান্য শিল্প ও কারুশিল্পের কর্মী"),
    181: ("Fixed plant and machine operators", "স্থির কারখানা ও যন্ত্র পরিচালক"),
    182: ("Assembly workers", "সংযোজন কর্মী"),
    183: ("Vehicle drivers and mobile equipment operators", "যানবাহন চালক ও চলমান যন্ত্র পরিচালক"),
    191: ("Cleaning workers", "পরিচ্ছন্নতা কর্মী"),
    192: ("Unskilled workers in agriculture, animal production, fisheries and forestry",
          "কৃষি, পশুপালন, মৎস্য ও বনায়নের অদক্ষ শ্রমিক"),
    193: ("Unskilled workers in extractive industry, construction, manufacturing and transport",
          "খনিজ, নির্মাণ, উৎপাদন ও পরিবহন খাতের অদক্ষ শ্রমিক"),
    194: ("Meal preparation assistants", "খাবার প্রস্তুতকরণ সহকারী"),
    195: ("Street vendors (except food) and street service providers", "রাস্তার বিক্রেতা (খাদ্য ছাড়া) ও রাস্তার সেবাদাতা"),
}
MOTHER_OCCUPATION_CODES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 90, 99, 122, 123, 125, 131, 132, 134, 141, 143, 144, 151,
                           152, 153, 171, 173, 175, 191, 192, 193, 194]
FATHER_OCCUPATION_CODES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 90, 99, 101, 102, 103, 112, 114, 121, 122, 123, 124, 131,
                           132, 134, 135, 141, 143, 144, 151, 152, 153, 154, 161, 163, 171, 172, 174, 175, 181, 182,
                           183, 192, 193, 194, 195]


def _from_codes(codes, table):
    return [(code, *table[code]) for code in codes]


# Feature name -> list of (dataset_code, uci_code, english, bangla); dataset codes are 1..n
CATEGORY_LABELS: dict[str, list[tuple[int, int, str, str]]] = {}
for _feature, _rows in {
    "Course": COURSE,
    "Application mode": APPLICATION_MODE,
    "Previous qualification": PREVIOUS_QUALIFICATION,
    "Mother's qualification": _from_codes(MOTHER_QUALIFICATION_CODES, _PARENT_QUALIFICATION_ALL),
    "Father's qualification": _from_codes(FATHER_QUALIFICATION_CODES, _PARENT_QUALIFICATION_ALL),
    "Mother's occupation": _from_codes(MOTHER_OCCUPATION_CODES, _OCCUPATION_ALL),
    "Father's occupation": _from_codes(FATHER_OCCUPATION_CODES, _OCCUPATION_ALL),
}.items():
    CATEGORY_LABELS[_feature] = [(i + 1, uci, en, bn) for i, (uci, en, bn) in enumerate(_rows)]


def options(feature: str, lang: str) -> list[tuple[int, str]]:
    """(dataset_code, label) pairs for a select box, sorted by label."""
    rows = [(r[0], r[3] if lang == "bn" else r[2]) for r in CATEGORY_LABELS[feature]]
    return sorted(rows, key=lambda r: r[1])


def label(feature: str, code: int, lang: str) -> str:
    for row in CATEGORY_LABELS.get(feature, []):
        if row[0] == int(code):
            return row[3] if lang == "bn" else row[2]
    return str(code)


def valid_codes(feature: str) -> set[int]:
    return {r[0] for r in CATEGORY_LABELS[feature]}
