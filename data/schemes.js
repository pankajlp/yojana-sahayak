// Seed data for the prototype. Hand-written from public information. EVERY entry must be
// re-checked against the official portal before real users see it (see PLAN.md, "Data pipeline").
// Amounts and age limits for Jharkhand schemes change often.

window.LAST_REVIEWED = null; // set to "YYYY-MM-DD" once a human has verified the data

window.GROUPS = [
  { id: "women",    icon: "👩",  en: "Women",              hi: "महिलाएँ" },
  { id: "elderly",  icon: "🧓",  en: "Elderly",            hi: "बुज़ुर्ग" },
  { id: "farmers",  icon: "🌾",  en: "Farmers",            hi: "किसान" },
  { id: "students", icon: "🎓",  en: "Students",           hi: "विद्यार्थी" },
  { id: "workers",  icon: "🛠️", en: "Workers / Jobs",     hi: "मज़दूर / रोज़गार" },
  { id: "business", icon: "🏪",  en: "Self-employment",    hi: "स्वरोज़गार" },
  { id: "housing",  icon: "🏠",  en: "Housing",            hi: "आवास" },
  { id: "food",     icon: "🍚",  en: "Ration / Food",      hi: "राशन / अनाज" },
  { id: "health",   icon: "🏥",  en: "Health",             hi: "स्वास्थ्य" },
  { id: "disabled", icon: "♿",  en: "Persons with disability", hi: "दिव्यांगजन" },
  { id: "papers",   icon: "📄",  en: "Certificates",       hi: "प्रमाण पत्र" },
  { id: "more",     icon: "📚",  en: "More schemes",       hi: "अन्य योजनाएँ" }
];

// Shared document names, referenced by key from each scheme.
window.DOCS = {
  aadhaar:   { en: "Aadhaar card", hi: "आधार कार्ड" },
  bank:      { en: "Bank passbook (account linked to Aadhaar)", hi: "बैंक पासबुक (आधार से जुड़ा खाता)" },
  ration:    { en: "Ration card", hi: "राशन कार्ड" },
  residence: { en: "Residence certificate or Voter ID", hi: "आवासीय प्रमाण पत्र या वोटर आईडी" },
  photo:     { en: "2 passport-size photos", hi: "2 पासपोर्ट साइज़ फोटो" },
  mobile:    { en: "Working mobile number", hi: "चालू मोबाइल नंबर" },
  age:       { en: "Age proof (birth certificate / school certificate / Aadhaar)", hi: "उम्र का प्रमाण (जन्म प्रमाण पत्र / स्कूल प्रमाण पत्र / आधार)" },
  caste:     { en: "Caste certificate", hi: "जाति प्रमाण पत्र" },
  income:    { en: "Income certificate", hi: "आय प्रमाण पत्र" },
  land:      { en: "Land papers (khatiyan / rasid)", hi: "ज़मीन के कागज़ (खतियान / रसीद)" },
  jobcard:   { en: "MGNREGA job card", hi: "मनरेगा जॉब कार्ड" },
  marks:     { en: "10th and 12th marksheets", hi: "10वीं और 12वीं की मार्कशीट" },
  admission: { en: "College admission letter and fee details", hi: "कॉलेज का दाखिला पत्र और फीस का विवरण" },
  school:    { en: "Certificate from school (class / enrolment)", hi: "स्कूल से प्रमाण पत्र (कक्षा / नामांकन)" },
  disability:{ en: "Disability certificate / UDID card (if applicable)", hi: "दिव्यांगता प्रमाण पत्र / UDID कार्ड (यदि लागू)" },
  death:     { en: "Husband's death certificate (for widows)", hi: "पति का मृत्यु प्रमाण पत्र (विधवा के लिए)" },
  project:   { en: "Simple business plan / quotation", hi: "व्यवसाय की साधारण योजना / कोटेशन" },
  selfdecl:  { en: "Self-declaration form (from the office)", hi: "स्व-घोषणा पत्र (कार्यालय से)" }
};

window.SCHEMES = [
  {
    id: "maiyan",
    myscheme: "jmmsy",
    groups: ["women"],
    name: { en: "Mukhyamantri Maiyan Samman Yojana", hi: "मुख्यमंत्री मंईयां सम्मान योजना" },
    dept: { en: "Women, Child Development & Social Security Dept.", hi: "महिला, बाल विकास एवं सामाजिक सुरक्षा विभाग" },
    benefit: { en: "₹2,500 every month sent directly to the woman's bank account.", hi: "हर महीने ₹2,500 सीधे महिला के बैंक खाते में।" },
    questions: [
      { en: "Are you a woman aged between 18 and 50 years?", hi: "क्या आप 18 से 50 वर्ष की महिला हैं?" },
      { en: "Are you a permanent resident of Jharkhand?", hi: "क्या आप झारखंड की स्थायी निवासी हैं?" },
      { en: "Do you have your own bank account linked to Aadhaar?", hi: "क्या आपका अपना बैंक खाता आधार से जुड़ा है?" },
      { en: "Is anyone in your family a government employee or an income-tax payer?", hi: "क्या आपके परिवार में कोई सरकारी कर्मचारी या आयकर (इनकम टैक्स) देने वाला है?", eligible_if: "no" },
      { en: "Do you already get any other government pension?", hi: "क्या आपको पहले से कोई और सरकारी पेंशन मिलती है?", eligible_if: "no" }
    ],
    docs: ["aadhaar", "bank", "ration", "residence", "photo", "mobile"],
    where: { en: "Your Anganwadi centre, a government camp, or a Pragya Kendra. Online form on the official portal.", hi: "अपने आंगनबाड़ी केंद्र, सरकारी शिविर या प्रज्ञा केंद्र पर। आधिकारिक पोर्टल पर ऑनलाइन फॉर्म भी।" },
    official: { en: "Anganwadi Sevika → Block Development Officer (BDO)", hi: "आंगनबाड़ी सेविका → प्रखंड विकास पदाधिकारी (BDO)" },
    portal: "https://mmmsy.jharkhand.gov.in",
    days: 30,
    central: false
  },
  {
    id: "pension",
    myscheme: "spy",
    groups: ["elderly", "women", "disabled"],
    name: { en: "Mukhyamantri Sarvjan Pension Yojana", hi: "मुख्यमंत्री सर्वजन पेंशन योजना" },
    dept: { en: "Women, Child Development & Social Security Dept.", hi: "महिला, बाल विकास एवं सामाजिक सुरक्षा विभाग" },
    benefit: { en: "₹1,000 pension every month in your bank account.", hi: "हर महीने ₹1,000 पेंशन बैंक खाते में।" },
    questions: [
      { en: "Are you 60+ years old, OR a widow (18+), OR a person with disability, OR from a PVTG family?", hi: "क्या आप 60+ वर्ष के हैं, या विधवा (18+), या दिव्यांग, या आदिम जनजाति (PVTG) परिवार से हैं?" },
      { en: "Are you a resident of Jharkhand?", hi: "क्या आप झारखंड के निवासी हैं?" },
      { en: "Do you get a pension from a government job?", hi: "क्या आपको किसी सरकारी नौकरी की पेंशन मिलती है?", eligible_if: "no" }
    ],
    docs: ["aadhaar", "bank", "age", "residence", "photo", "death", "disability"],
    where: { en: "Block office (Social Security section) or Pragya Kendra.", hi: "प्रखंड कार्यालय (सामाजिक सुरक्षा शाखा) या प्रज्ञा केंद्र।" },
    official: { en: "Block Social Security in-charge / BDO → District Social Security Officer", hi: "प्रखंड सामाजिक सुरक्षा प्रभारी / BDO → ज़िला सामाजिक सुरक्षा पदाधिकारी" },
    portal: "https://jssp.jharkhand.gov.in",
    days: 30,
    central: false
  },
  {
    id: "abua-awas",
    myscheme: "aay",
    groups: ["housing"],
    name: { en: "Abua Awas Yojana", hi: "अबुआ आवास योजना" },
    dept: { en: "Rural Development Dept.", hi: "ग्रामीण विकास विभाग" },
    benefit: { en: "Money to build a 3-room pucca house, paid in instalments.", hi: "3 कमरों का पक्का घर बनाने के लिए किस्तों में राशि।" },
    questions: [
      { en: "Do you live in a village in Jharkhand?", hi: "क्या आप झारखंड के किसी गाँव में रहते हैं?" },
      { en: "Does your family already have a pucca house?", hi: "क्या आपके परिवार के पास पहले से पक्का घर है?", eligible_if: "no" },
      { en: "Have you already received a house under PM Awas / Indira Awas?", hi: "क्या आपको पहले पीएम आवास / इंदिरा आवास में घर मिल चुका है?", eligible_if: "no" },
      { en: "Is anyone in your family a government employee or an income-tax payer?", hi: "क्या परिवार में कोई सरकारी कर्मचारी या आयकर (इनकम टैक्स) देने वाला है?", eligible_if: "no" }
    ],
    docs: ["aadhaar", "bank", "ration", "jobcard", "residence", "photo"],
    where: { en: "Gram Panchayat office or the block office.", hi: "ग्राम पंचायत कार्यालय या प्रखंड कार्यालय।" },
    official: { en: "Panchayat Secretary → Block Development Officer (BDO)", hi: "पंचायत सचिव → प्रखंड विकास पदाधिकारी (BDO)" },
    portal: "https://jharkhand.gov.in",
    days: 60,
    central: false
  },
  {
    id: "green-ration",
    myscheme: "jsfss",
    groups: ["food"],
    name: { en: "Green Ration Card (Jharkhand State Food Security Scheme)", hi: "हरा राशन कार्ड (झारखंड राज्य खाद्य सुरक्षा योजना)" },
    dept: { en: "Food, Public Distribution & Consumer Affairs Dept.", hi: "खाद्य, सार्वजनिक वितरण एवं उपभोक्ता मामले विभाग" },
    benefit: { en: "Monthly food grain per family member at the ration shop.", hi: "राशन दुकान से परिवार के हर सदस्य को हर महीने अनाज।" },
    questions: [
      { en: "Does your family already have a red or yellow (NFSA) ration card?", hi: "क्या आपके परिवार के पास पहले से लाल या पीला (NFSA) राशन कार्ड है?", eligible_if: "no" },
      { en: "Is your family poor and not paying income tax?", hi: "क्या आपका परिवार गरीब है और आयकर नहीं देता?" },
      { en: "Are you a resident of Jharkhand?", hi: "क्या आप झारखंड के निवासी हैं?" }
    ],
    docs: ["aadhaar", "bank", "residence", "income", "photo", "mobile"],
    where: { en: "Block supply office or Pragya Kendra. Online on the AAHAR portal.", hi: "प्रखंड आपूर्ति कार्यालय या प्रज्ञा केंद्र। आहार पोर्टल पर ऑनलाइन।" },
    official: { en: "Block Supply Officer → District Supply Officer (DSO)", hi: "प्रखंड आपूर्ति पदाधिकारी → ज़िला आपूर्ति पदाधिकारी (DSO)" },
    portal: "https://aahar.jharkhand.gov.in",
    days: 30,
    central: false
  },
  {
    id: "ayushman",
    groups: ["health"],
    name: { en: "Ayushman Bharat – Mukhyamantri Jan Arogya Yojana", hi: "आयुष्मान भारत – मुख्यमंत्री जन आरोग्य योजना" },
    dept: { en: "Health Dept. / Jharkhand State Arogya Society", hi: "स्वास्थ्य विभाग / झारखंड राज्य आरोग्य सोसाइटी" },
    benefit: { en: "Free treatment up to ₹5 lakh per family per year at listed hospitals.", hi: "सूचीबद्ध अस्पतालों में प्रति परिवार हर साल ₹5 लाख तक मुफ़्त इलाज।" },
    questions: [
      { en: "Does your family have a ration card?", hi: "क्या आपके परिवार के पास राशन कार्ड है?" },
      { en: "Are you a resident of Jharkhand?", hi: "क्या आप झारखंड के निवासी हैं?" }
    ],
    docs: ["aadhaar", "ration", "mobile"],
    where: { en: "Pragya Kendra / CSC, or the Ayushman Mitra desk at a listed hospital.", hi: "प्रज्ञा केंद्र / CSC, या सूचीबद्ध अस्पताल में आयुष्मान मित्र डेस्क।" },
    official: { en: "Ayushman Mitra at hospital → District Coordinator / Civil Surgeon", hi: "अस्पताल में आयुष्मान मित्र → ज़िला समन्वयक / सिविल सर्जन" },
    portal: "https://beneficiary.nha.gov.in",
    helpline: "14555",
    days: 15,
    central: true
  },
  {
    id: "mgnrega",
    groups: ["workers"],
    name: { en: "MGNREGA – Job card and 100 days of work", hi: "मनरेगा – जॉब कार्ड और 100 दिन का काम" },
    dept: { en: "Rural Development Dept.", hi: "ग्रामीण विकास विभाग" },
    benefit: { en: "Up to 100 days of paid work a year near your village. If work is not given within 15 days of asking, you can claim unemployment allowance.", hi: "साल में 100 दिन तक गाँव के पास मज़दूरी वाला काम। माँगने के 15 दिन में काम न मिले तो बेरोज़गारी भत्ता माँग सकते हैं।" },
    questions: [
      { en: "Are you 18 or older?", hi: "क्या आपकी उम्र 18 वर्ष या उससे अधिक है?" },
      { en: "Do you live in a village (rural area)?", hi: "क्या आप गाँव (ग्रामीण क्षेत्र) में रहते हैं?" },
      { en: "Are you willing to do manual work?", hi: "क्या आप शारीरिक मेहनत का काम करने को तैयार हैं?" }
    ],
    docs: ["aadhaar", "bank", "photo", "residence"],
    where: { en: "Gram Panchayat. Always ask for a dated receipt when you apply for a job card or for work.", hi: "ग्राम पंचायत। जॉब कार्ड या काम के लिए आवेदन करते समय तारीख वाली रसीद ज़रूर लें।" },
    official: { en: "Rozgar Sevak / Mukhiya → Block Programme Officer / BDO", hi: "रोज़गार सेवक / मुखिया → प्रखंड कार्यक्रम पदाधिकारी / BDO" },
    portal: "https://nrega.nic.in",
    days: 15,
    central: true
  },
  {
    id: "savitribai",
    myscheme: "spksy",
    groups: ["students", "women"],
    name: { en: "Savitribai Phule Kishori Samriddhi Yojana", hi: "सावित्रीबाई फुले किशोरी समृद्धि योजना" },
    dept: { en: "Women, Child Development & Social Security Dept.", hi: "महिला, बाल विकास एवं सामाजिक सुरक्षा विभाग" },
    benefit: { en: "Money for girls in instalments from class 8 to age 18–19 (about ₹40,000 in total).", hi: "बेटियों को कक्षा 8 से 18–19 वर्ष की उम्र तक किस्तों में राशि (कुल लगभग ₹40,000)।" },
    questions: [
      { en: "Is the girl studying in class 8 to 12, or aged 18–19?", hi: "क्या बेटी कक्षा 8 से 12 में पढ़ रही है, या 18–19 वर्ष की है?" },
      { en: "Is she one of the first two daughters of her mother?", hi: "क्या वह अपनी माँ की पहली दो बेटियों में से एक है?" },
      { en: "Is either parent a government employee, a government pensioner or an income-tax payer?", hi: "क्या माता या पिता में से कोई सरकारी कर्मचारी, सरकारी पेंशन पाने वाला या आयकर देने वाला है?", eligible_if: "no" },
      { en: "Is the family a resident of Jharkhand?", hi: "क्या परिवार झारखंड का निवासी है?" }
    ],
    docs: ["aadhaar", "bank", "school", "residence", "photo", "selfdecl"],
    where: { en: "Through the school, Anganwadi centre, or block office.", hi: "स्कूल, आंगनबाड़ी केंद्र या प्रखंड कार्यालय के माध्यम से।" },
    official: { en: "School Headmaster / Anganwadi Sevika → District Social Welfare Officer", hi: "स्कूल प्रधानाध्यापक / आंगनबाड़ी सेविका → ज़िला समाज कल्याण पदाधिकारी" },
    portal: "https://savitribaipksy.jharkhand.gov.in",
    days: 45,
    central: false
  },
  {
    id: "guruji",
    myscheme: "gsccs",
    groups: ["students"],
    name: { en: "Guruji Student Credit Card Yojana", hi: "गुरुजी स्टूडेंट क्रेडिट कार्ड योजना" },
    dept: { en: "Higher & Technical Education Dept.", hi: "उच्च एवं तकनीकी शिक्षा विभाग" },
    benefit: { en: "Education loan up to ₹15 lakh at low interest, without collateral.", hi: "बिना गारंटी के कम ब्याज पर ₹15 लाख तक का शिक्षा ऋण।" },
    questions: [
      { en: "Did you pass 10th and 12th from Jharkhand?", hi: "क्या आपने 10वीं और 12वीं झारखंड से पास की है?" },
      { en: "Have you got admission in a well-ranked institution (NIRF top 200, or NAAC grade A or above)? Ask your college if unsure.", hi: "क्या आपको किसी अच्छी रैंक वाले संस्थान (NIRF टॉप 200, या NAAC ग्रेड A या उससे ऊपर) में दाखिला मिला है? पक्का न हो तो कॉलेज से पूछें।" },
      { en: "Have you already taken another education loan for this course?", hi: "क्या आपने इस कोर्स के लिए पहले से कोई दूसरा शिक्षा ऋण (लोन) लिया है?", eligible_if: "no" },
      { en: "Are you 40 years old or younger?", hi: "क्या आपकी उम्र 40 वर्ष या उससे कम है?" }
    ],
    docs: ["aadhaar", "marks", "admission", "residence", "income", "bank", "photo"],
    where: { en: "Apply online on the GSCC portal; the district education office helps with verification.", hi: "GSCC पोर्टल पर ऑनलाइन आवेदन; ज़िला शिक्षा कार्यालय सत्यापन में मदद करता है।" },
    official: { en: "District nodal officer (education) / Bank branch manager", hi: "ज़िला नोडल पदाधिकारी (शिक्षा) / बैंक शाखा प्रबंधक" },
    portal: "https://gscc.jharkhand.gov.in",
    days: 30,
    central: false
  },
  {
    id: "rojgar-srijan",
    myscheme: "mmrsy",
    groups: ["business", "workers"],
    name: { en: "Mukhyamantri Rojgar Srijan Yojana", hi: "मुख्यमंत्री रोज़गार सृजन योजना" },
    dept: { en: "Welfare Dept. (ST/SC/OBC/Minority development corporations)", hi: "कल्याण विभाग (अनुसूचित जनजाति/जाति/पिछड़ा/अल्पसंख्यक विकास निगम)" },
    benefit: { en: "Loan at 6% interest to start your own work, with 40% subsidy (up to ₹5 lakh). Loans up to ₹50,000 need no guarantor.", hi: "अपना काम शुरू करने के लिए 6% ब्याज पर ऋण, 40% अनुदान (अधिकतम ₹5 लाख)। ₹50,000 तक के ऋण पर गारंटर नहीं चाहिए।" },
    questions: [
      { en: "Are you between 18 and 50 years old?", hi: "क्या आपकी उम्र 18 से 50 वर्ष के बीच है?" },
      { en: "Are you a permanent resident of Jharkhand?", hi: "क्या आप झारखंड के स्थायी निवासी हैं?" },
      { en: "Is your family's yearly income ₹5 lakh or less?", hi: "क्या आपके परिवार की सालाना आय ₹5 लाख या उससे कम है?" },
      { en: "Do you have a government or semi-government job?", hi: "क्या आपकी कोई सरकारी या अर्ध-सरकारी नौकरी है?", eligible_if: "no" },
      { en: "Do you have an unpaid (defaulted) bank loan?", hi: "क्या आपका कोई बैंक लोन बकाया (डिफ़ॉल्ट) है?", eligible_if: "no" }
    ],
    docs: ["aadhaar", "caste", "income", "residence", "bank", "project", "photo"],
    where: { en: "District Welfare Office, or online on the CMEGP portal.", hi: "ज़िला कल्याण कार्यालय, या CMEGP पोर्टल पर ऑनलाइन।" },
    official: { en: "District Welfare Officer", hi: "ज़िला कल्याण पदाधिकारी" },
    portal: "https://cmegp.jharkhand.gov.in",
    days: 45,
    central: false
  },
  {
    id: "pm-kisan",
    groups: ["farmers"],
    name: { en: "PM-KISAN Samman Nidhi", hi: "पीएम-किसान सम्मान निधि" },
    dept: { en: "Agriculture Dept. (Central scheme)", hi: "कृषि विभाग (केंद्रीय योजना)" },
    benefit: { en: "₹6,000 a year in three instalments to farmer families.", hi: "किसान परिवार को साल में ₹6,000, तीन किस्तों में।" },
    questions: [
      { en: "Is there farm land in your name?", hi: "क्या आपके नाम पर खेती की ज़मीन है?" },
      { en: "Does anyone in your family pay income tax or work as a government employee?", hi: "क्या परिवार में कोई आयकर (इनकम टैक्स) देता है या सरकारी कर्मचारी है?", eligible_if: "no" }
    ],
    docs: ["aadhaar", "bank", "land", "mobile"],
    where: { en: "Pragya Kendra / CSC, or online on the PM-KISAN portal (e-KYC needed).", hi: "प्रज्ञा केंद्र / CSC, या पीएम-किसान पोर्टल पर ऑनलाइन (e-KYC ज़रूरी)।" },
    official: { en: "Block Agriculture Officer → District Agriculture Officer", hi: "प्रखंड कृषि पदाधिकारी → ज़िला कृषि पदाधिकारी" },
    portal: "https://pmkisan.gov.in",
    helpline: "155261",
    days: 60,
    central: true
  },
  {
    id: "certificates",
    groups: ["papers"],
    name: { en: "Caste / Income / Residence certificate (JharSewa)", hi: "जाति / आय / आवासीय प्रमाण पत्र (झारसेवा)" },
    dept: { en: "Revenue Dept. — covered by the Right to Service Act", hi: "राजस्व विभाग — सेवा का अधिकार कानून के अंतर्गत" },
    benefit: { en: "These certificates are needed for most schemes. The law sets a time limit to issue them.", hi: "ज़्यादातर योजनाओं के लिए ये प्रमाण पत्र ज़रूरी हैं। क़ानून में इन्हें देने की समय-सीमा तय है।" },
    questions: [
      { en: "Are you a resident of Jharkhand?", hi: "क्या आप झारखंड के निवासी हैं?" }
    ],
    docs: ["aadhaar", "ration", "land", "photo", "selfdecl"],
    where: { en: "Pragya Kendra / CSC, or online on JharSewa. Keep the acknowledgement slip — it shows the due date.", hi: "प्रज्ञा केंद्र / CSC, या झारसेवा पर ऑनलाइन। पावती संभालकर रखें — उसमें नियत तारीख होती है।" },
    official: { en: "Circle Officer (CO) → appeal to SDO under the Right to Service Act", hi: "अंचल अधिकारी (CO) → सेवा का अधिकार कानून के तहत SDO के पास अपील" },
    portal: "https://jharsewa.jharkhand.gov.in",
    days: 30,
    central: false
  }
];

// Escalation ladder used by the grievance letter generator.
window.LADDER = [
  { id: "block",  en: "Block Development Officer (BDO) / Circle Officer (CO)", hi: "प्रखंड विकास पदाधिकारी (BDO) / अंचल अधिकारी (CO)",
    tip: { en: "Go in person with two copies of the letter. Get the second copy stamped as a receipt.", hi: "पत्र की दो कॉपी लेकर खुद जाएँ। दूसरी कॉपी पर मुहर लगवाकर रसीद के रूप में रखें।" } },
  { id: "district", en: "Deputy Commissioner (DC), district", hi: "उपायुक्त (DC), ज़िला",
    tip: { en: "Email addresses are on your district website (e.g. ranchi.nic.in). DCs also hold public hearings (Janta Darbar).", hi: "ईमेल पता ज़िले की वेबसाइट पर मिलेगा (जैसे ranchi.nic.in)। उपायुक्त जनता दरबार भी लगाते हैं।" } },
  { id: "state",  en: "Chief Minister's Jan Samvad (state grievance)", hi: "मुख्यमंत्री जनसंवाद (राज्य शिकायत)",
    tip: { en: "Call 181 and give your application number. Note down the complaint number they give you.", hi: "181 पर कॉल करें और आवेदन संख्या बताएँ। जो शिकायत संख्या मिले उसे लिख लें।" } },
  { id: "central", en: "CPGRAMS (for central schemes)", hi: "CPGRAMS (केंद्रीय योजनाओं के लिए)",
    tip: { en: "File online at pgportal.gov.in. Paste the letter below into the complaint box.", hi: "pgportal.gov.in पर ऑनलाइन दर्ज करें। नीचे का पत्र शिकायत बॉक्स में चिपका दें।" } }
];
