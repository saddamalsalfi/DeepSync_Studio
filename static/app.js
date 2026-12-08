(() => {
  const I18N = {
    ar: {
      pageTitle: "DeepSync Studio | نظام توليد فيديو ناطق بالذكاء الاصطناعي",
      brandName: "DeepSync Studio",
      brandTag: "استوديو الفيديو الناطق المحلي",
      localBadge: "معالجة محلية 100%",
      heroBadge: "معالجة محلية بالكامل • حماية الخصوصية",
      heroTitle: "نظام توليد فيديو ناطق من صورة وعينة صوتية",
      heroSubtitle:
        "حوّل صورة شخصية وعينة صوتية قصيرة إلى مقطع فيديو ناطق بالعربية أو الإنجليزية مع مزامنة دقيقة لحركة الشفاه.",
      privacyTitle: "تنبيه الخصوصية والمعالجة:",
      privacyBody:
        "تتم جميع خطوات تحليل الوجه واستنساخ الصوت ومزامنة الشفاه محليًا على هذا الجهاز دون إرسال الصور أو التسجيلات إلى أي خادم خارجي. تُحفظ الصورة والعينة مؤقتًا خلال جلستك فقط لتسهيل إعادة التوليد، وتُحذف ملفات المعالجة المؤقتة تلقائيًا عند إنهاء الجلسة.",
      stepper1: "الصورة",
      stepper2: "الصوت",
      stepper3: "النص",
      stepper4: "التوليد",
      step1Title: "اختر الصورة",
      step1Desc: "اختر صورة وجه أمامي واضح لشخص واحد من معرض جهازك.",
      pickImageBtn: "اختر صورة من الجهاز",
      imageDropHint: "أو اسحب الصورة وأفلتها هنا (JPG, PNG, WebP)",
      framingLabel: "ملاءمة وتأطير الصورة للفيديو:",
      framingSmartPortrait: "بورتريه احترافي (4:5) — موصى به",
      framingSquare: "مربع متوازن (1:1)",
      framingVertical: "عمودي للجوال (9:16)",
      framingLandscape: "أفقي سينمائي (16:9)",
      framingOriginal: "أبعاد الصورة الأصلية",
      replaceImageBtn: "تغيير الصورة",
      step2Title: "أضف عينة الصوت",
      step2Desc: "ارفع تسجيلًا صوتيًا مرجعيًا أو سجّل مباشرة من الميكروفون لاستخلاص خصائص صوت المتحدث.",
      audioNoteTitle: "المدة المناسبة للنموذج:",
      audioNoteBody:
        "يُنصح بعينة واضحة مدتها <strong>6 إلى 15 ثانية</strong> (الحد الأدنى 2.5 ثانية؛ يستخدم نموذج Chatterbox أول 6–10 ثوانٍ لاستخلاص بصمة الصوت).",
      pickAudioBtn: "رفع تسجيل صوتي",
      recordBtn: "تسجيل من الميكروفون",
      stopRecordBtn: "إيقاف التسجيل",
      replaceAudioBtn: "استبدال العينة",
      sampleLangLabel: "لغة العينة المرجعية (اختياري لتحسين التبديل بين اللغات):",
      sampleLangAuto: "تحديد تلقائي",
      sampleLangAr: "العربية",
      sampleLangEn: "الإنجليزية",
      step3Title: "اكتب النص",
      step3Desc: "اكتب الجملة المطلوبة بالعربية أو الإنجليزية، وسيتم اكتشاف اللغة وتعديل اتجاه الكتابة تلقائيًا.",
      scriptPlaceholder: "مثال: مرحبًا بكم، نبدأ اليوم تجربة جديدة.",
      quickSamplesLabel: "أمثلة سريعة:",
      sampleArBtn: "نص عربي",
      sampleEnBtn: "نص إنجليزي",
      additionalLangsSummaryPrefix: "عرض اللغات الإضافية المدعومة فعليًا في نموذج الصوت (",
      additionalLangsSummarySuffix: " لغة)",
      additionalLangsNoteBefore:
        "يدعم هذا الإصدار الأول <strong>العربية</strong> و<strong>الإنجليزية</strong> في التوليد، بينما يدعم نموذج الصوت الأساسي (",
      additionalLangsNoteAfter: ") اللغات الإضافية التالية:",
      step4Title: "أنشئ الفيديو",
      step4Desc: "راجع الموافقة ثم اضغط على «إنشاء الفيديو» لتوليد الصوت ومزامنة الشفاه وتصدير MP4.",
      motionTitle: "حركة حيوية طبيعية مع الكلام",
      motionHint:
        " — إضافة رمش عين طبيعي وإيماءات رأس خفيفة متناغمة مع نبرة الصوت (قم بإلغائه لثبات الرأس والخلفية تمامًا).",
      consentText:
        "أؤكد امتلاكي الإذن لاستخدام <strong>الصورة والعينة الصوتية معًا</strong>، وأعلم أن الفيديو الناتج سيحمل وسمًا مرئيًا صغيرًا يوضّح أنه مولّد بالذكاء الاصطناعي.",
      generateBtn: "إنشاء الفيديو",
      regenerateBtn: "إعادة التوليد بالنص الجديد",
      endSessionBtn: "إنهاء الجلسة وحذف الملفات المؤقتة",
      resultTitle: "الفيديو الناتج",
      downloadBtn: "تنزيل بصيغة MP4",
      editRegenBtn: "تعديل النص وإعادة التوليد",
      // Dynamic strings
      chipWaitImage: "بانتظار الصورة",
      chipCheckingImage: "جارٍ فحص الوجه وتأطير الصورة...",
      chipImageOk: "تم الفحص والتأطير",
      chipImageBad: "صورة غير صالحة",
      chipImageErr: "خطأ في الصورة",
      chipReframing: "جارٍ إعادة التأطير...",
      chipReframed: "تم تحديث التأطير",
      chipReframeErr: "تعذّر التأطير",
      chipWaitAudio: "بانتظار الصوت",
      chipCheckingAudio: "جارٍ فحص جودة الصوت...",
      chipAudioReady: (sec) => `جاهز (${sec} ث)`,
      chipAudioBad: "عينة غير صالحة",
      chipAudioErr: "خطأ في الصوت",
      chipVideoPending: "بانتظار استكمال الخطوات",
      chipVideoReady: "جاهز للتوليد",
      chipVideoRunning: "جارٍ التوليد...",
      chipVideoDone: "اكتمل الفيديو",
      chipVideoFail: "فشل التوليد",
      chipVideoConnLost: "انقطع الاتصال",
      chipVideoStartErr: "تعذّر البدء",
      langArChip: "اللغة: العربية",
      langEnChip: "اللغة: الإنجليزية",
      detectAuto: "تم الاكتشاف تلقائيًا",
      detectManual: "اختيار يدوي من المستخدم",
      charCount: (n) => `${n} / 800 حرف`,
      imageDimsMeta: (w, h) => `الأبعاد الجاهزة للفيديو: ${w} × ${h} بكسل`,
      checkingImageMsg: "جارٍ تحليل الوجه والفم وتأطير الصورة باحترافية...",
      checkingAudioMsg: "جارٍ تحليل العينة الصوتية وفحص مستوى الصوت والضوضاء...",
      micUnsupported: "المتصفح الحالي لا يدعم التسجيل المباشر من الميكروفون.",
      micDenied: "تعذّر الوصول إلى الميكروفون. تأكد من منح الإذن في المتصفح.",
      genStarting: "جارٍ إرسال الطلب وتجهيز النموذج...",
      genSuccess: "تم إنشاء الفيديو بنجاح مع مزامنة الشفاه وإضافة الوسم المرئي.",
      sessionCleaned: "تم إنهاء الجلسة وحذف جميع الملفات المؤقتة بنجاح.",
      resultMetaText: (sec, lang) => `المدة: ${sec} ثانية • اللغة: ${lang === "ar" ? "العربية" : "الإنجليزية"}`,
      hwInfo: (model, device) =>
        `نموذج الصوت: ${model} • وضع التشغيل: ${device === "cuda" ? "بطاقة رسومية CUDA" : "المعالج المركزي CPU (توافق كامل)"}`,
      hwFallback: "وضع التشغيل المحلي نشط.",
    },
    en: {
      pageTitle: "DeepSync Studio | AI Talking Video Generator",
      brandName: "DeepSync Studio",
      brandTag: "Local Talking-Head AI Studio",
      localBadge: "100% Local Processing",
      heroBadge: "Fully Local Processing • Privacy First",
      heroTitle: "Talking Video Generator from Portrait & Voice Sample",
      heroSubtitle:
        "Transform a portrait photo and a short voice sample into a natural talking video in Arabic or English with accurate lip synchronization.",
      privacyTitle: "Privacy & Local Processing:",
      privacyBody:
        "All face analysis, voice cloning, and lip-sync steps run locally on this machine without sending your photos or recordings to any external server. Your portrait and voice sample are kept only during your active session for quick regeneration and are automatically deleted when the session ends.",
      stepper1: "Portrait",
      stepper2: "Voice",
      stepper3: "Script",
      stepper4: "Generate",
      step1Title: "Choose Portrait",
      step1Desc: "Select a clear front-facing photo of one person from your device.",
      pickImageBtn: "Choose Photo",
      imageDropHint: "Or drag and drop an image here (JPG, PNG, WebP)",
      framingLabel: "Video aspect ratio & framing:",
      framingSmartPortrait: "Studio Portrait (4:5) — Recommended",
      framingSquare: "Balanced Square (1:1)",
      framingVertical: "Mobile Vertical (9:16)",
      framingLandscape: "Cinematic Landscape (16:9)",
      framingOriginal: "Original Image Dimensions",
      replaceImageBtn: "Change Photo",
      step2Title: "Add Voice Sample",
      step2Desc: "Upload a reference audio clip or record directly from your microphone to capture speaker voice traits.",
      audioNoteTitle: "Recommended Duration:",
      audioNoteBody:
        "A clear sample of <strong>6 to 15 seconds</strong> is recommended (minimum 2.5s; Chatterbox uses the first 6–10 seconds to extract voice identity).",
      pickAudioBtn: "Upload Audio",
      recordBtn: "Record Microphone",
      stopRecordBtn: "Stop Recording",
      replaceAudioBtn: "Replace Sample",
      sampleLangLabel: "Reference sample language (optional, improves cross-lingual cloning):",
      sampleLangAuto: "Auto-detect",
      sampleLangAr: "Arabic",
      sampleLangEn: "English",
      step3Title: "Write Script",
      step3Desc: "Type your script in Arabic or English; language and text direction are detected automatically.",
      scriptPlaceholder: "Example: Welcome everyone. Today we begin a new experiment.",
      quickSamplesLabel: "Quick samples:",
      sampleArBtn: "Arabic text",
      sampleEnBtn: "English text",
      additionalLangsSummaryPrefix: "View additional languages supported by the voice model (",
      additionalLangsSummarySuffix: " languages)",
      additionalLangsNoteBefore:
        "This release enables <strong>Arabic</strong> and <strong>English</strong> generation, while the underlying voice model (",
      additionalLangsNoteAfter: ") also supports these languages:",
      step4Title: "Generate Video",
      step4Desc: "Confirm consent and click \"Generate Video\" to synthesize speech, sync lips, and export MP4.",
      motionTitle: "Natural speech motion",
      motionHint:
        " — adds subtle eye blinks and gentle head movements synced to speech tone (uncheck for a completely static head and background).",
      consentText:
        "I confirm I have permission to use both the <strong>portrait and voice sample</strong>, and I understand the output video will include a small AI-generated watermark.",
      generateBtn: "Generate Video",
      regenerateBtn: "Regenerate with New Text",
      endSessionBtn: "End Session & Delete Temp Files",
      resultTitle: "Generated Video",
      downloadBtn: "Download MP4",
      editRegenBtn: "Edit Text & Regenerate",
      // Dynamic strings
      chipWaitImage: "Waiting for photo",
      chipCheckingImage: "Validating face & framing...",
      chipImageOk: "Validated & Framed",
      chipImageBad: "Invalid Photo",
      chipImageErr: "Image Error",
      chipReframing: "Reframing...",
      chipReframed: "Framing Updated",
      chipReframeErr: "Reframe Failed",
      chipWaitAudio: "Waiting for audio",
      chipCheckingAudio: "Analyzing audio quality...",
      chipAudioReady: (sec) => `Ready (${sec}s)`,
      chipAudioBad: "Invalid Sample",
      chipAudioErr: "Audio Error",
      chipVideoPending: "Complete steps above",
      chipVideoReady: "Ready to Generate",
      chipVideoRunning: "Generating...",
      chipVideoDone: "Video Ready",
      chipVideoFail: "Generation Failed",
      chipVideoConnLost: "Connection Lost",
      chipVideoStartErr: "Start Failed",
      langArChip: "Language: Arabic",
      langEnChip: "Language: English",
      detectAuto: "Auto-detected",
      detectManual: "Manually selected",
      charCount: (n) => `${n} / 800 chars`,
      imageDimsMeta: (w, h) => `Ready for video: ${w} × ${h} px`,
      checkingImageMsg: "Analyzing face & mouth landmarks and applying studio framing...",
      checkingAudioMsg: "Analyzing voice sample, volume level, and background noise...",
      micUnsupported: "Your current browser does not support direct microphone recording.",
      micDenied: "Could not access microphone. Please grant permission in your browser.",
      genStarting: "Submitting request and preparing models...",
      genSuccess: "Video generated successfully with lip synchronization and AI watermark.",
      sessionCleaned: "Session ended and all temporary files have been deleted.",
      resultMetaText: (sec, lang) => `Duration: ${sec}s • Language: ${lang === "ar" ? "Arabic" : "English"}`,
      hwInfo: (model, device) =>
        `Voice Model: ${model} • Compute: ${device === "cuda" ? "CUDA GPU" : "CPU (Full Compatibility)"}`,
      hwFallback: "Local processing mode active.",
    },
  };

  const HTML_I18N_KEYS = new Set(["audioNoteBody", "additionalLangsNoteBefore", "consentText"]);

  const state = {
    uiLang: localStorage.getItem("talkface_ui_lang") === "en" ? "en" : "ar",
    sessionId: null,
    imageValid: false,
    imageWidth: null,
    imageHeight: null,
    audioValid: false,
    audioDurationSec: null,
    selectedLang: "ar",
    manualLangOverride: false,
    isRecording: false,
    mediaRecorder: null,
    recordedChunks: [],
    recordStartMs: 0,
    recordTimerId: null,
    isGenerating: false,
    hasCompletedVideo: false,
    lastJobMeta: null,
    pollTimerId: null,
    capabilities: null,
  };

  // Elements
  const uiLangArBtn = document.getElementById("ui-lang-ar");
  const uiLangEnBtn = document.getElementById("ui-lang-en");

  const stepper1 = document.getElementById("stepper-1");
  const stepper2 = document.getElementById("stepper-2");
  const stepper3 = document.getElementById("stepper-3");
  const stepper4 = document.getElementById("stepper-4");

  const imageInput = document.getElementById("image-input");
  const pickImageBtn = document.getElementById("pick-image-btn");
  const replaceImageBtn = document.getElementById("replace-image-btn");
  const imageDropZone = document.getElementById("image-drop-zone");
  const imagePreviewWrap = document.getElementById("image-preview-wrap");
  const imagePreviewImg = document.getElementById("image-preview-img");
  const imagePreviewMeta = document.getElementById("image-preview-meta");
  const framingModeSelect = document.getElementById("framing-mode-select");
  const imageStatusChip = document.getElementById("image-status-chip");
  const imageFeedback = document.getElementById("image-feedback");

  const audioInput = document.getElementById("audio-input");
  const pickAudioBtn = document.getElementById("pick-audio-btn");
  const replaceAudioBtn = document.getElementById("replace-audio-btn");
  const recordBtn = document.getElementById("record-btn");
  const recordBtnLabel = document.getElementById("record-btn-label");
  const recordTimer = document.getElementById("record-timer");
  const audioPlayerWrap = document.getElementById("audio-player-wrap");
  const audioPlayer = document.getElementById("audio-preview-player");
  const audioStatusChip = document.getElementById("audio-status-chip");
  const audioFeedback = document.getElementById("audio-feedback");
  const sampleLangSelect = document.getElementById("sample-lang-select");

  const scriptInput = document.getElementById("script-input");
  const langBtnAr = document.getElementById("lang-btn-ar");
  const langBtnEn = document.getElementById("lang-btn-en");
  const langStatusChip = document.getElementById("lang-status-chip");
  const detectModeBadge = document.getElementById("detect-mode-badge");
  const charCounter = document.getElementById("char-counter");
  const sampleArBtn = document.getElementById("sample-ar-btn");
  const sampleEnBtn = document.getElementById("sample-en-btn");
  const totalLangsCount = document.getElementById("total-langs-count");
  const ttsModelName = document.getElementById("tts-model-name");
  const additionalLangsGrid = document.getElementById("additional-langs-grid");

  const naturalMotionCheckbox = document.getElementById("natural-motion-checkbox");
  const consentCheckbox = document.getElementById("consent-checkbox");
  const generateBtn = document.getElementById("generate-btn");
  const endSessionBtn = document.getElementById("end-session-btn");
  const videoStatusChip = document.getElementById("video-status-chip");
  const progressWrap = document.getElementById("progress-wrap");
  const progressStage = document.getElementById("progress-stage");
  const progressPercent = document.getElementById("progress-percent");
  const progressFill = document.getElementById("progress-fill");
  const generateFeedback = document.getElementById("generate-feedback");
  const videoResultWrap = document.getElementById("video-result-wrap");
  const resultVideo = document.getElementById("result-video");
  const resultMeta = document.getElementById("result-meta");
  const downloadMp4Btn = document.getElementById("download-mp4-btn");
  const editTextRegenBtn = document.getElementById("edit-text-regen-btn");
  const runtimeHwInfo = document.getElementById("runtime-hw-info");

  function t(key, ...args) {
    const dict = I18N[state.uiLang] || I18N.ar;
    const val = dict[key];
    return typeof val === "function" ? val(...args) : val;
  }

  function translateBackendText(msg) {
    if (!msg || state.uiLang === "ar") return msg;
    const exactMap = {
      "في انتظار بدء المعالجة...": "Waiting to start processing...",
      "جارٍ تجهيز النص وتحليل اللغة...": "Preparing script and analyzing language...",
      "جارٍ تجهيز نموذج الصوت...": "Loading voice cloning model...",
      "جارٍ توليد الصوت بخصائص صوت المتحدث...": "Synthesizing speech with speaker voice...",
      "اكتمل توليد الصوت، جارٍ تجهيز مزامنة الشفاه...": "Speech ready, preparing lip-sync model...",
      "جارٍ مزامنة الشفاه وتحريك الملامح...": "Synchronizing lips and facial motion...",
      "اكتمل إنشاء الفيديو بنجاح.": "Video generation completed successfully.",
      "تعذّر إكمال توليد الفيديو.": "Could not complete video generation.",
      "بيانات الجلسة غير مكتملة.": "Session data is incomplete.",
      "النص المطلوب فارغ بعد المعالجة.": "Script text is empty after normalization.",
    };
    if (exactMap[msg]) return exactMap[msg];
    if (msg.includes("صورة صالحة") || msg.includes("تم فحص الصورة")) {
      return "Portrait validated and framed for video generation.";
    }
    if (msg.includes("العينة الصوتية صالحة") || msg.includes("تم قبول العينة")) {
      return "Voice sample validated and ready for cloning.";
    }
    return msg;
  }

  function setFeedback(el, type, message, warnings = []) {
    el.className = "feedback-box";
    if (!message) {
      el.classList.add("hidden");
      el.innerHTML = "";
      return;
    }
    el.classList.add(type === "ok" ? "feedback-ok" : type === "warn" ? "feedback-warn" : "feedback-err");
    let html = `<div>${escapeHtml(translateBackendText(message))}</div>`;
    if (warnings && warnings.length > 0) {
      html += `<ul style="margin:6px 0 0;padding-inline-start:18px;">${warnings
        .map((w) => `<li>${escapeHtml(w)}</li>`)
        .join("")}</ul>`;
    }
    el.innerHTML = html;
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function setChip(el, style, text) {
    el.className = `status-chip ${style}`;
    el.textContent = text;
  }

  function updateStepper() {
    const hasText = scriptInput.value.trim().length > 0;

    stepper1.className = `stepper-item ${state.imageValid ? "done" : "active"}`;
    stepper2.className = `stepper-item ${state.audioValid ? "done" : state.imageValid ? "active" : ""}`;
    stepper3.className = `stepper-item ${hasText ? "done" : state.imageValid && state.audioValid ? "active" : ""}`;
    stepper4.className = `stepper-item ${
      state.hasCompletedVideo
        ? "done"
        : state.imageValid && state.audioValid && hasText && consentCheckbox.checked
          ? "active"
          : ""
    }`;
  }

  function refreshGenerateButtonState() {
    const hasText = scriptInput.value.trim().length > 0;
    const ready =
      Boolean(state.sessionId) &&
      state.imageValid &&
      state.audioValid &&
      hasText &&
      consentCheckbox.checked &&
      !state.isGenerating;
    generateBtn.disabled = !ready;

    if (!state.isGenerating) {
      generateBtn.textContent = state.hasCompletedVideo ? t("regenerateBtn") : t("generateBtn");
      if (!state.hasCompletedVideo) {
        if (ready) {
          setChip(videoStatusChip, "status-neutral", t("chipVideoReady"));
        } else {
          setChip(videoStatusChip, "status-pending", t("chipVideoPending"));
        }
      } else {
        setChip(videoStatusChip, "status-ok", t("chipVideoDone"));
      }
    }
    updateStepper();
  }

  function renderCapabilities() {
    const cap = state.capabilities;
    if (!cap) {
      runtimeHwInfo.textContent = t("hwFallback");
      return;
    }
    totalLangsCount.textContent = cap.total_supported_languages;
    ttsModelName.textContent = cap.model_name;
    additionalLangsGrid.innerHTML = (cap.additional_languages || [])
      .map((l) => {
        const label = state.uiLang === "en" ? l.name_en || l.name_ar || l.code : l.name_ar || l.code;
        return `<span class="model-lang-tag">${escapeHtml(label)} (${escapeHtml(l.code)})</span>`;
      })
      .join("");
    runtimeHwInfo.textContent = t("hwInfo", cap.model_name, cap.device);
  }

  function applyUiLanguage(lang) {
    state.uiLang = lang === "en" ? "en" : "ar";
    localStorage.setItem("talkface_ui_lang", state.uiLang);

    document.documentElement.lang = state.uiLang;
    document.documentElement.dir = state.uiLang === "ar" ? "rtl" : "ltr";
    document.title = t("pageTitle");

    uiLangArBtn.classList.toggle("active", state.uiLang === "ar");
    uiLangEnBtn.classList.toggle("active", state.uiLang === "en");

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      const text = t(key);
      if (typeof text !== "string") return;
      if (HTML_I18N_KEYS.has(key)) {
        el.innerHTML = text;
      } else {
        el.textContent = text;
      }
    });

    scriptInput.placeholder = t("scriptPlaceholder");
    charCounter.textContent = t("charCount", scriptInput.value.length);

    if (recordBtnLabel) {
      recordBtnLabel.textContent = state.isRecording ? t("stopRecordBtn") : t("recordBtn");
    }

    if (!state.imageValid && imageStatusChip.classList.contains("status-pending")) {
      setChip(imageStatusChip, "status-pending", t("chipWaitImage"));
    } else if (state.imageValid) {
      setChip(
        imageStatusChip,
        imageStatusChip.classList.contains("status-warn") ? "status-warn" : "status-ok",
        t("chipImageOk")
      );
      if (state.imageWidth && state.imageHeight) {
        imagePreviewMeta.textContent = t("imageDimsMeta", state.imageWidth, state.imageHeight);
      }
    }

    if (!state.audioValid && audioStatusChip.classList.contains("status-pending")) {
      setChip(audioStatusChip, "status-pending", t("chipWaitAudio"));
    } else if (state.audioValid && state.audioDurationSec != null) {
      setChip(
        audioStatusChip,
        audioStatusChip.classList.contains("status-warn") ? "status-warn" : "status-ok",
        t("chipAudioReady", state.audioDurationSec)
      );
    }

    applyLanguageUI(state.selectedLang, state.manualLangOverride);
    renderCapabilities();

    if (state.lastJobMeta) {
      resultMeta.textContent = t("resultMetaText", state.lastJobMeta.duration_sec, state.lastJobMeta.language);
    }

    refreshGenerateButtonState();
  }

  uiLangArBtn.addEventListener("click", () => applyUiLanguage("ar"));
  uiLangEnBtn.addEventListener("click", () => applyUiLanguage("en"));

  async function initSession() {
    const res = await fetch("/api/session", { method: "POST" });
    if (!res.ok) throw new Error("تعذّر إنشاء الجلسة.");
    const data = await res.json();
    state.sessionId = data.session_id;
  }

  async function loadCapabilities() {
    try {
      const res = await fetch("/api/capabilities");
      if (!res.ok) return;
      state.capabilities = await res.json();
      renderCapabilities();
    } catch {
      runtimeHwInfo.textContent = t("hwFallback");
    }
  }

  // --- Step 1: Image Selection, Face/Mouth Validation & Studio Framing ---
  function showFramedPreview(previewUrl, data, fallbackFile = null) {
    if (previewUrl) {
      imagePreviewImg.src = previewUrl;
      state.imageWidth = data.image_width;
      state.imageHeight = data.image_height;
      imagePreviewMeta.textContent = t("imageDimsMeta", data.image_width, data.image_height);
    } else if (fallbackFile) {
      const localUrl = URL.createObjectURL(fallbackFile);
      imagePreviewImg.onload = () => URL.revokeObjectURL(localUrl);
      imagePreviewImg.src = localUrl;
      state.imageWidth = null;
      state.imageHeight = null;
      imagePreviewMeta.textContent = "";
    }
    imagePreviewWrap.classList.remove("hidden");
  }

  async function handleImageFile(file) {
    if (!file) return;
    if (!state.sessionId) await initSession();

    setChip(imageStatusChip, "status-neutral", t("chipCheckingImage"));
    setFeedback(imageFeedback, "ok", t("checkingImageMsg"));

    const form = new FormData();
    form.append("file", file);
    form.append("framing_mode", framingModeSelect.value || "smart_portrait");

    try {
      const res = await fetch(`/api/session/${state.sessionId}/image`, {
        method: "POST",
        body: form,
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "تعذّر فحص الصورة.");
      }

      state.imageValid = Boolean(data.valid);
      if (data.valid) {
        showFramedPreview(data.preview_url, data, file);
        const hasWarnings = data.warnings_ar && data.warnings_ar.length > 0;
        setChip(imageStatusChip, hasWarnings ? "status-warn" : "status-ok", t("chipImageOk"));
        setFeedback(imageFeedback, hasWarnings ? "warn" : "ok", data.message_ar, data.warnings_ar);
      } else {
        showFramedPreview(null, data, file);
        setChip(imageStatusChip, "status-err", t("chipImageBad"));
        setFeedback(imageFeedback, "err", data.message_ar);
      }
    } catch (err) {
      state.imageValid = false;
      setChip(imageStatusChip, "status-err", t("chipImageErr"));
      setFeedback(imageFeedback, "err", err.message || "تعذّر قراءة الصورة.");
    } finally {
      refreshGenerateButtonState();
    }
  }

  async function handleReframeChange() {
    if (!state.sessionId || !state.imageValid) return;
    setChip(imageStatusChip, "status-neutral", t("chipReframing"));
    try {
      const res = await fetch(`/api/session/${state.sessionId}/reframe`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ framing_mode: framingModeSelect.value || "smart_portrait" }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "تعذّر تغيير تأطير الصورة.");
      }
      showFramedPreview(data.preview_url, data);
      const hasWarnings = data.warnings_ar && data.warnings_ar.length > 0;
      setChip(imageStatusChip, hasWarnings ? "status-warn" : "status-ok", t("chipReframed"));
      setFeedback(imageFeedback, hasWarnings ? "warn" : "ok", data.message_ar, data.warnings_ar);
    } catch (err) {
      setChip(imageStatusChip, "status-err", t("chipReframeErr"));
      setFeedback(imageFeedback, "err", err.message || "تعذّر إعادة تأطير الصورة.");
    }
  }

  framingModeSelect.addEventListener("change", handleReframeChange);

  pickImageBtn.addEventListener("click", () => imageInput.click());
  replaceImageBtn.addEventListener("click", () => imageInput.click());
  imageInput.addEventListener("change", () => {
    if (imageInput.files && imageInput.files[0]) {
      handleImageFile(imageInput.files[0]);
    }
  });

  imageDropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    imageDropZone.classList.add("drag-over");
  });
  imageDropZone.addEventListener("dragleave", () => imageDropZone.classList.remove("drag-over"));
  imageDropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    imageDropZone.classList.remove("drag-over");
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleImageFile(e.dataTransfer.files[0]);
    }
  });

  // --- Step 2: Audio Upload & Microphone Recording ---
  async function handleAudioFile(fileOrBlob, filename = "recording.webm") {
    if (!fileOrBlob) return;
    if (!state.sessionId) await initSession();

    setChip(audioStatusChip, "status-neutral", t("chipCheckingAudio"));
    setFeedback(audioFeedback, "ok", t("checkingAudioMsg"));

    const form = new FormData();
    form.append("file", fileOrBlob, filename);

    try {
      const res = await fetch(`/api/session/${state.sessionId}/audio`, {
        method: "POST",
        body: form,
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "تعذّر قراءة الصوت.");
      }

      state.audioValid = Boolean(data.valid);
      if (data.valid) {
        state.audioDurationSec = data.duration_sec;
        audioPlayer.src = `/api/session/${state.sessionId}/audio-preview?t=${Date.now()}`;
        audioPlayerWrap.classList.remove("hidden");
        const isWarn = data.quality_level === "warning";
        setChip(
          audioStatusChip,
          isWarn ? "status-warn" : "status-ok",
          t("chipAudioReady", data.duration_sec)
        );
        setFeedback(audioFeedback, isWarn ? "warn" : "ok", data.message_ar, data.warnings_ar);
      } else {
        state.audioDurationSec = null;
        audioPlayerWrap.classList.add("hidden");
        audioPlayer.removeAttribute("src");
        setChip(audioStatusChip, "status-err", t("chipAudioBad"));
        setFeedback(audioFeedback, "err", data.message_ar);
      }
    } catch (err) {
      state.audioValid = false;
      state.audioDurationSec = null;
      setChip(audioStatusChip, "status-err", t("chipAudioErr"));
      setFeedback(audioFeedback, "err", err.message || "تعذّر تحليل التسجيل الصوتي.");
    } finally {
      refreshGenerateButtonState();
    }
  }

  pickAudioBtn.addEventListener("click", () => audioInput.click());
  replaceAudioBtn.addEventListener("click", () => audioInput.click());
  audioInput.addEventListener("change", () => {
    if (audioInput.files && audioInput.files[0]) {
      handleAudioFile(audioInput.files[0], audioInput.files[0].name);
    }
  });

  function updateRecordTimer() {
    const sec = Math.floor((Date.now() - state.recordStartMs) / 1000);
    const m = String(Math.floor(sec / 60)).padStart(2, "0");
    const s = String(sec % 60).padStart(2, "0");
    recordTimer.textContent = `${m}:${s}`;
  }

  async function toggleMicRecording() {
    if (state.isRecording && state.mediaRecorder) {
      state.mediaRecorder.stop();
      return;
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setFeedback(audioFeedback, "err", t("micUnsupported"));
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      state.recordedChunks = [];
      const recorder = new MediaRecorder(stream);
      state.mediaRecorder = recorder;

      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) state.recordedChunks.push(ev.data);
      };

      recorder.onstop = () => {
        clearInterval(state.recordTimerId);
        stream.getTracks().forEach((t) => t.stop());
        state.isRecording = false;
        recordBtn.classList.remove("recording");
        recordBtnLabel.textContent = t("recordBtn");
        recordTimer.classList.add("hidden");

        const blob = new Blob(state.recordedChunks, { type: recorder.mimeType || "audio/webm" });
        handleAudioFile(blob, "mic_recording.webm");
      };

      recorder.start();
      state.isRecording = true;
      state.recordStartMs = Date.now();
      recordBtn.classList.add("recording");
      recordBtnLabel.textContent = t("stopRecordBtn");
      recordTimer.classList.remove("hidden");
      updateRecordTimer();
      state.recordTimerId = setInterval(updateRecordTimer, 500);
    } catch (err) {
      setFeedback(audioFeedback, "err", t("micDenied"));
    }
  }

  recordBtn.addEventListener("click", toggleMicRecording);

  // --- Step 3: Text Input & Language Auto-Detection ---
  function applyLanguageUI(lang, isManual) {
    state.selectedLang = lang;
    state.manualLangOverride = isManual;

    langBtnAr.classList.toggle("active", lang === "ar");
    langBtnEn.classList.toggle("active", lang === "en");

    scriptInput.dir = lang === "ar" ? "rtl" : "ltr";
    setChip(langStatusChip, "status-neutral", lang === "ar" ? t("langArChip") : t("langEnChip"));
    detectModeBadge.textContent = isManual ? t("detectManual") : t("detectAuto");
  }

  function detectTextLangLocal(text) {
    const arMatches = text.match(/[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]/g) || [];
    const enMatches = text.match(/[A-Za-z]/g) || [];
    if (arMatches.length === 0 && enMatches.length === 0) return null;
    return arMatches.length >= enMatches.length ? "ar" : "en";
  }

  scriptInput.addEventListener("input", () => {
    const txt = scriptInput.value;
    charCounter.textContent = t("charCount", txt.length);

    if (!txt.trim()) {
      state.manualLangOverride = false;
    }

    if (!state.manualLangOverride) {
      const detected = detectTextLangLocal(txt);
      if (detected) {
        applyLanguageUI(detected, false);
      }
    }
    refreshGenerateButtonState();
  });

  langBtnAr.addEventListener("click", () => applyLanguageUI("ar", true));
  langBtnEn.addEventListener("click", () => applyLanguageUI("en", true));

  sampleArBtn.addEventListener("click", () => {
    state.manualLangOverride = false;
    scriptInput.value = "مرحبًا بكم، نبدأ اليوم تجربة جديدة.";
    scriptInput.dispatchEvent(new Event("input"));
  });

  sampleEnBtn.addEventListener("click", () => {
    state.manualLangOverride = false;
    scriptInput.value = "Welcome everyone. Today we begin a new experiment.";
    scriptInput.dispatchEvent(new Event("input"));
  });

  consentCheckbox.addEventListener("change", refreshGenerateButtonState);

  // --- Step 4: Generation, Progress, MP4 Playback & Cleanup ---
  async function pollJob(jobId) {
    try {
      const res = await fetch(`/api/jobs/${jobId}`);
      const job = await res.json();
      if (!res.ok) throw new Error(job.detail || "تعذّر متابعة حالة التوليد.");

      progressStage.textContent = translateBackendText(job.stage_ar || "جارٍ المعالجة...");
      progressPercent.textContent = `${job.progress || 0}%`;
      progressFill.style.width = `${job.progress || 0}%`;

      if (job.status === "completed") {
        clearInterval(state.pollTimerId);
        state.pollTimerId = null;
        state.isGenerating = false;
        state.hasCompletedVideo = true;
        state.lastJobMeta = { duration_sec: job.duration_sec, language: job.language };

        setChip(videoStatusChip, "status-ok", t("chipVideoDone"));
        setFeedback(generateFeedback, "ok", t("genSuccess"));

        const cacheBust = `?v=${Date.now()}`;
        resultVideo.src = `${job.video_url}${cacheBust}`;
        downloadMp4Btn.href = `${job.video_url}?download=1`;
        downloadMp4Btn.download = `talking_video_${jobId.slice(0, 8)}.mp4`;
        resultMeta.textContent = t("resultMetaText", job.duration_sec, job.language);
        videoResultWrap.classList.remove("hidden");
        refreshGenerateButtonState();
      } else if (job.status === "failed") {
        clearInterval(state.pollTimerId);
        state.pollTimerId = null;
        state.isGenerating = false;
        setChip(videoStatusChip, "status-err", t("chipVideoFail"));
        setFeedback(generateFeedback, "err", job.error_ar || "تعذّر إكمال توليد الفيديو.");
        refreshGenerateButtonState();
      }
    } catch (err) {
      clearInterval(state.pollTimerId);
      state.pollTimerId = null;
      state.isGenerating = false;
      setChip(videoStatusChip, "status-err", t("chipVideoConnLost"));
      setFeedback(generateFeedback, "err", err.message || "حدث خطأ أثناء متابعة التوليد.");
      refreshGenerateButtonState();
    }
  }

  generateBtn.addEventListener("click", async () => {
    if (state.isGenerating) return;
    const text = scriptInput.value.trim();
    if (!text) return;

    state.isGenerating = true;
    refreshGenerateButtonState();
    setChip(videoStatusChip, "status-neutral", t("chipVideoRunning"));
    setFeedback(generateFeedback, null, "");
    progressWrap.classList.remove("hidden");
    progressStage.textContent = t("genStarting");
    progressPercent.textContent = "2%";
    progressFill.style.width = "2%";

    try {
      const res = await fetch(`/api/session/${state.sessionId}/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text,
          language: state.selectedLang,
          consent_confirmed: consentCheckbox.checked,
          sample_language: sampleLangSelect.value,
          natural_motion: naturalMotionCheckbox.checked,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "تعذّر بدء عملية التوليد.");
      }
      state.pollTimerId = setInterval(() => pollJob(data.job_id), 900);
    } catch (err) {
      state.isGenerating = false;
      setChip(videoStatusChip, "status-err", t("chipVideoStartErr"));
      setFeedback(generateFeedback, "err", err.message || "تعذّر بدء التوليد.");
      refreshGenerateButtonState();
    }
  });

  editTextRegenBtn.addEventListener("click", () => {
    scriptInput.focus();
    scriptInput.scrollIntoView({ behavior: "smooth", block: "center" });
  });

  async function endAndCleanSession() {
    if (state.pollTimerId) {
      clearInterval(state.pollTimerId);
      state.pollTimerId = null;
    }
    const oldSession = state.sessionId;
    if (oldSession) {
      try {
        await fetch(`/api/session/${oldSession}/cleanup`, { method: "POST" });
      } catch {
        // Ignore network errors during manual reset
      }
    }

    state.sessionId = null;
    state.imageValid = false;
    state.imageWidth = null;
    state.imageHeight = null;
    state.audioValid = false;
    state.audioDurationSec = null;
    state.isGenerating = false;
    state.hasCompletedVideo = false;
    state.lastJobMeta = null;
    state.manualLangOverride = false;

    imageInput.value = "";
    imagePreviewImg.removeAttribute("src");
    imagePreviewMeta.textContent = "";
    imagePreviewWrap.classList.add("hidden");
    setChip(imageStatusChip, "status-pending", t("chipWaitImage"));
    setFeedback(imageFeedback, null, "");

    audioInput.value = "";
    audioPlayer.removeAttribute("src");
    audioPlayerWrap.classList.add("hidden");
    setChip(audioStatusChip, "status-pending", t("chipWaitAudio"));
    setFeedback(audioFeedback, null, "");

    scriptInput.value = "";
    charCounter.textContent = t("charCount", 0);
    applyLanguageUI("ar", false);

    consentCheckbox.checked = false;
    progressWrap.classList.add("hidden");
    videoResultWrap.classList.add("hidden");
    resultVideo.removeAttribute("src");
    setFeedback(generateFeedback, "ok", t("sessionCleaned"));
    setChip(videoStatusChip, "status-pending", t("chipVideoPending"));

    await initSession();
    refreshGenerateButtonState();
  }

  endSessionBtn.addEventListener("click", endAndCleanSession);

  // Automatic cleanup beacon when user closes or leaves the page
  window.addEventListener("pagehide", () => {
    if (state.sessionId && navigator.sendBeacon) {
      navigator.sendBeacon(`/api/session/${state.sessionId}/cleanup`);
    }
  });

  // Initialize
  applyUiLanguage(state.uiLang);
  initSession().then(loadCapabilities).then(refreshGenerateButtonState);
})();
