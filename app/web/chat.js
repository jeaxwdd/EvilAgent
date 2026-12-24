let text = {}, lang = "en";
const t = (key, x = "") => (text[key] || "").replace("{x}", x);
const imp = makeImp($("imp")), logo = makeImp($("logo"));
let st = { engine: "loading", chats: [] }, chatId = null, chatTitle = "", streaming = false, asking = false, writing = 0, files = [], seq = 0;
let avatar = null; // yanıtı yazan küçük karakter
follow($("imp"), imp, () => !streaming);
follow($("logo"), logo, () => !streaming);

/* --- durum --- */
function paint() {
  const map = { loading: [t("c_loading"), "sleep", .3], heretic: [t("c_busyh"), "sleep", .2], off: [st.error || t("c_off"), "sad"], ready: [t("c_ready"), "idle"] };
  let [say, mood, open] = map[st.engine];
  if (streaming) [say, mood, open] = asking ? [t("c_waitok"), "ask"] : [st.engine !== "ready" ? t("c_loading") : writing ? t("c_writing", writing) : t("c_working"), "think"];
  if ($("status").textContent !== say) $("status").textContent = say;
  $("status").classList.toggle("bad", !streaming && st.engine === "off");
  document.querySelector(".lamp").className = "lamp " + st.engine;
  for (const c of [imp, logo, streaming ? avatar : null]) {
    c?.mood(mood, open);
    if (streaming) c?.look(asking ? 0 : .5, asking ? .8 : -.7);
  }
  const b = $("send"), mode = streaming ? "stop" : "up";
  if (b.dataset.mode !== mode) {
    b.dataset.mode = mode;
    b.replaceChildren(icon(mode));
    b.classList.toggle("stop", streaming);
  }
  b.setAttribute("aria-label", t(streaming ? "c_stop" : "c_send"));
  b.disabled = !streaming && st.engine === "heretic";
  $("mkind").textContent = st.label || "";
  const up = st.update, going = up && up.pct !== null;
  $("update").hidden = !up;
  $("update").disabled = !!going;
  $("update").textContent = going ? t("u_going", up.pct) : t("u_ready");
  if (document.activeElement !== $("mode")) $("mode").value = st.mode || "auto";
  if (!$("ctitle").firstElementChild) $("ctitle").textContent = chatTitle;
  $("rename").hidden = $("export").hidden = !chatId || streaming;
}

async function refresh() {
  try {
    st = await api("state");
    document.documentElement.dataset.size = st.size;
    drawChats();
    if (st.meet && !streaming) meet();
  } catch (e) {
    st = { ...st, engine: "off", error: e.message };
  }
  paint();
}
setInterval(() => document.hidden || refresh(), 2500);

$("update").onclick = () => { $("update").disabled = true; api("update", {}).catch(e => toast(e.message)).finally(refresh); };

function toast(say) {
  const box = $("toast");
  box.textContent = say;
  box.hidden = false;
  clearTimeout(toast.t);
  toast.t = setTimeout(() => (box.hidden = true), 6000);
}

/* --- sohbet listesi --- */
let drawn = "", hits = null; // hits: arama sonucundaki sohbetler, arama yoksa null
function drawChats() {
  const key = JSON.stringify([st.chats, chatId, lang, hits && [...hits]]);
  if (key === drawn) return;
  drawn = key;
  const day = new Date().setHours(0, 0, 0, 0) / 1000;
  const group = at => t(at >= day ? "c_today" : at >= day - 86400 ? "c_yesterday" : "c_older");
  const out = [];
  let last = "";
  for (const c of st.chats) {
    if (hits && !hits.has(c.id)) continue;
    if (group(c.at) !== last) out.push(el("h3", "", last = group(c.at)));
    out.push(chatRow(c));
  }
  if (hits && !out.length) out.push(el("p", "none", t("c_nofind")));
  $("chats").replaceChildren(...out);
}
let findTimer = 0;
$("find").oninput = () => {
  clearTimeout(findTimer);
  findTimer = setTimeout(async () => {
    const q = $("find").value.trim();
    try {
      const r = q ? new Set((await api("find?q=" + encodeURIComponent(q))).ids) : null;
      if (q === $("find").value.trim()) { hits = r; drawChats(); }
    } catch (e) { toast(e.message); }
  }, 200);
};
function chatRow(c) {
  const row = el("div", "chatrow" + (c.id === chatId ? " on" : "")), open = el("button", "name", c.title), del = el("button", "del");
  open.title = c.title;
  open.onclick = () => openChat(c.id);
  del.append(icon("trash"));
  del.setAttribute("aria-label", t("c_del", c.title));
  del.onclick = async () => {
    if (!del.classList.contains("sure")) {
      del.classList.add("sure");
      del.replaceChildren(t("c_sure"));
      setTimeout(() => { del.classList.remove("sure"); del.replaceChildren(icon("trash")); }, 3000);
      return;
    }
    if (streaming && c.id === chatId) return toast(t("c_stopfirst"));
    try {
      await api("delete", { id: c.id });
      if (c.id === chatId) newChat();
      refresh();
    } catch (e) { toast(e.message); }
  };
  row.append(open, del);
  return row;
}

function newChat() {
  if (streaming) return toast(t("c_stopfirst"));
  seq++;
  chatId = avatar = null;
  chatTitle = "";
  $("log").replaceChildren();
  $("empty").hidden = false;
  document.body.classList.remove("menu");
  drawChats();
  paint();
  $("text").focus();
}

function jobRow(n, text) {
  const row = el("div", "job");
  row.append(el("b", "", n), el("span", "", text));
  return row;
}

async function openChat(id) {
  if (streaming) return toast(t("c_stopfirst"));
  const mine = ++seq;
  try {
    const c = await api("chat?id=" + id);
    if (mine !== seq || streaming) return;
    chatId = id;
    chatTitle = c.title;
    $("empty").hidden = true;
    $("log").replaceChildren();
    let body = null, said = "";
    const close = () => { if (body && said) body.append(meta(said)); body = null; said = ""; };
    for (const m of c.items) {
      if (m.role === "user" && !m.job) { close(); addUser(m.text, m.files); continue; }
      body ||= addTurn();
      if (m.job) { body.append(jobRow(m.job, m.text)); continue; }
      if (m.role === "tool") finishTool(addTool(body, m), m);
      else if (m.text.trim()) { const d = el("div", "said"); markdown(d, said = m.text); body.append(d); }
    }
    close();
    avatar = null;
    $("scroll").scrollTop = 1e9;
    document.body.classList.remove("menu");
    drawChats();
    paint();
  } catch (e) { toast(e.message); }
}

$("rename").onclick = () => {
  const box = el("input"), id = chatId;
  box.value = chatTitle;
  box.maxLength = 80;
  box.setAttribute("aria-label", t("c_rename"));
  $("ctitle").replaceChildren(box);
  box.select();
  const close = async keep => {
    if (!box.isConnected) return;
    const title = box.value.trim();
    box.onblur = null;
    $("ctitle").replaceChildren();
    if (keep && title && title !== chatTitle) {
      try { await api("rename", { id, title }); if (chatId === id) chatTitle = title; } catch (e) { toast(e.message); }
      refresh();
    }
    paint();
  };
  box.onblur = () => close(true);
  box.onkeydown = e => { if (e.key === "Enter" && !e.isComposing) close(true); else if (e.key === "Escape") close(false); };
};
$("export").onclick = async () => {
  try {
    const c = await api("chat?id=" + chatId), a = el("a");
    const text = c.items.filter(m => m.role !== "tool" && m.text.trim()).map(m => (m.role === "user" ? "> " + m.text.replaceAll("\n", "\n> ") : m.text)).join("\n\n");
    a.href = URL.createObjectURL(new Blob([`# ${c.title}\n\n${text}\n`], { type: "text/markdown" }));
    a.download = c.title.replace(/[<>:"/\\|?*]+/g, " ").trim().slice(0, 60) + ".md";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  } catch (e) { toast(e.message); }
};

/* --- mesajlar --- */
const base = p => p.replace(/[\\/]+$/, "").split(/[\\/]/).pop() || p;
function chip(path, onRemove) {
  const c = el("span", "chip");
  c.title = path;
  c.append(icon(/\.[^\\/.]+$/.test(path) ? "file" : "folder"), el("span", "", base(path)));
  if (onRemove) {
    const x = el("button");
    x.type = "button";
    x.append(icon("x"));
    x.setAttribute("aria-label", t("c_remove", base(path)));
    x.onclick = onRemove;
    c.append(x);
  }
  return c;
}
function addUser(said, list = [], fresh) {
  const m = el("div", "user" + (fresh ? " new" : ""));
  if (said) m.append(el("div", "", said));
  if (list.length) {
    const c = el("div", "chips");
    c.append(...list.map(f => chip(f)));
    m.append(c);
  }
  m.said = said;
  m.sent = list;
  $("log").append(m);
}
let turns = 0;
function addTurn(fresh) {
  const turn = el("div", "turn" + (fresh ? " new" : "")), body = el("div", "turnbody");
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.id = "a" + ++turns;
  turn.append(s, body);
  $("log").append(turn);
  if (fresh) avatar = makeImp(s);
  else s.replaceWith(still());
  return body;
}
function still() { // eski yanıtlarda canlandırmasız karakter
  const s = $("logo").cloneNode(true);
  s.removeAttribute("id");
  s.removeAttribute("style");
  s.setAttribute("class", "imp");
  s.dataset.mood = "idle";
  s.querySelector(".body").style.animation = "none";
  return s;
}
function meta(said, tps) {
  const m = el("div", "meta");
  m.append(copyButton(() => said));
  const act = (ic, key, run) => {
    const b = el("button");
    b.type = "button";
    b.append(icon(ic));
    b.title = t(key);
    b.setAttribute("aria-label", t(key));
    b.onclick = () => run(b);
    m.append(b);
    return b;
  };
  if (window.speechSynthesis) act("sound", "c_read", () => read(said));
  act("again", "c_again", () => streaming || send(true)).classList.add("again"); // yalnızca son yanıtta görünür
  if (tps) m.append(el("span", "", t("c_tps", tps)));
  return m;
}

function read(said) {
  const on = speechSynthesis.speaking;
  speechSynthesis.cancel();
  if (on) return; // ikinci tıklama susturur
  const words = said.replace(/```[\s\S]*?(```|$)/g, " ").replace(/[*_#`>|]+/g, " ").trim(), all = speechSynthesis.getVoices();
  const code = /[ğışĞİŞ]/.test(words) ? "tr" : /[а-яё]/i.test(words) ? "ru" : /[\u3040-\u30ff]/.test(words) ? "ja" : /[\u4e00-\u9fff]/.test(words) ? "zh" : st.reply || lang;
  // yazı internete gitmesin: yalnızca bu bilgisayardaki sesler
  const voice = all.find(v => v.localService && v.lang.toLowerCase().startsWith(code)) || all.find(v => v.localService);
  if (!voice || !words) return toast(t("c_failed"));
  for (const part of words.match(/[^.!?\n。！？]+[.!?\n。！？]*/g) || []) { // uzun metinde ses 15 saniyede kesiliyor
    const u = new SpeechSynthesisUtterance(part);
    u.voice = voice;
    u.lang = voice.lang;
    speechSynthesis.speak(u);
  }
}
const nr = v => (v ?? "") === "" ? "" : "#" + v;
const kinds = {
  list_dir: ["folder", a => a.path], read_file: ["file", a => a.path], search_files: ["search", a => [a.name || a.text, a.path].filter(Boolean).join(", ")],
  system_info: ["chip", () => ""], write_file: ["file", a => a.path], edit_file: ["edit", a => a.path], run_powershell: ["terminal", a => a.command],
  open_path: ["open", a => a.target], web_search: ["search", a => a.query], see_screen: ["screen", () => ""], resume: ["pointer", () => ""], click: ["pointer", a => a.name || nr(a.number)], type_text: ["edit", a => a.text],
  press_keys: ["keys", a => a.keys], scroll: ["down", a => a.direction], drag: ["pointer", a => `${nr(a.from_number)} - ${nr(a.to_number)}`],
};
function addTool(parent, c) {
  const [ic, detail] = kinds[c.name] || ["terminal", () => ""], title = t("k_" + c.name) || c.name, box = el("div", "tool" + (c.ask ? " ask" : "")), head = el("button", "toolhead"), what = el("span", "what"), end = el("span", "end");
  head.type = "button";
  head.setAttribute("aria-expanded", !!c.ask);
  const cmd = c.name === "run_powershell";
  what.append(el("b", "", title), el("span", "", c.ask && cmd ? "" : String(detail(c.args) ?? "")));
  end.append(c.ask ? t("c_need") : el("i", "spin"));
  if (c.ask) end.style.color = "var(--sulphur)";
  head.append(icon(ic), what, end);
  const body = el("div", "toolbody");
  body.hidden = !c.ask;
  if (cmd || c.name === "write_file") {
    const b = el("div", "box"), code = String((cmd ? c.args.command : c.args.content) ?? "");
    paintCode(b, code, cmd ? "powershell" : (c.args.path || "").split(".").pop());
    body.append(b);
  } else if (c.name === "edit_file") {
    const b = el("div", "box");
    for (const [cls, sign, s] of [["minus", "- ", c.args.old], ["plus", "+ ", c.args.new]]) for (const l of String(s ?? "").split("\n")) b.append(el("div", cls, sign + l));
    body.append(b);
  }
  if (c.ask) {
    const acts = el("div", "acts"), yes = el("button", "yes", t("c_yes")), no = el("button", "quiet-btn", t("c_no"));
    const answer = ok => {
      yes.disabled = no.disabled = true;
      asking = false;
      paint();
      api("approve", { id: c.id, ok }).catch(e => toast(e.message));
    };
    yes.type = no.type = "button";
    yes.onclick = () => answer(true);
    no.onclick = () => answer(false);
    acts.append(yes, no); // odaklanma: yazarken basılan Enter onay sayılmasın
    body.append(acts);
  }
  head.onclick = () => { if (!box.classList.contains("ask")) { body.hidden = !body.hidden; head.setAttribute("aria-expanded", !body.hidden); } };
  box.append(head, body);
  parent.append(box);
  return box;
}
function finishTool(box, r) {
  const body = box.querySelector(".toolbody"), end = box.querySelector(".end"), denied = /declined this action/.test(r.text || "");
  box.classList.remove("ask");
  box.querySelector(".acts")?.remove();
  box.classList.toggle("bad", !r.ok);
  end.style.color = "";
  end.replaceChildren(icon(r.ok ? "check" : "x"), ...(r.ok ? [] : [t(denied ? "c_denied" : "c_failed")]));
  if (r.text && !denied) body.append(el("div", "box out", r.text));
  if (r.shot) {
    const im = el("img", "shot");
    im.alt = "";
    im.loading = "lazy";
    im.src = "/api/shot?f=" + r.shot;
    im.onerror = () => im.remove();
    body.prepend(im);
  }
  body.hidden = true;
  box.querySelector(".toolhead").setAttribute("aria-expanded", false);
}

/* --- gönderme --- */
const scroll = $("scroll"), near = () => scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 90;
scroll.onscroll = () => ($("bottom").hidden = near() || !$("log").firstChild);
new ResizeObserver(scroll.onscroll).observe($("log"));  // sohbet değişince kaydırma olayı gelmeyebiliyor
$("bottom").onclick = () => scroll.scrollTo({ top: 1e9, behavior: reduced.matches ? "auto" : "smooth" });

async function send(again) {
  const users = $("log").querySelectorAll(".user"), old = again === true && users[users.length - 1];
  const said = old ? old.said : $("text").value.trim(), sent = old ? old.sent : files;
  if (!said && !sent.length) return $("text").focus();
  speechSynthesis?.cancel();
  streaming = true;
  asking = false;
  writing = 0;
  seq++;
  $("empty").hidden = true;
  if (old) { while (old.nextSibling) old.nextSibling.remove(); old.remove(); }
  const before = $("log").childNodes.length;
  addUser(said, sent, true);
  const body = addTurn(true), dots = el("div", "dots");
  dots.append(el("i"), el("i"), el("i"));
  body.append(dots);
  if (!old) {
    $("text").value = "";
    files = [];
    drawFiles();
    grow();
  }
  paint();
  scroll.scrollTop = 1e9;
  let msg = null, buf = "", last = "", tps = 0, raf = 0, tools = {}, started = false, failed = false;
  const stick = fn => { const n = near(); fn(); if (n) scroll.scrollTop = 1e9; };
  const draw = () => { raf = 0; if (msg) stick(() => markdown(msg, last = buf)); };
  const flush = () => { if (raf) { cancelAnimationFrame(raf); draw(); } };
  const handle = e => {
    if (e.t === "start") { started = true; chatId = e.id; chatTitle = e.title; refresh(); }
    else if (e.t === "delta") {
      if (!msg) { if (!e.text.trim()) return; msg = el("div", "said"); buf = ""; dots.before(msg); dots.hidden = true; }
      buf += e.text;
      raf ||= requestAnimationFrame(draw);
    } else if (e.t === "job") {
      flush();
      msg = null;
      stick(() => { body.append(jobRow(e.n, e.text), dots); dots.hidden = false; });
    } else if (e.t === "speed") { tps = e.tps; writing = 0; }
    else if (e.t === "work") { writing = e.n; paint(); }
    else if (e.t === "replace" && msg) { buf = e.text; raf ||= requestAnimationFrame(draw); }
    else if (e.t === "tool") {
      flush();
      msg = null;
      asking = e.ask;
      stick(() => { tools[e.id] = addTool(body, e); dots.hidden = true; });
      if (e.ask) scroll.scrollTop = 1e9;
      paint();
    } else if (e.t === "result") {
      asking = false;
      stick(() => { if (tools[e.id]) finishTool(tools[e.id], e); body.append(dots); dots.hidden = false; });
      paint();
    } else if (e.t === "error") { failed = true; toast(e.text); }
  };
  try {
    const r = await fetch("/api/chat", {
      method: "POST", headers: { "X-EA": "1" },
      body: JSON.stringify(old ? { id: chatId, again: true } : { id: chatId, text: said, files: sent }),
    });
    if (!r.ok) throw new Error((await r.json()).error);
    const rd = r.body.getReader(), dec = new TextDecoder();
    let rest = "";
    for (;;) {
      const { done, value } = await rd.read();
      if (done) break;
      const parts = (rest + dec.decode(value, { stream: true })).split("\n");
      rest = parts.pop();
      for (const p of parts) if (p) handle(JSON.parse(p));
    }
  } catch (e) {
    failed = true;
    toast(e instanceof TypeError ? t("c_cut") : e.message);
    if (!started && old) openChat(chatId);
    else if (!started) { // hiç başlamadı: yazdığını geri ver
      while ($("log").childNodes.length > before) $("log").lastChild.remove();
      $("empty").hidden = before > 0;
      $("text").value = said;
      files = sent;
      drawFiles();
      grow();
    }
  }
  flush();
  dots.remove();
  body.querySelectorAll(".tool.ask").forEach(b => finishTool(b, { ok: false }));
  body.querySelectorAll(".spin").forEach(s => finishTool(s.closest(".tool"), { ok: false }));
  if (last) stick(() => body.append(meta(last, tps)));
  streaming = asking = false;
  const mine = avatar, node = body.previousSibling;
  mine?.look(0, 0);
  mine?.mood(failed ? "sad" : "happy");
  setTimeout(() => { if (avatar === mine) avatar = null; node?.replaceWith(still()); }, 2600);
  await refresh();
  if (!$("lab").open && !streaming) $("text").focus();
}
$("form").onsubmit = e => {
  e.preventDefault();
  if (streaming) { $("send").disabled = true; api("stop", {}).catch(x => { $("send").disabled = false; toast(x.message); }); }
  else send();
};
/* Konuşarak yazma: bas konuş, yeniden bas, yazı kutuya gelir. Göndermeyi kullanıcı yapar. */
let rec = null;
function micState(on, wait) {
  const b = $("mic"), say = t(on ? "c_micstop" : wait ? "c_micwait" : "c_mic");
  b.classList.toggle("on", on);
  b.classList.toggle("wait", !!wait);
  b.disabled = !!wait;
  b.setAttribute("aria-pressed", on);
  b.setAttribute("aria-label", say);
  b.title = say;
}
/* 16 kHz tek kanal WAV parçaları. Model bir seferde en çok 30 saniye dinler; uzun kayıt en sessiz yerinden bölünür. */
function wavs(pcm, rate = 16000) {
  const out = [], most = 28 * rate, win = rate / 10;
  for (let at = 0; at < pcm.length;) {
    let end = Math.min(at + most, pcm.length);
    if (end < pcm.length) {
      let best = Infinity, cut = end;
      for (let i = end - 5 * rate; i < end; i += win) {
        let sum = 0;
        for (let j = i; j < i + win; j++) sum += Math.abs(pcm[j]);
        if (sum < best) { best = sum; cut = i + win / 2; }
      }
      end = cut;
    }
    const n = end - at, v = new DataView(new ArrayBuffer(44 + n * 2)), text = (o, x) => [...x].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
    text(0, "RIFF"); v.setUint32(4, 36 + n * 2, true); text(8, "WAVEfmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); text(36, "data"); v.setUint32(40, n * 2, true);
    for (let i = 0; i < n; i++) v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, pcm[at + i])) * 32767, true);
    const bytes = new Uint8Array(v.buffer);
    let s = "";
    for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
    out.push(btoa(s));
    at = end;
  }
  return out;
}
async function hear(blob) {
  const ctx = new OfflineAudioContext(1, 1, 16000), got = await ctx.decodeAudioData(await blob.arrayBuffer());
  const pcm = got.getChannelData(0);
  let peak = 0;
  for (const x of pcm) peak = Math.max(peak, Math.abs(x));
  if (peak < .01 || pcm.length < 6400) return toast(t("c_micquiet"));  // sessizlikte model olmayan sözler uyduruyor
  if (peak < .5) for (let i = 0; i < pcm.length; i++) pcm[i] *= .7 / peak;
  const { text } = await api("hear", { wavs: wavs(pcm) });
  if (!text) return toast(t("c_micquiet"));
  const box = $("text");
  box.value = (box.value.trim() ? box.value.trimEnd() + " " : "") + text;
  box.dispatchEvent(new Event("input"));
  box.focus();
}
$("mic").onclick = async () => {
  if (rec) return rec.state === "recording" && rec.stop();
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true } });
  } catch {
    return toast(t("c_micno"));
  }
  speechSynthesis?.cancel();
  const parts = [];
  rec = new MediaRecorder(stream);
  rec.ondataavailable = e => parts.push(e.data);
  const limit = setTimeout(() => rec?.stop(), 120000);
  rec.onstop = async () => {
    clearTimeout(limit);
    stream.getTracks().forEach(x => x.stop());
    micState(false, true);
    try { await hear(new Blob(parts)); } catch (x) { toast(x.message); }
    rec = null;
    micState(false);
  };
  rec.start();
  micState(true);
};
/* "/" yazınca açılan komut menüsü */
let slashAt = 0;
const slashRows = () => t("slash").split(";").map(x => x.split("="));
function drawSlash(at = 0) {
  const said = $("text").value.toLowerCase(), box = $("slash");
  const rows = said.startsWith("/") && !said.includes("\n") ? slashRows().filter(([c]) => c.startsWith(said) && c.trim() !== said.trim() || c === said) : [];
  box.hidden = !rows.length;
  slashAt = rows.length ? (at + rows.length) % rows.length : 0;
  box.replaceChildren(...rows.map(([c, what], i) => {
    const li = el("li");
    li.id = "slash" + i;
    li.setAttribute("role", "option");
    li.setAttribute("aria-selected", i === slashAt);
    li.append(el("b", "", c.trim()), el("span", "", what));
    li.onpointerdown = e => { e.preventDefault(); takeSlash(c); };
    return li;
  }));
  if (rows.length) $("text").setAttribute("aria-activedescendant", "slash" + slashAt); else $("text").removeAttribute("aria-activedescendant");
  return rows;
}
function takeSlash(c) {
  $("text").value = c;
  grow();
  $("slash").hidden = true;
  if (!c.endsWith(" ")) send(); // değer istemeyen komut hemen çalışır
  else $("text").focus();
}
function slashKey(e) { // tuşu menü kullandıysa true
  if ($("slash").hidden) return false;
  const rows = drawSlash(slashAt), move = { ArrowDown: 1, ArrowUp: -1 }[e.key];
  if (!rows.length) return false;
  if (move) drawSlash(slashAt + move);
  else if (e.key === "Escape") $("slash").hidden = true;
  else if ((e.key === "Enter" || e.key === "Tab") && !e.shiftKey && !e.isComposing) { if (!streaming) takeSlash(rows[slashAt][0]); }
  else return false;
  e.preventDefault();
  return true;
}
$("text").addEventListener("blur", () => ($("slash").hidden = true));
$("text").addEventListener("focus", () => drawSlash());
$("text").onkeydown = e => {
  if (slashKey(e)) return;
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    if (!streaming && !$("send").disabled) send();
  } else if (e.key === "ArrowUp" && !$("text").value) { // boş kutuda yukarı ok: son ileti
    const users = $("log").querySelectorAll(".user");
    if (!users.length) return;
    e.preventDefault();
    $("text").value = users[users.length - 1].said;
    grow();
  }
};
addEventListener("keydown", e => {
  if (!e.ctrlKey || e.altKey || e.shiftKey || $("lab").open) return;
  const run = { k: () => { document.body.classList.add("menu"); $("find").select(); }, j: newChat }[e.key.toLowerCase()];
  if (run) { e.preventDefault(); run(); }
});
function grow() {
  $("text").style.height = "auto";
  $("text").style.height = $("text").scrollHeight + "px";
}
$("text").oninput = () => { grow(); drawSlash(); };

/* --- dosyalar --- */
function drawFiles() {
  $("files").replaceChildren(...files.map(f => chip(f, () => { files = files.filter(x => x !== f); drawFiles(); })));
}
async function pick(dir) {
  $("addfile").disabled = $("adddir").disabled = true;
  try {
    const r = await api("pick", { dir });
    files = [...new Set([...files, ...r.files])];
    if (files.length > 10) { files = files.slice(0, 10); toast(t("c_ten")); }
    drawFiles();
  } catch (e) { toast(e.message); }
  $("addfile").disabled = $("adddir").disabled = false;
  $("text").focus();
}
async function drop(list) {
  for (const f of list) {
    if (files.length >= 10) { toast(t("c_ten")); break; }
    if (f.size > 25 * 2 ** 20) { toast(t("c_big", f.name)); continue; }
    try {
      const url = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(f); });
      const got = await api("drop", { name: f.name, data: url.slice(url.indexOf(",") + 1) });
      files = [...files, ...got.files];
      drawFiles();
    } catch (e) { toast(e.message || t("c_failed")); }
  }
  $("text").focus();
}
const carries = e => [...e.dataTransfer?.types || []].includes("Files");
addEventListener("dragover", e => { if (carries(e)) { e.preventDefault(); $("drop").hidden = $("lab").open; } });
addEventListener("dragleave", e => { if (!e.relatedTarget) $("drop").hidden = true; });
addEventListener("drop", e => { // klasörün boyutu okunamaz, o düğmeyle eklenir
  if (!carries(e)) return;
  e.preventDefault();
  $("drop").hidden = true;
  if ($("lab").open) return;
  const items = [...e.dataTransfer.items].filter(i => !i.webkitGetAsEntry?.()?.isDirectory).map(i => i.getAsFile()).filter(Boolean);
  drop(items);
});
$("text").addEventListener("paste", e => {
  const got = [...e.clipboardData.files];
  if (got.length && !e.clipboardData.getData("text/plain")) { e.preventDefault(); drop(got); }
});
$("addfile").onclick = () => pick(false);
$("adddir").onclick = () => pick(true);
$("new").onclick = newChat;
$("menu").onclick = () => $("menu").setAttribute("aria-expanded", document.body.classList.toggle("menu"));
addEventListener("click", e => {
  if (document.body.classList.contains("menu") && !e.target.closest("aside, #menu")) document.body.classList.remove("menu");
});

/* --- dil ve ayarlar --- */
function fill(sel, list, value) {
  sel.replaceChildren(...list.map(([v, name]) => new Option(name, v)));
  sel.value = value;
}
function setText(d) {
  text = d.text;
  document.documentElement.lang = lang = d.lang;
  document.querySelectorAll("[data-t]").forEach(n => {
    const say = t(n.dataset.t), ic = n.querySelector(".ico");
    n.replaceChildren(...(ic ? [ic] : []), say);
  });
  document.querySelectorAll("[data-a]").forEach(n => { n.setAttribute("aria-label", t(n.dataset.a)); if (n.tagName !== "NAV") n.title = t(n.dataset.a); });
  $("text").title = "";
  $("text").placeholder = t("c_write");
  $("find").placeholder = t("c_find");
  $("cmds").replaceChildren(...t("cmds").split("|").map(say => {
    const b = el("button", "", say);
    b.onclick = () => { $("lab").close(); $("text").value = say; grow(); $("text").focus(); };
    return b;
  }));
  const line = (key, name) => { const [a, b] = text[key].split("{x}"), l = el("span"); l.append(a, el("b", "", name), b); return l; };
  $("credit").replaceChildren(line("credit1", "JeaxTech"), el("br"), line("credit2", "jeaxwd"));
  $("ideas").replaceChildren(...["folder", "screen", "edit", "chip"].map((ic, i) => {
    const b = el("button"), say = t("i_" + (i + 1));
    b.append(icon(ic), el("span", "", say));
    b.onclick = () => { $("text").value = say; grow(); $("text").focus(); };
    return b;
  }));
  const langs = Object.entries(d.langs), modes = ["ask", "auto", "full"].map(m => [m, t("o_" + m)]);
  fill($("lang"), langs, lang);
  fill($("reply"), [["", t("o_same")], ...langs], st.reply || "");
  fill($("mode"), modes, st.mode || "auto");
  fill($("mode2"), modes, st.mode || "auto");
  fill($("idle"), [5, 10, 30, 0].map(n => [n, n ? t("o_min", n) : t("o_never")]), st.idle ?? 10);
  $("memtext").placeholder = t("m_ph");
  drawInfo();
  drawMemory();
  drawChats();
  paint();
}
async function set(change) {
  try { await api("settings", change); } catch (e) { toast(e.message); }
  if (change.lang) setText(await api("text"));
  await refresh();
  if ($("lab").open) drawLab();
}
$("mode").onchange = $("mode2").onchange = e => set({ mode: e.target.value });
$("lang").onchange = () => set({ lang: $("lang").value });
$("reply").onchange = () => set({ reply: $("reply").value });
$("quick").onchange = () => set({ quick: $("quick").checked });
$("web").onchange = () => set({ web: $("web").checked });
$("browser").onchange = () => set({ browser: $("browser").value });
$("idle").onchange = () => set({ idle: +$("idle").value });
$("note").onchange = () => set({ note: $("note").value });
document.querySelectorAll("[name=size]").forEach(n => { n.onchange = () => set({ size: n.value }); });

const tabs = [...document.querySelectorAll("[role=tab]")];
function openTab(tab) {
  for (const n of tabs) {
    n.setAttribute("aria-selected", n === tab);
    n.tabIndex = n === tab ? 0 : -1;
    $(n.id.replace("tab", "pane")).hidden = n !== tab;
  }
}
tabs.forEach((n, i) => {
  n.setAttribute("aria-controls", n.id.replace("tab", "pane"));
  n.onclick = () => openTab(n);
  n.onkeydown = e => {
    const to = { ArrowDown: i + 1, ArrowRight: i + 1, ArrowUp: i - 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    const next = tabs[(to + tabs.length) % tabs.length];
    openTab(next);
    next.focus();
  };
});
openTab(tabs[0]);

/* --- hafıza ve ilk tanışma --- */
let mem = { facts: [] };
function memRows(box, facts, delay = 0) {
  box.replaceChildren(...facts.map((f, i) => {
    const li = el("li"), x = el("button", "icon-btn");
    x.append(icon("x"));
    x.setAttribute("aria-label", t("m_del", f.text));
    x.onclick = () => remember({ do: "del", id: f.id });
    li.style.animationDelay = i * delay + "ms";
    li.append(el("span", "", f.text), x);
    return li;
  }));
}
function drawMemory() {
  memRows($("mems"), mem.facts);
  if (!mem.facts.length) $("mems").append(el("li", "none", t("m_none")));
  $("memclear").disabled = !mem.facts.length;
}
async function remember(body) {
  try { mem = await api("memory", body); } catch (e) { return toast(e.message); }
  drawMemory();
  if ($("meet").open && !mem.running) memRows($("meetfacts"), mem.facts);
  return true;
}
$("memadd").onsubmit = async e => {
  e.preventDefault();
  const say = $("memtext").value.trim();
  if (say && await remember({ do: "add", text: say })) $("memtext").value = "";
};
$("rescan").onclick = () => { $("lab").close(); meet(); };
sureThen("memclear", () => remember({ do: "clear" }));

let meeting = false, meetImp = null;
async function meet() {
  if (meeting || $("lab").open) return;
  meeting = true;
  meetImp ||= makeImp($("meetimp"));
  const box = $("meet"), wait = ms => new Promise(r => setTimeout(r, ms)), title = t("m_title");
  if (!await remember({ do: "scan" })) return void (meeting = false);
  let gone = false;
  $("meetskip").onclick = () => { gone = true; api("memory", { do: "skip" }).catch(() => {}); box.close(); };
  $("meetgo").onclick = () => box.close();
  box.oncancel = e => { e.preventDefault(); $($("meetgo").hidden ? "meetskip" : "meetgo").click(); };
  box.classList.remove("done");
  $("meetfacts").hidden = $("meetgo").hidden = true;
  $("meetskip").hidden = $("meetsafe").hidden = $("meetbar").hidden = false;
  $("meett").textContent = reduced.matches ? title : "";
  $("meett").setAttribute("aria-label", title);
  box.showModal();
  meetImp.mood("think", 1);
  if (!reduced.matches) (async () => { for (const ch of title) { if (gone || box.classList.contains("done")) return; $("meett").textContent += ch; await wait(45); } })();
  for (let tick = 0; mem.running && !gone; tick++) {
    const say = t("m_s" + (mem.step + 1));
    if ($("meets").textContent !== say) { $("meets").textContent = say; $("meets").classList.remove("in"); void $("meets").offsetWidth; $("meets").classList.add("in"); }
    [...$("meetbar").children].forEach((n, i) => { n.className = i < mem.step ? "ok" : i === mem.step ? "now" : ""; });
    const a = tick / 2.2;
    meetImp.look(Math.sin(a), Math.sin(a * 2) * .4); // gözler ekranı tarar
    await wait(350);
    try { mem = await api("memory"); } catch (e) { toast(e.message); break; }
  }
  meeting = false;
  drawMemory();
  refresh();
  if (gone) return;
  if (!mem.facts.length) return box.close();
  box.classList.add("done");
  meetImp.mood("happy");
  meetImp.look(0, .3);
  $("meett").textContent = t("m_done");
  $("meett").removeAttribute("aria-label");
  $("meets").textContent = t("m_doneb");
  $("meetskip").hidden = $("meetsafe").hidden = $("meetbar").hidden = true;
  $("meetfacts").hidden = $("meetgo").hidden = false;
  memRows($("meetfacts"), mem.facts, 180);
  $("meetgo").focus();
}

let info = null;
async function loadInfo() {
  try { info = await api("info"); } catch (e) { return toast(e.message); }
  drawInfo();
}
function drawInfo() {
  if (!info) return;
  const title = n => n[0].toUpperCase() + n.slice(1);
  fill($("browser"), [["", t("o_default")], ...info.browsers.map(n => [n, title(n)])], info.browsers.includes(st.browser) ? st.browser : "");
  $("nchats").textContent = t("d_chats", info.chats);
  $("nshots").textContent = t("d_shots", info.shots);
  $("where").textContent = info.folder;
  $("delchats").disabled = !info.chats;
  $("delshots").disabled = !info.shots;
  const rows = [["a_version", info.version], ["a_model", st.label + (st.heretic ? " + Heretic" : "")], ["a_card", info.card || t("a_nocard")], ["a_memory", info.ram + " GB"],
    ["s_desk", t(info.desk ? "c_ready" : "c_failed")]];
  $("facts").replaceChildren(...rows.flatMap(([k, v]) => [el("dt", "", t(k)), el("dd", "", v)]));
}
function sureThen(id, what) {
  const b = $(id);
  let timer = 0;
  const calm = () => { clearTimeout(timer); timer = 0; b.classList.remove("sure"); b.textContent = t(b.dataset.t); };
  b.onclick = async () => {
    if (!timer) {
      b.classList.add("sure");
      b.textContent = t("c_sure");
      timer = setTimeout(calm, 4000);
      return;
    }
    calm();
    if (typeof what === "function") return what();
    try { await api("clean", { what }); } catch (e) { return toast(e.message); }
    if (what === "chats") newChat();
    await refresh();
    loadInfo();
  };
}
sureThen("delchats", "chats");
sureThen("delshots", "shots");
$("folder").onclick = () => api("folder", {}).catch(e => toast(e.message));
$("useh").onchange = () => { $("useh").disabled = true; set({ heretic: $("useh").checked }); };

let labTimer = 0;
async function drawLab() {
  let h;
  try { h = await api("heretic"); } catch (e) { return toast(e.message); }
  const s = h.status, run = s.running;
  $("mode2").value = st.mode;
  $("reply").value = st.reply;
  $("quick").checked = st.quick;
  $("web").checked = st.web;
  $("idle").value = st.idle;
  if (document.activeElement !== $("note")) $("note").value = st.note;
  document.querySelectorAll("[name=size]").forEach(n => { n.checked = n.value === st.size; });
  $("useh").checked = st.heretic;
  $("useh").disabled = !h.done || run || streaming || st.engine === "loading";
  $("hnote").textContent = t(h.done ? "o_hnote" : "o_hnone");
  $("makenote").textContent = t("o_makenote", h.size) + (h.heavy ? " " + t("o_heavy") : "");
  if (run) $("make").open = true;
  $("hstart").hidden = run;
  $("trials").disabled = run;
  $("hstop").hidden = !run;
  $("hbar").hidden = !run;
  $("hbar").firstElementChild.style.width = s.pct + "%";
  $("hphase").className = s.error ? "bad" : "";
  $("hphase").textContent = s.error || (run ? `${s.phase}, %${s.pct}` : s.done ? t("o_done") : "");
  $("hlog").hidden = !s.log.length;
  const log = s.log.join("\n"), box = $("hlog");
  if (box.textContent !== log) { box.textContent = log; box.scrollTop = 1e9; }
}
$("settings").onclick = () => { drawLab(); loadInfo(); $("lab").showModal(); labTimer = setInterval(drawLab, 1500); };
$("lab").onclose = () => { clearInterval(labTimer); api("wake", {}).catch(() => {}); };
$("labx").onclick = () => $("lab").close();
$("lab").onclick = e => { if (e.target === $("lab")) $("lab").close(); };
$("hstart").onclick = async () => {
  try { await api("heretic", { trials: +$("trials").value || 12 }); } catch (e) { toast(e.message); }
  drawLab();
  refresh();
};
$("hstop").onclick = () => api("heretic", { cancel: true }).then(drawLab, e => toast(e.message));

api("text").then(d => { setText(d); refresh().then(() => setText(d)); $("text").focus(); }, e => toast(e.message));
