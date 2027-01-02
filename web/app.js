(() => {
  const DATA_BASE = "./data/";
  const $ = (selector, root = document) => root.querySelector(selector);
  const safeText = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[char]);

  async function loadJson(path, fallback) {
    try {
      const response = await fetch(DATA_BASE + path, { cache: "no-store" });
      if (!response.ok) throw new Error("HTTP " + response.status);
      return await response.json();
    } catch (error) {
      console.warn("Could not load " + path, error);
      return fallback;
    }
  }

  const today = new Date();
  $("#today-date").textContent = today.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" }).toUpperCase();

  const menuToggle = $("#menu-toggle");
  const nav = $("#main-nav");
  menuToggle?.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    menuToggle.setAttribute("aria-expanded", String(open));
  });
  nav?.querySelectorAll("a").forEach(link => link.addEventListener("click", () => {
    nav.classList.remove("open");
    menuToggle?.setAttribute("aria-expanded", "false");
  }));

  let articles = [];
  let activeCategory = "all";
  const categoryGujarati = {
    Gujarat: "ગુજરાત", National: "રાષ્ટ્રીય", International: "આંતરરાષ્ટ્રીય", Defence: "સંરક્ષણ",
    Economy: "અર્થતંત્ર", Science: "વિજ્ઞાન અને ટેકનોલોજી",
    Environment: "પર્યાવરણ", Schemes: "સરકારી યોજનાઓ",
    Sports: "રમતગમત", Awards: "પુરસ્કાર", Misc: "અન્ય"
  };

  function renderArticles() {
    const grid = $("#article-grid");
    const filtered = activeCategory === "all" ? articles : articles.filter(item => item.category === activeCategory);
    $("#daily-count").textContent = filtered.length + " લેખ";
    if (!filtered.length) {
      grid.innerHTML = '<div class="empty-panel"><div class="empty-symbol">✦</div><b>' +
        (articles.length ? "આ વિષય માટે નોંધ ઉપલબ્ધ નથી" : "દૈનિક નોંધ તૈયાર થઈ રહી છે") +
        '</b><p>ચકાસેલા સ્રોતો અને મંજૂર કરેલી નોંધો અહીં દેખાશે. ખાલી જગ્યા ભરવા માટે અચકાસેલી માહિતી ઉમેરવામાં આવતી નથી.</p></div>';
      return;
    }
    grid.innerHTML = filtered.map(item => {
      const facts = Array.isArray(item.key_facts) ? item.key_facts : [];
      const sources = Array.isArray(item.sources) ? item.sources : [];
      const sourceLinks = sources.filter(source => typeof source.url === "string" && source.url.startsWith("https://")).map(source =>
        `<li><a href="${safeText(source.url)}" target="_blank" rel="noopener">${safeText(source.title || "મૂળ સ્રોત")}</a>${source.published_at ? ` <small>· પ્રકાશન: ${safeText(source.published_at)}</small>` : ""}</li>`
      ).join("");
      const detailSections = [
        item.in_depth ? `<section><h4>પૃષ્ઠભૂમિ અને ઊંડી સમજણ</h4><p>${safeText(item.in_depth)}</p></section>` : "",
        item.exam_focus ? `<section><h4>CCE પરીક્ષા ફોકસ</h4><p>${safeText(item.exam_focus)}</p></section>` : "",
        item.prelims_traps ? `<section><h4>Prelimsમાં ધ્યાન રાખવું</h4><p>${safeText(item.prelims_traps)}</p></section>` : "",
        item.mains_angle ? `<section><h4>Mainsમાં કેવી રીતે ઉપયોગી?</h4><p>${safeText(item.mains_angle)}</p></section>` : "",
        item.static_link ? `<section><h4>Static GK સાથે જોડાણ</h4><p>${safeText(item.static_link)}</p></section>` : "",
        facts.length ? `<section><h4>ઝડપી યાદ રાખવાના તથ્યો</h4><ul>${facts.map(fact => `<li>${safeText(fact)}</li>`).join("")}</ul></section>` : "",
        sourceLinks ? `<section><h4>મૂળ સ્રોતો અને વધુ વાંચન</h4><ul class="article-source-list">${sourceLinks}</ul></section>` : ""
      ].filter(Boolean).join("");
      return `
      <article class="article-card">
        ${typeof item.image_url === "string" && item.image_url.startsWith("https://") ? `<figure class="article-figure"><img class="article-image" src="${safeText(item.image_url)}" alt="${safeText(item.title)}" loading="lazy"><figcaption>${safeText(item.image_caption || ("Image credit: " + (item.image_credit || "source")))}</figcaption></figure>` : ""}
        <div class="article-card-top"><span class="category-tag">${safeText(categoryGujarati[item.category] || item.category || "વર્તમાન પ્રવાહ")}</span><span class="priority-tag">${safeText(item.priority || "IMPORTANT")}</span></div>
        <h3>${safeText(item.title)}</h3>
        <p>${safeText(item.summary)}</p>
        <div class="article-card-footer"><span>અહેવાલ: ${safeText(item.date || "—")} · ઘટના: ${safeText(item.event_date || "સ્પષ્ટ નથી")} · સ્રોત પ્રકાશન: ${safeText(item.published_at || "—")}</span>${item.url ? `<a href="${safeText(item.url)}" target="_blank" rel="noopener">મૂળ સમાચાર ↗</a>` : "<span>સ્રોત નોંધ સાથે ઉપલબ્ધ</span>"}</div>
        ${detailSections ? `<details class="article-details"><summary>વિગતવાર અભ્યાસ, તથ્યો અને CCE તૈયારી</summary><div class="article-details-body">${detailSections}</div></details>` : ""}
      </article>`;
    }).join("");
  }

  $("#category-filters")?.addEventListener("click", event => {
    const button = event.target.closest("button[data-category]");
    if (!button) return;
    activeCategory = button.dataset.category;
    $("#category-filters").querySelectorAll("button").forEach(item => item.classList.toggle("active", item === button));
    renderArticles();
  });

  async function initArticles() {
    const data = await loadJson("daily-index.json", { items: [] });
    articles = Array.isArray(data.items) ? data.items : [];
    renderArticles();
  }

  async function initPdfs() {
    const [data, calendar] = await Promise.all([
      loadJson("pdf-index.json", { daily: [], weekly: [], monthly: [] }),
      loadJson("archive-2026-calendar.json", { months: [], weeks: [] })
    ]);
    const daily = Array.isArray(data.daily) ? data.daily : [];
    const weekly = Array.isArray(data.weekly) ? data.weekly : [];
    const monthly = Array.isArray(data.monthly) ? data.monthly : [];

    const dailyGrid = $("#daily-pdf-grid");
    if (dailyGrid) {
      dailyGrid.innerHTML = daily.length ? daily.slice(0, 14).map(file => `
        <article class="archive-pdf-card">
          <span class="pdf-icon">DAY</span>
          <div><b>${safeText(file.title || "દૈનિક વર્તમાન પ્રવાહ")}</b>
          <small>${safeText(file.period || "")} · ${safeText(file.topic_count || 0)} વિષય · ${safeText(file.mcq_count || 0)} MCQs · ${safeText(file.slide_count || 0)} Slides</small>
          <a href="${safeText(file.url)}" download type="application/pdf">PDF સીધું ડાઉનલોડ કરો ↓</a></div>
        </article>`).join("") : '<div class="archive-pending">હજુ સુધી કોઈ approved daily PDF ઉપલબ્ધ નથી.</div>';
    }

    const weeklyById = new Map(weekly.map(file => [file.week_id, file]));
    const weeklyGrid = $("#weekly-grid");
    if (weeklyGrid) {
      weeklyGrid.innerHTML = (calendar.months || []).map(month => {
        const entries = (month.week_ids || []).map(weekId => {
          const week = (calendar.weeks || []).find(item => item.id === weekId);
          const file = weeklyById.get(weekId);
          const period = week ? `${week.period_start} થી ${week.period_end}` : "";
          if (file) return `
            <article class="archive-pdf-card">
              <span class="pdf-icon">WEEK</span>
              <div><b>${safeText(weekId)} · ${safeText(file.title || "સાપ્તાહિક રિવિઝન")}</b>
              <small>${safeText(period || file.period || "")} · ${safeText(file.topic_count || 0)} વિષય · ${safeText(file.mcq_count || 0)} MCQs · ${safeText(file.slide_count || 0)} Slides</small>
              <a href="${safeText(file.url)}" download type="application/pdf">Weekly PDF ડાઉનલોડ કરો ↓</a></div>
            </article>`;
          return `
            <article class="archive-pending-card">
              <b>${safeText(weekId)} · ${safeText(period)}</b>
              <small>સ્રોત-ચકાસેલી નોંધ તૈયાર થયા પછી PDF ઉપલબ્ધ થશે.</small>
            </article>`;
        }).join("");
        return `
          <section class="archive-month-block">
            <div class="archive-month-heading"><h3>${safeText(month.label)} 2026</h3><span>${(month.week_ids || []).filter(id => weeklyById.has(id)).length} / ${(month.week_ids || []).length} weekly PDFs</span></div>
            <div class="archive-week-list">${entries}</div>
          </section>`;
      }).join("");
    }

    const monthlyById = new Map(monthly.map(file => [file.month_id, file]));
    const monthlyGrid = $("#monthly-grid");
    if (monthlyGrid) {
      monthlyGrid.innerHTML = (calendar.months || []).map(month => {
        const file = monthlyById.get(month.id);
        return file ? `
          <article class="monthly-card">
            <span class="monthly-icon">PDF</span>
            <b>${safeText(month.label)} 2026</b>
            <small>${safeText(file.topic_count || 0)} વિષય · ${safeText(file.mcq_count || 0)} MCQs · ${safeText(file.slide_count || 0)} Slides</small>
            <a href="${safeText(file.url)}" download type="application/pdf">માસિક PDF ડાઉનલોડ કરો ↓</a>
          </article>` : `
          <article class="monthly-card pending">
            <span class="monthly-icon">2026</span>
            <b>${safeText(month.label)} 2026</b>
            <small>સંપૂર્ણ મહિના માટે verified weekly notesનું compilation બાકી છે.</small>
            <span class="archive-status">Research / verification ચાલુ</span>
          </article>`;
      }).join("");
    }
  }

  let quizItems = [];
  let quizIndex = 0;
  let selected = null;
  let submitted = false;

  function renderQuiz() {
    const item = quizItems[quizIndex];
    if (!item) return;
    $("#quiz-progress").textContent = "પ્રશ્ન " + (quizIndex + 1);
    $("#quiz-counter").textContent = String(quizIndex + 1).padStart(2, "0") + " / " + String(quizItems.length).padStart(2, "0");
    $("#quiz-topic").textContent = safeText(item.topic || "CURRENT AFFAIRS");
    $("#quiz-question").textContent = item.question;
    $("#quiz-source-label").textContent = item.source_label || "મૂળ સ્રોત સાથે";
    $("#quiz-options").innerHTML = Object.entries(item.options || {}).map(([key, value]) =>
      `<button class="quiz-option" data-option="${safeText(key)}"><span>${safeText(key)}</span> ${safeText(value)}</button>`).join("");
    $("#quiz-feedback").textContent = "";
    $("#quiz-submit").textContent = "જવાબ ચકાસો";
    $("#quiz-submit").disabled = true;
    selected = null;
    submitted = false;
  }

  $("#quiz-options")?.addEventListener("click", event => {
    const button = event.target.closest("button[data-option]");
    if (!button || submitted) return;
    selected = button.dataset.option;
    $("#quiz-options").querySelectorAll(".quiz-option").forEach(option => option.classList.toggle("selected", option === button));
    $("#quiz-submit").disabled = false;
  });

  $("#quiz-submit")?.addEventListener("click", () => {
    const item = quizItems[quizIndex];
    if (!item) return;
    if (!submitted) {
      if (!selected) return;
      submitted = true;
      const correct = selected === item.answer;
      $("#quiz-options").querySelectorAll(".quiz-option").forEach(option => {
        if (option.dataset.option === item.answer) option.classList.add("correct");
        else if (option.dataset.option === selected) option.classList.add("incorrect");
      });
      $("#quiz-feedback").textContent = (correct ? "સાચો જવાબ! " : "સાચો જવાબ: " + item.answer + ". ") + (item.explanation || "");
      $("#quiz-submit").textContent = quizIndex < quizItems.length - 1 ? "આગળનો પ્રશ્ન →" : "ફરીથી પ્રેક્ટિસ કરો ↻";
    } else {
      quizIndex = quizIndex < quizItems.length - 1 ? quizIndex + 1 : 0;
      renderQuiz();
    }
  });

  async function initQuiz() {
    const data = await loadJson("mcq-bank.json", { items: [] });
    quizItems = Array.isArray(data.items) ? data.items : [];
    if (!quizItems.length) {
      $("#quiz-options").innerHTML = '<div class="empty-panel"><b>MCQ સેટ તૈયાર થઈ રહ્યો છે</b></div>';
      $("#quiz-submit").hidden = true;
      return;
    }
    renderQuiz();
  }

  async function initInstituteMonitor() {
    const data = await loadJson("source-monitor.json", { sources: [], updated_at: null });
    const sources = Array.isArray(data.sources) ? data.sources : [];
    const labels = {dhyey:"Dhyey Live",websankul:"WebSankul",ice:"ICE Rajkot"};
    const host = $("#institute-source-panels");
    if (!host) return;
    const renderSource = (source) => {
      if (!source) return '<div class="archive-pending">આ સંસ્થાનો જાહેર feed હજી ઉપલબ્ધ નથી.</div>';
      const videos = Array.isArray(source.videos) ? source.videos : [];
      const posts = Array.isArray(source.posts) ? source.posts : [];
      const documents = Array.isArray(source.documents) ? source.documents : [];
      const documentCards = documents.slice(0,24).map(doc => {
        const href = doc.url && doc.url.startsWith("https://") ? doc.url : doc.telegram_post;
        const label = doc.is_pdf ? "Institute PDF ↗" : "Shared file ↗";
        const linkedVideos = (doc.video_ids || []).map(id => '<a href="https://www.youtube.com/watch?v=' + safeText(id) + '" target="_blank" rel="noopener">Related lecture ↗</a>').join("");
        return '<article class="institute-post-card"><b>' + safeText(doc.file_name || "Institute shared file") + '</b><small>' + safeText((doc.published_at || "").replace("T"," ").slice(0,16)) + '</small><div class="institute-post-links"><a href="' + safeText(href || "#") + '" target="_blank" rel="noopener">' + label + '</a>' + linkedVideos + (doc.telegram_post && href !== doc.telegram_post ? '<a href="' + safeText(doc.telegram_post) + '" target="_blank" rel="noopener">Telegram post ↗</a>' : '') + '</div></article>';
      }).join("");
      const videoCards = videos.slice(0,12).map(video => {
        const thumb = typeof video.thumbnail === "string" && video.thumbnail.startsWith("https://i.ytimg.com/") ? video.thumbnail : "";
        return `<article class="institute-video-card">
          <a class="institute-thumb" href="${safeText(video.video_url)}" target="_blank" rel="noopener">${thumb ? `<img src="${safeText(thumb)}" alt="YouTube video preview" loading="lazy">` : '<span class="thumb-placeholder">VIDEO</span>'}<span class="play-mark">▶</span></a>
          <div class="institute-video-copy"><b>${safeText(video.title || "Current Affairs lecture")}</b><small>${safeText((video.published_at || "").replace("T"," ").slice(0,16))}</small><a href="${safeText(video.video_url)}" target="_blank" rel="noopener">YouTube પર જુઓ ↗</a></div>
        </article>`;
      }).join("");
      const postCards = posts.slice(0,16).map(post => {
        const pdfs = (post.pdf_urls || []).filter(url => typeof url === "string" && url.startsWith("https://"));
        const videoIds = post.video_ids || [];
        return `<article class="institute-post-card"><small>${safeText((post.published_at || "").replace("T"," ").slice(0,16))}</small><p>${safeText(post.title || "")}</p><div class="institute-post-links">${post.telegram_post ? `<a href="${safeText(post.telegram_post)}" target="_blank" rel="noopener">Telegram post ↗</a>` : ""}${videoIds.map(id => `<a href="https://www.youtube.com/watch?v=${safeText(id)}" target="_blank" rel="noopener">Video ↗</a>`).join("")}${pdfs.map((url,i) => `<a href="${safeText(url)}" target="_blank" rel="noopener">Source PDF ${i+1} ↗</a>`).join("")}</div></article>`;
      }).join("");
      return `<div class="institute-source-head"><div><h3>${safeText(labels[source.id] || source.name)}</h3><p>${videos.length} video records · ${posts.length} Telegram posts · ${source.counts?.pdf_attachments || documents.filter(doc => doc.is_pdf).length} institute PDFs detected</p></div><div class="institute-source-links"><a href="${safeText(source.channel || "#")}" target="_blank" rel="noopener">YouTube channel ↗</a><a href="https://t.me/${safeText(source.telegram || "")}" target="_blank" rel="noopener">Telegram ↗</a></div></div>
        <h4 class="institute-subhead">Latest video lectures</h4><div class="institute-video-grid">${videoCards || '<div class="archive-pending">YouTube RSSમાં તાજેતરના video records મળ્યા નથી.</div>'}</div>
        <h4 class="institute-subhead">Institute-shared PDFs / files</h4><div class="institute-post-grid">${documentCards || '<div class="archive-pending">હાલના જાહેર feedમાં કોઈ institute-shared PDF attachment શોધી શકાઈ નથી.</div>'}</div>
        <h4 class="institute-subhead">Telegram lecture announcements</h4><div class="institute-post-grid">${postCards || '<div class="archive-pending">જાહેર Telegram feedમાં હાલ કોઈ matching current-affairs post મળ્યો નથી.</div>'}</div>`;
    };
    const show = (id) => {
      const source = sources.find(item => item.id === id);
      host.innerHTML = renderSource(source);
      document.querySelectorAll("[data-source-tab]").forEach(button => button.classList.toggle("active",button.dataset.sourceTab===id));
    };
    document.querySelectorAll("[data-source-tab]").forEach(button => button.addEventListener("click",()=>show(button.dataset.sourceTab)));
    if (data.updated_at) $("#source-updated").textContent = "Updated " + data.updated_at.slice(0,16).replace("T"," ");
    show("dhyey");
  }

  initArticles();
  initPdfs();
  initQuiz();
  initInstituteMonitor();
})();