# Gorakhpur Zone: 10 zile, 62 vidhan sabha seatein (AD_to_AC_Gorakhpur_Zone.xlsx se)
# Har seat: (number, English naam, [Hindi naam aur doosri spelling])
# Kisi seat/zile ko hatana ya jodna ho to bas yahi file badliye.

DISTRICTS = {
    "Gorakhpur": {
        "hi": ["गोरखपुर"],
        "seats": [
            (320, "Caimpiyarganj", ["कैंपियरगंज", "कैम्पियरगंज", "कैंपियरगंज"]),
            (321, "Pipraich", ["पिपराइच"]),
            (322, "Gorakhpur Urban", ["गोरखपुर शहर", "गोरखपुर नगर"]),
            (323, "Gorakhpur Rural", ["गोरखपुर ग्रामीण"]),
            (324, "Sahajanwa", ["सहजनवा", "सहजनवां"]),
            (325, "Khajani", ["खजनी"]),
            (326, "Chauri-Chaura", ["चौरीचौरा", "चौरी चौरा", "चौरी-चौरा"]),
            (327, "Bansgaon", ["बांसगांव", "बांसगाँव", "बाँसगाँव"]),
            (328, "Chillupar", ["चिल्लूपार"]),
        ],
    },
    "Deoria": {
        "hi": ["देवरिया"],
        "seats": [
            (336, "Rudrapur", ["रुद्रपुर"]),
            (337, "Deoria", ["देवरिया सदर"]),
            (338, "Pathardeva", ["पथरदेवा"]),
            (339, "Rampur Karkhana", ["रामपुर कारखाना"]),
            (340, "Bhatpar Rani", ["भाटपार रानी", "भाटपाररानी"]),
            (341, "Salempur", ["सलेमपुर"]),
            (342, "Barhaj", ["बरहज"]),
        ],
    },
    "Kushinagar": {
        "hi": ["कुशीनगर"],
        "seats": [
            (329, "Khadda", ["खड्डा"]),
            (330, "Padrauna", ["पडरौना"]),
            (331, "Tamkuhi Raj", ["तमकुहीराज", "तमकुही राज", "तमकुही"]),
            (332, "Fazilnagar", ["फाजिलनगर", "फ़ाज़िलनगर"]),
            (333, "Kushinagar", ["कुशीनगर सदर"]),
            (334, "Hata", ["हाटा"]),
            (335, "Ramkola", ["रामकोला"]),
        ],
    },
    "Maharajganj": {
        "hi": ["महराजगंज", "महाराजगंज"],
        "seats": [
            (315, "Pharenda", ["फरेंदा"]),
            (316, "Nautanwa", ["नौतनवा"]),
            (317, "Siswa", ["सिसवा"]),
            (318, "Maharajganj", ["महराजगंज सदर"]),
            (319, "Paniyara", ["पनियरा"]),
        ],
    },
    "Basti": {
        "hi": ["बस्ती"],
        "seats": [
            (307, "Harraiya", ["हर्रैया", "हरैया"]),
            (308, "Kaptanganj", ["कप्तानगंज"]),
            (309, "Rudhauli", ["रुधौली"]),
            (310, "Basti Sadar", ["बस्ती सदर"]),
            (311, "Mahadewa", ["महादेवा"]),
        ],
    },
    "Sant Kabir Nagar": {
        "hi": ["संत कबीर नगर", "संतकबीरनगर", "संत कबीरनगर"],
        "seats": [
            (312, "Menhdawal", ["मेंहदावल", "मेहदावल", "मेहंदावल"]),
            (313, "Khalilabad", ["खलीलाबाद"]),
            (314, "Dhanghata", ["धनघटा"]),
        ],
    },
    "Siddharthnagar": {
        "hi": ["सिद्धार्थनगर", "सिद्धार्थ नगर"],
        "seats": [
            (302, "Shohratgarh", ["शोहरतगढ़"]),
            (303, "Kapilvastu", ["कपिलवस्तु"]),
            (304, "Bansi", ["बांसी", "बाँसी"]),
            (305, "Itwa", ["इटवा"]),
            (306, "Doomariyaganj", ["डुमरियागंज", "डुमरियागंज"]),
        ],
    },
    "Azamgarh": {
        "hi": ["आजमगढ़", "आज़मगढ़"],
        "seats": [
            (343, "Atrauliya", ["अतरौलिया"]),
            (344, "Gopalpur", ["गोपालपुर"]),
            (345, "Sagri", ["सगड़ी", "सगड़ी"]),
            (346, "Mubarakpur", ["मुबारकपुर"]),
            (347, "Azamgarh", ["आजमगढ़ सदर"]),
            (348, "Nizamabad", ["निजामाबाद", "निज़ामाबाद"]),
            (349, "Phoolpur Pawai", ["फूलपुर पवई", "फूलपुर-पवई"]),
            (350, "Didarganj", ["दीदारगंज"]),
            (351, "Lalganj", ["लालगंज"]),
            (352, "Mehnagar", ["मेहनगर"]),
        ],
    },
    "Mau": {
        "hi": ["मऊ"],
        "seats": [
            (353, "Madhuban", ["मधुबन"]),
            (354, "Ghosi", ["घोसी"]),
            (355, "Muhammadabad-Gohna", ["मोहम्मदाबाद गोहना", "मुहम्मदाबाद गोहना", "गोहना"]),
            (356, "Mau", ["मऊ सदर"]),
        ],
    },
    "Ballia": {
        "hi": ["बलिया"],
        "seats": [
            (357, "Belthara Road", ["बेल्थरा रोड", "बेल्थरारोड", "बिल्थरा रोड"]),
            (358, "Rasara", ["रसड़ा", "रसड़ा", "रसड़ा"]),
            (359, "Sikanderpur", ["सिकंदरपुर", "सिकन्दरपुर"]),
            (360, "Phephana", ["फेफना"]),
            (361, "Ballia Nagar", ["बलिया नगर"]),
            (362, "Bansdih", ["बांसडीह", "बाँसडीह"]),
            (363, "Bairia", ["बैरिया"]),
        ],
    },
}
