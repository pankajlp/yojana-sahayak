(() => {
  const CFG = window.APP_CONFIG, CURATED = window.SCHEMES, GROUPS = window.GROUPS, DOCS = window.DOCS, LADDER = window.LADDER;
  // Imported myScheme entries, minus schemes that have ended and ones a curated entry already covers.
  const covered = new Set(CURATED.map((s) => s.myscheme).filter(Boolean));
  const IMPORTED = (window.MYSCHEME || []).filter((s) => !covered.has(s.slug) && !(s.closeDate && new Date(s.closeDate) < new Date()));
  const SCHEMES = [...CURATED, ...IMPORTED];

  const UI = {
    hi: {
      appName: "योजना सहायक – झारखंड",
      disclaimer: "यह एक स्वतंत्र सहायता ऐप है, सरकारी ऐप नहीं। जानकारी बदल सकती है — आवेदन से पहले कार्यालय या आधिकारिक पोर्टल पर पुष्टि करें।",
      supportLink: "पसंद आया? सहयोग करें",
      heroTitle: "आपके लिए कौन-सी सरकारी योजना है?",
      heroSub: "अपना समूह चुनें या योजना का नाम खोजें।",
      search: "योजना खोजें…", speak: "🎤 बोलें", listening: "सुन रहे हैं…",
      allSchemes: "सभी योजनाएँ", back: "← वापस", noResults: "कोई योजना नहीं मिली।",
      steps: ["जानकारी", "पात्रता", "दस्तावेज़", "कहाँ जाएँ", "क्या बोलें", "शिकायत"],
      benefit: "क्या मिलेगा", dept: "विभाग", readAloud: "🔊 सुनें", stop: "⏹ रोकें",
      unverified: "यह जानकारी अभी जाँची नहीं गई है। आवेदन से पहले आधिकारिक पोर्टल पर पुष्टि करें।",
      yes: "हाँ", no: "नहीं", selfDeclared: "अपनी जानकारी के अनुसार जवाब दें। यह स्व-घोषणा है — गलत जानकारी देने पर लाभ रुक सकता है।",
      eligibleYes: "✅ आप इस योजना के लिए पात्र लगते हैं।", eligibleNo: "⚠️ आपके जवाबों के अनुसार आप शायद पात्र नहीं हैं। फिर भी कार्यालय में पूछ सकते हैं, या नीचे दूसरी योजनाएँ देखें।",
      answerAll: "सभी सवालों का जवाब दें।",
      voiceConfirm: "🎤 आवाज़ से पुष्टि करें", tapConfirm: "✔ मैं पुष्टि करता/करती हूँ", confirmed: "✅ पुष्टि हो गई। अब दस्तावेज़ तैयार करें।",
      confirmPrompt: "आपने सभी सवालों का जवाब हाँ दिया है। क्या यह सही है? हाँ या नहीं बोलें।", heard: "सुना गया",
      next: "आगे →", docsIntro: "इन कागज़ों की मूल प्रति और 2 फोटोकॉपी साथ रखें। जो तैयार है उस पर टिक करें:",
      docsReady: "तैयार", whereTitle: "कहाँ आवेदन करें", whomTitle: "किससे मिलें", portal: "आधिकारिक पोर्टल", helpline: "हेल्पलाइन",
      timeTitle: "कितना समय लगना चाहिए", daysLabel: "लगभग {n} दिन। इससे ज़्यादा देर हो तो 'शिकायत' चरण देखें।",
      afterTitle: "जमा करने के बाद ज़रूर करें",
      after: ["रसीद (पावती) माँगें, उस पर तारीख और आवेदन संख्या हो।", "अधिकारी का नाम और पद लिख लें।", "पूछें कि किस तारीख तक काम होगा।", "रसीद की फोटो फोन में खींच लें।"],
      sayIntro: "अधिकारी से इस तरह बात करें:", ifRefused: "अगर मना करें तो विनम्रता से कहें:",
      refusedLine: "कृपया मना करने का कारण लिखकर दे दीजिए, ताकि मैं कमी पूरी कर सकूँ।",
      griefIntro: "अगर समय-सीमा बीत गई है और काम नहीं हुआ, तो नीचे जानकारी भरें। हम आपके लिए शिकायत पत्र / ईमेल तैयार कर देंगे।",
      f_name: "आपका नाम", f_gender: "आप", female: "महिला", male: "पुरुष", f_guardian: "पिता / पति का नाम",
      f_village: "गाँव / मोहल्ला", f_panchayat: "पंचायत", f_block: "प्रखंड (ब्लॉक)", f_district: "ज़िला", f_mobile: "मोबाइल नंबर",
      f_appno: "आवेदन संख्या (रसीद पर)", f_date: "आवेदन की तारीख", f_level: "किसे शिकायत भेजनी है", f_email: "अधिकारी का ईमेल (अगर पता हो)",
      makeLetter: "पत्र बनाएँ", late: "आवेदन को {d} दिन हो गए — तय समय ({n} दिन) से {x} दिन ज़्यादा।", notLate: "आवेदन को {d} दिन हुए हैं। तय समय {n} दिन है — {x} दिन और इंतज़ार करें, फिर भी पत्र तैयार है।",
      subject: "विषय", copy: "📋 कॉपी करें", copied: "कॉपी हो गया", email: "✉️ ईमेल ऐप में खोलें", whatsapp: "🟢 व्हाट्सऐप पर भेजें",
      ladderTitle: "शिकायत की सीढ़ी — पहले नीचे वाले से शुरू करें", privacy: "आपकी जानकारी सिर्फ़ इसी फोन में रहती है।",
      otherSchemes: "आपके समूह की दूसरी योजनाएँ",
      mainSchemes: "मुख्य योजनाएँ", seeAll: "सभी {n} योजनाएँ देखें →",
      appliesIntro: "नीचे दी गई हर शर्त पढ़ें — क्या यह आप पर लागू होती है?",
      fromMyscheme: "स्रोत: myScheme.gov.in (भारत सरकार), {d} को लिया गया। हमारी टीम ने अभी इसकी जाँच नहीं की है।",
      sourceLink: "पूरी जानकारी myScheme पर", howToApply: "आवेदन कैसे करें", online: "ऑनलाइन", offline: "ऑफ़लाइन (कार्यालय जाकर)",
      officialGeneric: "विभाग: {dept}। प्रखंड कार्यालय (BDO) में पूछें कि यह योजना कौन-सी शाखा देखती है, और उस अधिकारी का नाम व पद लिख लें।",
      noDays: "समय-सीमा तय नहीं बताई गई है। आवेदन करते समय पूछें कि काम कितने दिन में होगा, और वह तारीख रसीद पर लिखवाएँ।",
      sinceOnly: "आवेदन को {d} दिन हो गए हैं।", links: "उपयोगी लिंक",
      supportTitle: "सहयोग करें", supportBody: "यह सेवा सबके लिए मुफ़्त है और रहेगी। अगर इससे आपकी मदद हुई, तो अपनी इच्छा से जितना चाहें उतना दें — ₹1 भी चलेगा।",
      payUpi: "UPI ऐप से भुगतान करें", share: "📤 किसी ज़रूरतमंद को भेजें", shareText: "झारखंड की सरकारी योजनाओं की जानकारी, पात्रता, दस्तावेज़ और शिकायत पत्र — मुफ़्त:",
      navSchemes: "📋 योजनाएँ", navPanchayat: "🏛️ पंचायत का हिसाब", navAbout: "ℹ️ जानकारी", privacy: "गोपनीयता नीति",
      panchayatCardTitle: "🏛️ अपनी पंचायत का हिसाब देखें",
      panchayatCardSub: "पंचायत को कितना पैसा मिला, कितना ख़र्च हुआ, और कौन-से काम मंज़ूर हैं — सरकारी पोर्टल के अनुसार।",
      aboutTitle: "योजना सहायक के बारे में",
      aboutIntro: "योजना सहायक झारखंड के लोगों के लिए एक मुफ़्त, स्वतंत्र सहायता सेवा है। यह सरकारी वेबसाइट नहीं है।",
      aboutWhatTitle: "यहाँ आप क्या कर सकते हैं",
      aboutWhat: ["{n} सरकारी योजनाएँ खोजें — अपने समूह (किसान, महिला, बुज़ुर्ग, छात्र…) से या नाम से।",
        "हाँ/नहीं सवालों से देखें कि आप पात्र लगते हैं या नहीं।",
        "कौन-से दस्तावेज़ ले जाने हैं, कहाँ जाना है, किससे मिलना है और क्या बोलना है।",
        "काम में देरी हो तो शिकायत पत्र तैयार करें और प्रिंट करें।",
        "अपनी ग्राम पंचायत का पैसा और मंज़ूर काम देखें, और ज़रूरत हो तो RTI से जानकारी माँगें।"],
      aboutDataTitle: "जानकारी कहाँ से आती है",
      aboutData: ["योजनाएँ: myScheme.gov.in (भारत सरकार) और हमारी टीम द्वारा लिखी मुख्य योजनाएँ। जिन पर “जाँची नहीं गई” लिखा है, उनकी पुष्टि आधिकारिक पोर्टल पर ज़रूर करें।",
        "पंचायत का हिसाब: eGramSwaraj (पंचायती राज मंत्रालय) के सार्वजनिक आँकड़े, हर हफ़्ते अपडेट। अभी हज़ारीबाग और कोडरमा ज़िले।"],
      aboutPrivacyTitle: "आपकी जानकारी",
      aboutPrivacy: "इस वेबसाइट पर कोई लॉगिन नहीं है। आप जो भरते हैं (जैसे शिकायत पत्र का नाम-पता) वह सिर्फ़ आपके फ़ोन/ब्राउज़र में रहता है, हमारे पास नहीं आता।",
      aboutWhatsapp: "📱 WhatsApp पर भी यही मदद जल्द ही सबके लिए शुरू होगी — आवाज़ से भी बात कर सकेंगे।"
    },
    en: {
      appName: "Yojana Sahayak – Jharkhand",
      disclaimer: "This is an independent help app, not a government app. Details can change — confirm at the office or official portal before applying.",
      supportLink: "Found it useful? Support us",
      heroTitle: "Which government scheme is for you?",
      heroSub: "Pick your group or search for a scheme.",
      search: "Search schemes…", speak: "🎤 Speak", listening: "Listening…",
      allSchemes: "All schemes", back: "← Back", noResults: "No schemes found.",
      steps: ["About", "Eligibility", "Documents", "Where to go", "What to say", "Complaint"],
      benefit: "What you get", dept: "Department", readAloud: "🔊 Listen", stop: "⏹ Stop",
      unverified: "This information has not been verified yet. Confirm on the official portal before applying.",
      yes: "Yes", no: "No", selfDeclared: "Answer based on your own situation. This is a self-declaration — wrong information can stop your benefit.",
      eligibleYes: "✅ You appear to be eligible for this scheme.", eligibleNo: "⚠️ Based on your answers you may not be eligible. You can still ask at the office, or see other schemes below.",
      answerAll: "Please answer all questions.",
      voiceConfirm: "🎤 Confirm by voice", tapConfirm: "✔ I confirm", confirmed: "✅ Confirmed. Now get your documents ready.",
      confirmPrompt: "You answered yes to all questions. Is that correct? Say yes or no.", heard: "Heard",
      next: "Next →", docsIntro: "Carry originals and 2 photocopies of each. Tick what you have ready:",
      docsReady: "ready", whereTitle: "Where to apply", whomTitle: "Whom to meet", portal: "Official portal", helpline: "Helpline",
      timeTitle: "How long it should take", daysLabel: "About {n} days. If it takes longer, see the 'Complaint' step.",
      afterTitle: "After you submit, always",
      after: ["Ask for a receipt (acknowledgement) with the date and application number.", "Write down the officer's name and post.", "Ask by what date the work will be done.", "Take a photo of the receipt on your phone."],
      sayIntro: "Speak to the officer like this:", ifRefused: "If they refuse, politely say:",
      refusedLine: "Please give me the reason for refusal in writing, so that I can fix what is missing.",
      griefIntro: "If the time limit has passed and the work is not done, fill in the details below. We will prepare a complaint letter / email for you.",
      f_name: "Your name", f_gender: "You are", female: "Woman", male: "Man", f_guardian: "Father's / Husband's name",
      f_village: "Village / Locality", f_panchayat: "Panchayat", f_block: "Block", f_district: "District", f_mobile: "Mobile number",
      f_appno: "Application number (on receipt)", f_date: "Date you applied", f_level: "Send complaint to", f_email: "Officer's email (if known)",
      makeLetter: "Make letter", late: "It has been {d} days — {x} days past the time limit ({n} days).", notLate: "It has been {d} days. The time limit is {n} days — wait {x} more days, but the letter is ready if you need it.",
      subject: "Subject", copy: "📋 Copy", copied: "Copied", email: "✉️ Open in email app", whatsapp: "🟢 Send on WhatsApp",
      ladderTitle: "Complaint ladder — start from the first step", privacy: "Your details stay only on this phone.",
      otherSchemes: "Other schemes in your group",
      mainSchemes: "Main schemes", seeAll: "See all {n} schemes →",
      appliesIntro: "Read each condition below — does it apply to you?",
      fromMyscheme: "Source: myScheme.gov.in (Government of India), fetched {d}. Not yet checked by our team.",
      sourceLink: "Full details on myScheme", howToApply: "How to apply", online: "Online", offline: "Offline (at the office)",
      officialGeneric: "Department: {dept}. Ask at the block office (BDO) which section handles this scheme, and write down that officer's name and post.",
      noDays: "No time limit is stated. When you apply, ask how many days it will take and get that date written on your receipt.",
      sinceOnly: "It has been {d} days since you applied.", links: "Useful links",
      supportTitle: "Support us", supportBody: "This service is free for everyone and will stay free. If it helped you, give whatever you wish — even ₹1.",
      payUpi: "Pay with a UPI app", share: "📤 Share with someone who needs it", shareText: "Free help with Jharkhand government schemes — eligibility, documents and complaint letters:",
      navSchemes: "📋 Schemes", navPanchayat: "🏛️ Panchayat accounts", navAbout: "ℹ️ About", privacy: "Privacy policy",
      panchayatCardTitle: "🏛️ See your panchayat's accounts",
      panchayatCardSub: "How much money your panchayat got, how much it spent, and which works are approved — as per the government portal.",
      aboutTitle: "About Yojana Sahayak",
      aboutIntro: "Yojana Sahayak is a free, independent help service for the people of Jharkhand. It is not a government website.",
      aboutWhatTitle: "What you can do here",
      aboutWhat: ["Find {n} government schemes — by your group (farmers, women, elderly, students…) or by name.",
        "Answer simple yes/no questions to see whether you seem eligible.",
        "Know which documents to carry, where to go, whom to meet and what to say.",
        "If your work is delayed, prepare and print a complaint letter.",
        "See your gram panchayat's money and approved works, and ask for details through RTI if needed."],
      aboutDataTitle: "Where the information comes from",
      aboutData: ["Schemes: myScheme.gov.in (Government of India) plus main schemes written by our team. Where it says “not yet checked”, confirm on the official portal.",
        "Panchayat accounts: public data from eGramSwaraj (Ministry of Panchayati Raj), updated weekly. Currently Hazaribagh and Koderma districts."],
      aboutPrivacyTitle: "Your information",
      aboutPrivacy: "There is no login on this website. What you fill in (like your name and address for a complaint letter) stays only on your phone/browser; it never reaches us.",
      aboutWhatsapp: "📱 The same help on WhatsApp will open for everyone soon — you will be able to talk by voice too."
    }
  };

  let lang = load("ys_lang") || "hi";
  const state = { answers: {}, confirmed: {}, docs: load("ys_docs", true) || {} };
  const $app = document.getElementById("app");

  // ---------- helpers ----------
  function load(k, json) { try { const v = localStorage.getItem(k); return json ? JSON.parse(v) : v; } catch { return null; } }
  function save(k, v) { try { localStorage.setItem(k, typeof v === "string" ? v : JSON.stringify(v)); } catch {} }
  const t = (k) => UI[lang][k];
  const L = (o) => (o && (o[lang] || o.en)) || "";
  const fmt = (s, m) => s.replace(/\{(\w+)\}/g, (_, k) => m[k]);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const speechLang = () => (lang === "hi" ? "hi-IN" : "en-IN");
  const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;

  function speak(text) {
    if (!("speechSynthesis" in window)) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = speechLang(); u.rate = 0.9;
    speechSynthesis.speak(u);
    return u;
  }
  function listen(onText, onEnd) {
    if (!Rec) return false;
    const r = new Rec();
    r.lang = speechLang(); r.interimResults = false; r.maxAlternatives = 1;
    r.onresult = (e) => onText(e.results[0][0].transcript);
    r.onend = () => onEnd && onEnd();
    r.onerror = () => onEnd && onEnd();
    r.start();
    return true;
  }
  // Curated and imported schemes store questions/documents differently; read them through these.
  const pick = (o) => (o && (o[lang] && o[lang].length ? o[lang] : o.en)) || [];
  const questionsOf = (s) => (s.source ? pick(s.eligibility) : s.questions.map(L));
  const docsOf = (s) => (s.source ? pick(s.docList) : s.docs.map((k) => L(DOCS[k])));
  const docKeysOf = (s) => (s.source ? docsOf(s).map((_, i) => lang + i) : s.docs);
  const answerKey = (s) => (s.source ? `${s.id}:${lang}` : s.id);
  const fetchedOn = (s) => new Date(s.fetchedAt).toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN");

  const readBtn = (text) => `<button class="btn" type="button" data-say="${esc(text)}">${t("readAloud")}</button>`;

  function applyStatic() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-t]").forEach((el) => (el.textContent = t(el.dataset.t)));
    document.getElementById("langBtn").textContent = lang === "hi" ? "English" : "हिंदी";
  }

  // ---------- views ----------
  function schemeCard(s) {
    return `<a class="card link" href="#/scheme/${s.id}"><strong>${esc(L(s.name))}</strong><div class="muted">${esc(L(s.benefit))}</div></a>`;
  }

  function viewHome() {
    return `
      <h1>${t("heroTitle")}</h1>
      <p class="muted">${t("heroSub")}</p>
      <div class="row" style="margin-bottom:12px">
        <input id="q" class="search" style="flex:3 1 200px;margin:0" type="search" placeholder="${t("search")}">
        ${Rec ? `<button id="mic" class="btn" type="button" style="flex:1 1 100px">${t("speak")}</button>` : ""}
      </div>
      <div id="results"></div>
      <a class="card link" href="panchayat.html" style="border-left:4px solid var(--accent)"><strong>${t("panchayatCardTitle")}</strong><div class="muted">${t("panchayatCardSub")}</div></a>
      <div class="grid" id="groups">
        ${GROUPS.map((g) => `<a class="tile" href="#/group/${g.id}"><span class="ico">${g.icon}</span>${esc(L(g))}</a>`).join("")}
      </div>
      <h2>${t("mainSchemes")}</h2>
      ${CURATED.map(schemeCard).join("")}
      <a class="btn block" href="#/all">${fmt(t("seeAll"), { n: SCHEMES.length })}</a>`;
  }

  function viewAll() {
    return `<a href="#/">${t("back")}</a><h1>${t("allSchemes")} (${SCHEMES.length})</h1>${SCHEMES.map(schemeCard).join("")}`;
  }

  function viewAbout() {
    const li = (xs) => `<ul>${xs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
    return `<a href="#/">${t("back")}</a><h1>ℹ️ ${t("aboutTitle")}</h1>
      <p>${t("aboutIntro")}</p>
      <h2>${t("aboutWhatTitle")}</h2>${li(t("aboutWhat").map((x) => fmt(x, { n: SCHEMES.length })))}
      <p class="row"><a class="btn primary" href="#/">${t("navSchemes")}</a><a class="btn" href="panchayat.html">${t("navPanchayat")}</a></p>
      <h2>${t("aboutDataTitle")}</h2>${li(t("aboutData"))}
      <h2>${t("aboutPrivacyTitle")}</h2><p>${t("aboutPrivacy")} <a href="privacy.html">${t("privacy")}</a></p>
      <p class="ok">${t("aboutWhatsapp")}</p>`;
  }

  function bindHome() {
    const q = document.getElementById("q"), res = document.getElementById("results"), groups = document.getElementById("groups");
    const run = () => {
      const s = q.value.trim().toLowerCase();
      groups.hidden = !!s;
      if (!s) { res.innerHTML = ""; return; }
      const hits = SCHEMES.filter((x) => [x.name.en, x.name.hi, x.benefit.en, x.benefit.hi, ...x.groups].join(" ").toLowerCase().includes(s));
      res.innerHTML = hits.length ? hits.map(schemeCard).join("") : `<p class="muted">${t("noResults")}</p>`;
    };
    q.addEventListener("input", run);
    const mic = document.getElementById("mic");
    if (mic) mic.onclick = () => {
      mic.textContent = t("listening");
      listen((txt) => { q.value = txt; run(); }, () => (mic.textContent = t("speak")));
    };
  }

  function viewGroup(id) {
    const g = GROUPS.find((x) => x.id === id);
    if (!g) return viewHome();
    const list = SCHEMES.filter((s) => s.groups.includes(id));
    return `<a href="#/">${t("back")}</a><h1>${g.icon} ${esc(L(g))}</h1>${list.map(schemeCard).join("") || `<p>${t("noResults")}</p>`}`;
  }

  function stepTabs(s, step) {
    return `<nav class="steps">${t("steps").map((name, i) =>
      `<button type="button" data-step="${i}" ${i === step ? 'aria-current="step"' : ""}>${i + 1}. ${name}</button>`).join("")}</nav>`;
  }
  const nextBtn = (s, step) => step < 5 ? `<a class="btn primary block" href="#/scheme/${s.id}/${step + 1}">${t("next")}</a>` : "";

  function viewScheme(id, step) {
    const s = SCHEMES.find((x) => x.id === id);
    if (!s) return viewHome();
    step = Math.max(0, Math.min(5, step || 0));
    const head = `<a href="#/">${t("back")}</a><h1>${esc(L(s.name))}</h1>${stepTabs(s, step)}`;
    const verify = s.source
      ? (s.reviewed ? "" : `<p class="note">${fmt(t("fromMyscheme"), { d: fetchedOn(s) })} <a href="${s.sourceUrl}" target="_blank" rel="noopener">${t("sourceLink")}</a></p>`)
      : (window.LAST_REVIEWED ? "" : `<p class="note">${t("unverified")}</p>`);
    const body = [stepAbout, stepElig, stepDocs, stepWhere, stepSay, stepGrief][step](s);
    return head + verify + body + nextBtn(s, step);
  }

  function stepAbout(s) {
    const more = s.source ? pick(s.benefits) : [];
    const text = `${L(s.name)}. ${L(s.benefit)} ${more.join(" ")}`;
    return `<div class="card"><h2>${t("benefit")}</h2><p>${esc(L(s.benefit))}</p>
      ${more.length ? `<ul>${more.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
      <p class="muted">${t("dept")}: ${esc(L(s.dept))}</p>${readBtn(text)}</div>`;
  }

  function stepElig(s) {
    const a = state.answers[answerKey(s)] || {};
    const questions = questionsOf(s);
    const qs = questions.map((q, i) => `
      <div class="q"><p>${i + 1}. ${esc(q)}</p>
        <div class="yn">
          <button type="button" data-q="${i}" data-v="1" aria-pressed="${a[i] === true}">${t("yes")}</button>
          <button type="button" data-q="${i}" data-v="0" aria-pressed="${a[i] === false}">${t("no")}</button>
        </div></div>`).join("");
    const done = questions.every((_, i) => i in a);
    // Some questions ask about something that rules a person out ("eligible_if: no"); imported ones are all "yes".
    const eligibleIf = (i) => !(s.questions && s.questions[i] && s.questions[i].eligible_if === "no");
    const allYes = done && questions.every((_, i) => a[i] === eligibleIf(i));
    let result = "";
    if (done && allYes) {
      result = state.confirmed[s.id]
        ? `<p class="ok">${t("confirmed")}</p>`
        : `<p class="ok">${t("eligibleYes")}</p><div class="row">
            ${Rec ? `<button class="btn primary" id="vconfirm" type="button">${t("voiceConfirm")}</button>` : ""}
            <button class="btn" id="tconfirm" type="button">${t("tapConfirm")}</button></div><p class="muted" id="heard"></p>`;
    } else if (done) {
      const others = SCHEMES.filter((x) => x.id !== s.id && x.groups.some((g) => s.groups.includes(g)));
      result = `<p class="note">${t("eligibleNo")}</p>${others.length ? `<h2>${t("otherSchemes")}</h2>${others.map(schemeCard).join("")}` : ""}`;
    }
    return `<div class="card">${s.source ? `<p>${t("appliesIntro")}</p>` : ""}<p class="muted">${t("selfDeclared")}</p>${qs}
      ${readBtn(questions.join(" "))}</div>${result}`;
  }

  function bindElig(s) {
    $app.querySelectorAll("[data-q]").forEach((b) => (b.onclick = () => {
      (state.answers[answerKey(s)] ||= {})[b.dataset.q] = b.dataset.v === "1";
      delete state.confirmed[s.id];
      render();
    }));
    const confirm = () => { state.confirmed[s.id] = true; render(); };
    const tap = document.getElementById("tconfirm");
    if (tap) tap.onclick = confirm;
    const v = document.getElementById("vconfirm");
    if (v) v.onclick = () => {
      const u = speak(t("confirmPrompt"));
      const go = () => listen((txt) => {
        document.getElementById("heard").textContent = `${t("heard")}: "${txt}"`;
        if (/(^|\s)(haan|ha|han|हाँ|हां|हा|yes|yeah|सही)(\s|$)/i.test(txt.trim())) confirm();
      });
      if (u) u.onend = go; else go();
    };
  }

  function stepDocs(s) {
    const have = state.docs[s.id] || {};
    const names = docsOf(s), keys = docKeysOf(s);
    const items = keys.map((k, i) => `<label class="check"><input type="checkbox" data-doc="${k}" ${have[k] ? "checked" : ""}><span>${esc(names[i])}</span></label>`).join("");
    const ready = keys.filter((k) => have[k]).length;
    return `<div class="card"><p>${t("docsIntro")}</p>${items}
      <p class="muted">${ready} / ${keys.length} ${t("docsReady")}</p>${readBtn(names.join(", "))}</div>`;
  }
  function bindDocs(s) {
    $app.querySelectorAll("[data-doc]").forEach((c) => (c.onchange = () => {
      (state.docs[s.id] ||= {})[c.dataset.doc] = c.checked;
      save("ys_docs", state.docs);
      render();
    }));
  }

  function stepWhere(s) {
    if (s.source) return stepWhereImported(s);
    return `<div class="card"><h2>${t("whereTitle")}</h2><p>${esc(L(s.where))}</p>
        <h2>${t("whomTitle")}</h2><p>${esc(L(s.official))}</p>
        <p>${t("portal")}: <a href="${s.portal}" target="_blank" rel="noopener">${s.portal.replace(/^https?:\/\//, "")}</a></p>
        ${s.helpline ? `<p>${t("helpline")}: <a href="tel:${s.helpline}">${s.helpline}</a></p>` : ""}
        <h2>${t("timeTitle")}</h2><p>${fmt(t("daysLabel"), { n: s.days })}</p>
        ${s.myscheme ? `<p><a href="https://www.myscheme.gov.in/schemes/${s.myscheme}" target="_blank" rel="noopener">${t("sourceLink")}</a></p>` : ""}
        ${readBtn(`${L(s.where)} ${L(s.official)}`)}</div>
      <div class="card"><h2>${t("afterTitle")}</h2><ul>${t("after").map((x) => `<li>${x}</li>`).join("")}</ul></div>`;
  }

  function stepWhereImported(s) {
    const modes = s.process[lang] && s.process[lang].length ? s.process[lang] : s.process.en;
    const modeName = (m) => (/offline/i.test(m || "") ? t("offline") : /online/i.test(m || "") ? t("online") : m || "");
    const links = [...new Set([s.portal, ...s.links, ...s.references.map((r) => r.url)].filter(Boolean))];
    const host = (u) => { try { return new URL(u).hostname; } catch { return u; } };
    return `<div class="card"><h2>${t("howToApply")}</h2>
        ${modes.map((m) => `<h3>${esc(modeName(m.mode))}</h3><ol>${m.steps.map((x) => `<li>${esc(x)}</li>`).join("")}</ol>`).join("")}
        ${readBtn(modes.map((m) => m.steps.join(" ")).join(" "))}</div>
      <div class="card"><h2>${t("whomTitle")}</h2><p>${esc(fmt(t("officialGeneric"), { dept: L(s.dept) }))}</p>
        <h2>${t("timeTitle")}</h2><p>${t("noDays")}</p>
        ${links.length ? `<h2>${t("links")}</h2><ul>${links.map((u) => `<li><a href="${esc(u)}" target="_blank" rel="noopener">${esc(host(u))}</a></li>`).join("")}</ul>` : ""}
        <p><a href="${s.sourceUrl}" target="_blank" rel="noopener">${t("sourceLink")}</a></p></div>
      <div class="card"><h2>${t("afterTitle")}</h2><ul>${t("after").map((x) => `<li>${x}</li>`).join("")}</ul></div>`;
  }

  function script(s) {
    const p = load("ys_profile", true) || {};
    const name = p.name || "____", village = p.village || "____", panchayat = p.panchayat || "____";
    const docs = docsOf(s).slice(0, 6).join(", ");
    return lang === "hi"
      ? `नमस्ते सर / मैडम।\nमेरा नाम ${name} है। मैं ${village} गाँव, ${panchayat} पंचायत से हूँ।\nमुझे ${L(s.name)} के लिए आवेदन करना है।\nमेरे पास ये कागज़ हैं: ${docs}।\nकृपया बताइए फॉर्म कहाँ जमा करना है और काम कितने दिनों में होगा।\nफॉर्म जमा करने के बाद कृपया मुझे आवेदन संख्या के साथ रसीद दे दीजिए।\nधन्यवाद।`
      : `Namaste Sir / Madam.\nMy name is ${name}. I am from ${village} village, ${panchayat} panchayat.\nI want to apply for ${L(s.name)}.\nI have these documents: ${docs}.\nPlease tell me where to submit the form and in how many days the work will be done.\nAfter I submit, please give me a receipt with the application number.\nThank you.`;
  }

  function stepSay(s) {
    const sc = script(s);
    return `<div class="card"><p>${t("sayIntro")}</p><div class="letter">${esc(sc)}</div>
        <div class="row" style="margin-top:8px">${readBtn(sc)}</div></div>
      <div class="card"><p>${t("ifRefused")}</p><p class="letter">${t("refusedLine")}</p>${readBtn(t("refusedLine"))}</div>`;
  }

  // ---------- grievance ----------
  const FIELDS = ["name", "guardian", "village", "panchayat", "block", "district", "mobile"];

  function stepGrief(s) {
    const p = load("ys_profile", true) || {};
    const g = (load("ys_grief", true) || {})[s.id] || {};
    const levels = LADDER.filter((l) => l.id !== "central" || s.central);
    const input = (k, type = "text", val = p[k]) => `<label class="f">${t("f_" + k)}<input name="${k}" type="${type}" value="${esc(val || "")}"></label>`;
    return `<div class="card"><p>${t("griefIntro")}</p><p class="muted">${t("privacy")}</p>
      <form id="gform">
        <label class="f">${t("f_gender")}<select name="gender">
          <option value="f" ${p.gender !== "m" ? "selected" : ""}>${t("female")}</option>
          <option value="m" ${p.gender === "m" ? "selected" : ""}>${t("male")}</option></select></label>
        ${FIELDS.map((k) => input(k, k === "mobile" ? "tel" : "text")).join("")}
        ${input("appno", "text", g.appno)}${input("date", "date", g.date)}
        <label class="f">${t("f_level")}<select name="level">${levels.map((l) => `<option value="${l.id}" ${g.level === l.id ? "selected" : ""}>${esc(L(l))}</option>`).join("")}</select></label>
        ${input("email", "email", g.email)}
        <button class="btn primary block" type="submit">${t("makeLetter")}</button>
      </form></div>
      <div id="letterOut"></div>
      <div class="card"><h2>${t("ladderTitle")}</h2><ol>${levels.map((l) => `<li><strong>${esc(L(l))}</strong><br><span class="muted">${esc(L(l.tip))}</span></li>`).join("")}</ol></div>`;
  }

  function address(levelId, d) {
    const v = (x) => x || "____";
    const hi = lang === "hi";
    if (levelId === "block") return hi ? `प्रखंड ${v(d.block)}, ज़िला ${v(d.district)}` : `${v(d.block)} Block, ${v(d.district)} District`;
    if (levelId === "district") return hi ? `ज़िला ${v(d.district)}` : `${v(d.district)} District`;
    if (levelId === "central") return hi ? "भारत सरकार" : "Government of India";
    return hi ? "झारखंड सरकार, रांची" : "Government of Jharkhand, Ranchi";
  }

  function letter(s, d) {
    const level = LADDER.find((l) => l.id === d.level);
    const days = d.date ? Math.floor((Date.now() - new Date(d.date)) / 86400000) : null;
    const today = new Date().toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN");
    const applied = d.date ? new Date(d.date).toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN") : "____";
    const f = d.gender !== "m";
    const v = (x) => x || "____";
    if (lang === "hi") {
      const subject = `${L(s.name)} के आवेदन (संख्या ${v(d.appno)}) पर ${days ?? "__"} दिनों से कार्रवाई नहीं होने के संबंध में`;
      const body =
`सेवा में,
${L(level)},
${address(d.level, d)}

विषय: ${subject}।

महोदय / महोदया,
मैं ${v(d.name)}, ${f ? "पति / पिता" : "पिता"} ${v(d.guardian)}, ग्राम ${v(d.village)}, पंचायत ${v(d.panchayat)}, प्रखंड ${v(d.block)}, ज़िला ${v(d.district)} ${f ? "की निवासी" : "का निवासी"} हूँ।
मैंने दिनांक ${applied} को ${L(s.name)} के लिए आवेदन किया था (आवेदन संख्या: ${v(d.appno)})। आज ${days ?? "__"} दिन बीत गए हैं${s.days ? `, जबकि इस काम के लिए लगभग ${s.days} दिन का समय होता है` : ""}। अब तक न कोई कार्रवाई हुई है और न ही मुझे कोई सूचना मिली है।
मैं इस योजना की सभी शर्तें पूरी ${f ? "करती" : "करता"} हूँ और सभी ज़रूरी कागज़ जमा कर ${f ? "चुकी" : "चुका"} हूँ।
अतः आपसे निवेदन है कि मेरे आवेदन पर जल्द कार्रवाई की जाए। यदि कोई कमी है, तो कृपया मुझे लिखित में बताया जाए।

धन्यवाद।
${f ? "भवदीया" : "भवदीय"},
${v(d.name)}
मोबाइल: ${v(d.mobile)}
दिनांक: ${today}
संलग्न: आवेदन की रसीद की प्रति`;
      return { subject, body, days };
    }
    const subject = `No action for ${days ?? "__"} days on my ${L(s.name)} application (No. ${v(d.appno)})`;
    const body =
`To,
The ${L(level)},
${address(d.level, d)}

Subject: ${subject}

Respected Sir / Madam,
I, ${v(d.name)}, ${f ? "daughter / wife" : "son"} of ${v(d.guardian)}, resident of ${v(d.village)} village, ${v(d.panchayat)} panchayat, ${v(d.block)} block, ${v(d.district)} district, applied for ${L(s.name)} on ${applied} (Application No. ${v(d.appno)}).
It has now been ${days ?? "__"} days${s.days ? `, while this service normally takes about ${s.days} days` : ""}. I have not received any decision or information so far.
I meet all the conditions of the scheme and have submitted all required documents.
I request you to kindly take action on my application at the earliest. If anything is missing, please inform me in writing.

Thank you.
Yours faithfully,
${v(d.name)}
Mobile: ${v(d.mobile)}
Date: ${today}
Enclosed: Copy of application receipt`;
    return { subject, body, days };
  }

  function bindGrief(s) {
    const form = document.getElementById("gform");
    const out = document.getElementById("letterOut");
    const make = () => {
      const d = Object.fromEntries(new FormData(form));
      const profile = { gender: d.gender }; FIELDS.forEach((k) => (profile[k] = d[k]));
      save("ys_profile", profile);
      const all = load("ys_grief", true) || {};
      all[s.id] = { appno: d.appno, date: d.date, level: d.level, email: d.email };
      save("ys_grief", all);

      const { subject, body, days } = letter(s, d);
      let status = "";
      if (days !== null && !s.days) status = `<p class="ok">${fmt(t("sinceOnly"), { d: days })}</p>`;
      else if (days !== null) {
        status = days > s.days
          ? `<p class="note">${fmt(t("late"), { d: days, n: s.days, x: days - s.days })}</p>`
          : `<p class="ok">${fmt(t("notLate"), { d: days, n: s.days, x: s.days - days })}</p>`;
      }
      const mailto = `mailto:${encodeURIComponent(d.email || "")}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
      const wa = `https://wa.me/?text=${encodeURIComponent(body)}`;
      out.innerHTML = `${status}<div class="card"><p><strong>${t("subject")}:</strong> ${esc(subject)}</p>
        <div class="letter">${esc(body)}</div>
        <div class="row" style="margin-top:8px">
          <button class="btn" type="button" id="copyBtn">${t("copy")}</button>
          <a class="btn" href="${mailto}">${t("email")}</a>
          <a class="btn" href="${wa}" target="_blank" rel="noopener">${t("whatsapp")}</a>
          ${readBtn(body)}
        </div></div>`;
      document.getElementById("copyBtn").onclick = async (e) => {
        try { await navigator.clipboard.writeText(`${subject}\n\n${body}`); e.target.textContent = t("copied"); } catch {}
      };
      out.scrollIntoView({ behavior: "smooth" });
    };
    form.onsubmit = (e) => { e.preventDefault(); make(); };
  }

  // ---------- support ----------
  function upiLink() {
    return `upi://pay?pa=${encodeURIComponent(CFG.upiId)}&pn=${encodeURIComponent(CFG.payeeName)}&cu=INR&tn=${encodeURIComponent("Yojana Sahayak support")}`;
  }
  function viewSupport() {
    return `<a href="#/">${t("back")}</a><h1>🙏 ${t("supportTitle")}</h1>
      <div class="card"><p>${t("supportBody")}</p>
        <div class="qr" id="qr"><img src="${CFG.qrImage}" alt="UPI QR" id="qrImg"></div>
        <p class="muted" style="text-align:center">${esc(CFG.upiId)}</p>
        <a class="btn primary block" href="${upiLink()}">${t("payUpi")}</a>
        <button class="btn block" type="button" id="shareBtn">${t("share")}</button>
      </div>`;
  }
  function bindSupport() {
    const img = document.getElementById("qrImg");
    img.onerror = () => {
      const box = document.getElementById("qr");
      box.innerHTML = "";
      if (window.QRCode) new QRCode(box, { text: upiLink(), width: 240, height: 240 });
    };
    document.getElementById("shareBtn").onclick = () => {
      const text = `${t("shareText")} ${location.href.split("#")[0]}`;
      if (navigator.share) navigator.share({ text }).catch(() => {});
      else window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank");
    };
  }

  // ---------- router ----------
  function render() {
    if ("speechSynthesis" in window) speechSynthesis.cancel();
    applyStatic();
    const [, view, id, step] = (location.hash || "#/").split("/");
    document.querySelectorAll("[data-nav]").forEach((a) => a.toggleAttribute("aria-current", a.dataset.nav === (view === "about" ? "about" : "home")));
    document.querySelectorAll("[data-nav][aria-current]").forEach((a) => a.setAttribute("aria-current", "page"));
    if (view === "group") $app.innerHTML = viewGroup(id);
    else if (view === "all") $app.innerHTML = viewAll();
    else if (view === "scheme") {
      const s = SCHEMES.find((x) => x.id === id);
      const n = Number(step) || 0;
      $app.innerHTML = viewScheme(id, n);
      if (s) [null, bindElig, bindDocs, null, null, bindGrief][n]?.(s);
      $app.querySelectorAll("[data-step]").forEach((b) => (b.onclick = () => (location.hash = `#/scheme/${id}/${b.dataset.step}`)));
    } else if (view === "support") { $app.innerHTML = viewSupport(); bindSupport(); }
    else if (view === "about") $app.innerHTML = viewAbout();
    else { $app.innerHTML = viewHome(); bindHome(); }
    $app.querySelectorAll("[data-say]").forEach((b) => (b.onclick = () => {
      if (speechSynthesis.speaking) { speechSynthesis.cancel(); b.textContent = t("readAloud"); return; }
      const u = speak(b.dataset.say);
      b.textContent = t("stop");
      if (u) u.onend = () => (b.textContent = t("readAloud"));
    }));
  }

  document.getElementById("langBtn").onclick = () => { lang = lang === "hi" ? "en" : "hi"; save("ys_lang", lang); render(); };
  window.addEventListener("hashchange", () => { render(); window.scrollTo(0, 0); });
  render();
})();
