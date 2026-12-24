const imp = makeImp($("imp"));
const icons = { check: "shield", hf: "face", engine: "engine", model: "brain", desk: "screen", heretic: "flame", shortcut: "desk", test: "play" };
let text = {}, lang = "en";
const t = (key, x = "") => (text[key] || "").replace("{x}", x);
let phase = "idle", spoken = "", pct = 0, rate = null;
imp.mood("sleep");
follow($("imp"), imp, () => phase !== "running");

const num = (n, d = 1) => ["en", "zh", "ja"].includes(lang) ? n.toFixed(d) : n.toFixed(d).replace(".", ",");
function speed(s) { // son ~12 saniyenin ortalaması
  const now = performance.now();
  if (!s.total || s.total < 5e7) return (rate = null, "");
  if (!rate || rate.id !== s.id + s.total || s.got < rate.p.at(-1)[1]) rate = { id: s.id + s.total, p: [] };
  rate.p.push([now, s.got]);
  while (rate.p.length > 2 && now - rate.p[0][0] > 12000) rate.p.shift();
  const [t, g] = rate.p[0], bps = (s.got - g) / ((now - t) / 1000);
  if (now - t < 3000 || !(bps > 1e4)) return "";
  const left = (s.total - s.got) / bps;
  return `${num(bps / 1e6)} MB/s, ${left > 90 ? t("minutes", Math.round(left / 60)) : t("minute")}`;
}

function render(s) {
  phase = s.phase;
  const total = s.steps.reduce((a, x) => a + x.weight, 0);
  pct = s.steps.reduce((a, x) => a + x.weight * (["done", "warn"].includes(x.status) ? 1 : x.pct || 0), 0) / total;
  s.steps.forEach((x, i) => {
    let li = $("steps").children[i];
    if (!li) {
      li = el("li");
      const dot = el("span", "dot");
      dot.append(icon(icons[x.id]));
      li.append(dot, el("b"), el("span"));
      $("steps").append(li);
    }
    if (li.className !== x.status) {
      li.className = x.status;
      li.firstChild.replaceChildren(icon(x.status === "done" ? "check" : x.status === "fail" || x.status === "warn" ? "x" : icons[x.id]));
    }
    if (li.children[1].textContent !== x.title) li.children[1].textContent = x.title;
    if (li.lastChild.textContent !== x.note) li.lastChild.textContent = x.note;
  });
  const cur = s.steps.find(x => x.status === "run"), bad = s.steps.filter(x => x.status === "warn").map(x => x.title).join(", ");
  const running = phase === "running", failed = phase === "failed", done = phase === "done";
  document.body.style.setProperty("--p", pct);
  document.body.classList.toggle("done", done);
  document.body.classList.toggle("failed", failed);
  $("meter").hidden = !running;
  $("meter").setAttribute("aria-valuenow", Math.round(pct * 100));
  $("go").hidden = running;
  $("go").textContent = t(done ? "open" : failed ? "retry" : "go");
  if (done) imp.mood("happy");
  else if (failed) imp.mood("sad");
  else if (running) { imp.mood(pct < .5 ? "sleep" : "idle", .1 + pct * .85); imp.look(pct * 1.6 - .8, .5); }
  else imp.mood("sleep");
  const title = done ? t("awake") : failed ? t("stopped") : running ? t("waking", Math.round(pct * 100)) : t("asleep");
  $("title").textContent = title;
  $("langbox").hidden = phase !== "idle";
  if (phase === "idle") {
    $("lead").textContent = t("lead", s.gb);
    $("lead").className = "";
  } else {
    const said = done && s.reply && !bad;
    $("lead").textContent = said ? s.reply : done ? (bad ? t("partial", bad) : t("finished"))
      : failed ? s.error : (cur && speed(cur)) || t("keep");
    $("lead").className = failed ? "bad" : said ? "said" : "";
  }
  const say = failed ? s.error : done ? title : cur ? cur.title : "";
  if (say !== spoken) $("live").textContent = spoken = say;
}

async function tick() {
  try { render(await api("state")); }
  catch (e) { $("lead").textContent = e.message; $("lead").className = "bad"; }
  setTimeout(tick, phase === "running" ? 500 : 2000);
}

$("go").onclick = async () => {
  $("go").disabled = true;
  try {
    if (phase === "done") {
      await api("launch", {});
      setTimeout(() => close(), 1500);
    } else {
      await api("start", {});
      render(await api("state"));
    }
  } catch (e) { $("lead").textContent = e.message; $("lead").className = "bad"; }
  $("go").disabled = false;
};

/* Kıvılcımlar: sayısı ilerlemeyle artar, saniyede 30 kare */
const cv = $("embers"), g = cv.getContext("2d");
const bits = Array.from({ length: 70 }, () => ({ x: Math.random(), y: Math.random(), r: 1 + Math.random() * 2.6, v: .04 + Math.random() * .1, w: Math.random() * 6.3 }));
const fit = () => { cv.width = innerWidth; cv.height = innerHeight; };
addEventListener("resize", fit);
fit();
let before = 0;
function draw(t) {
  requestAnimationFrame(draw);
  if (t - before < 33 || document.hidden) return;
  const dt = Math.min(t - before, 100) / 1000;
  before = t;
  g.clearRect(0, 0, cv.width, cv.height);
  const n = phase === "failed" ? 0 : phase === "idle" ? 8 : Math.round(12 + pct * 58);
  for (let i = 0; i < n; i++) {
    const b = bits[i];
    b.y -= b.v * dt * (.6 + pct);
    if (b.y < -.02) { b.y = 1.02; b.x = Math.random(); }
    g.globalAlpha = Math.min(1, b.y * 1.6) * .8;
    g.fillStyle = i % 3 ? "#ffb347" : "#ff6b6b";
    g.beginPath();
    g.arc((b.x + Math.sin(t / 1400 + b.w) * .012) * cv.width, b.y * cv.height, b.r, 0, 7);
    g.fill();
  }
}
if (!reduced.matches) requestAnimationFrame(draw);

/* Dil: İsimler <b> içinde, geri kalanı çeviri */
function credit(key, name) {
  const [a, b] = text[key].split("{x}"), line = el("span");
  line.append(a, el("b", "", name), b);
  return line;
}
function setText(d) {
  text = d.text; lang = d.lang;
  document.documentElement.lang = lang;
  document.title = t("window");
  $("langname").textContent = t("language");
  $("credit").replaceChildren(credit("credit1", "JeaxTech"), el("br"), credit("credit2", "jeaxwd"));
  if (!$("lang").options.length) for (const [k, v] of Object.entries(d.langs)) $("lang").add(new Option(v, k));
  $("lang").value = lang;
}
$("lang").onchange = async () => {
  try { setText(await api("lang", { lang: $("lang").value })); render(await api("state")); }
  catch (e) { $("lead").textContent = e.message; $("lead").className = "bad"; }
};
api("text").then(d => { setText(d); $("go").disabled = false; tick(); });
