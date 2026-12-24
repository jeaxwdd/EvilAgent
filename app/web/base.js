const $ = id => document.getElementById(id);

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}

const ICONS = {
  plus: "M12 5v14M5 12h14", trash: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5",
  mic: "M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3M5.500 11a6.500 6.500 0 0 0 13 0M12 17.500V21M9 21h6",
  file: "M14 3H6v18h12V7zM14 3v4h4M9 12h6M9 16h6", folder: "M3 6h6l2 3h10v10H3z",
  up: "M12 19V5M5 12l7-7 7 7", down: "M12 5v14M5 12l7 7 7-7", stop: "M7 7h10v10H7z",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14M20 20l-4-4", terminal: "M4 5h16v14H4zM8 10l3 2-3 3M13 15h3",
  edit: "M4 20l1-5L16 4l4 4L9 19zM14 6l4 4", open: "M14 4h6v6M20 4l-9 9M18 14v6H4V6h6",
  screen: "M3 5h18v11H3zM9 20h6M12 16v4", pointer: "M6 4l12 8-5 1 3 6-3 1-2-6-5 4z", keys: "M3 7h18v10H3zM7 11h.01M11 11h.01M15 11h.01M8 14h8",
  chip: "M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4",
  copy: "M9 9h11v11H9zM5 15H4V4h11v1", check: "M5 13l4 4L19 7", x: "M6 6l12 12M18 6L6 18",
  menu: "M4 7h16M4 12h16M4 17h16", flame: "M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-2 1-4 2-5 0 2 1 3 2 3 1-3 0-6 2-9",
  shield: "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6zM9 12l2 2 4-4", face: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M8.500 10v.01M15.500 10v.01M8 14c2 3 6 3 8 0",
  engine: "M13 3L5 14h6l-1 7 8-11h-6z", brain: "M12 5a3 3 0 0 0-6 1 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 2zM12 5a3 3 0 0 1 6 1 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 2z",
  again: "M20 11a8 8 0 1 0-2.300 6M20 4v7h-7", sound: "M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6M18.500 6.500a8 8 0 0 1 0 11", save: "M12 4v11M7 10l5 5 5-5M5 20h14", bolt: "M13 3L5 14h6l-1 7 8-11h-6z",
  user: "M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4.500 21c.5-4.500 3.500-7 7.500-7s7 2.500 7.500 7",
  desk: "M3 5h18v11H3zM9 20h6M12 16v4", play: "M7 4l12 8-12 8z", chev: "M9 6l6 6-6 6",
};
function icon(name) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("aria-hidden", "true");
  s.classList.add("ico");
  const p = document.createElementNS(s.namespaceURI, "path");
  p.setAttribute("d", ICONS[name]);
  s.append(p);
  return s;
}
document.querySelectorAll("[data-icon]").forEach(n => n.prepend(icon(n.dataset.icon)));

async function api(path, body) {
  let r;
  try {
    r = await fetch("/api/" + path, body === undefined ? {} : { method: "POST", headers: { "X-EA": "1" }, body: JSON.stringify(body) });
  } catch {
    throw new Error(t("c_cut") || "Connection lost.");
  }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || t("c_failed"));
  return j;
}

const reduced = matchMedia("(prefers-reduced-motion: reduce)");

/* Karakteri çizer. mood: sleep, idle, think, ask, happy, sad */
function makeImp(svg) {
  const u = svg.id;
  svg.setAttribute("viewBox", "0 0 240 216");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("imp");
  const eye = (cx, s) => `<clipPath id="${u}c${cx}"><path d="M${cx - 40 * s} 86 L${cx + 40 * s} 118 V160 H${cx - 40 * s}Z"/></clipPath>
    <g class="eye"><g clip-path="url(#${u}c${cx})"><ellipse cx="${cx}" cy="123" rx="31" ry="28" fill="url(#${u}e)"/>
    <g class="pupil"><ellipse cx="${cx + 4 * s}" cy="128" rx="8" ry="16" fill="#2a0d24"/><circle cx="${cx + 1 + 4 * s}" cy="120" r="3" fill="#fff6d2"/></g></g></g>
    <path class="shut" d="M${cx - 27} 128 Q${cx} 146 ${cx + 27} 128"/>`;
  svg.innerHTML = `<defs>
      <linearGradient id="${u}h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c2418f"/><stop offset=".55" stop-color="#8a2a78"/><stop offset="1" stop-color="#561a5a"/></linearGradient>
      <linearGradient id="${u}n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe9b0"/><stop offset="1" stop-color="#e08a4a"/></linearGradient>
      <radialGradient id="${u}e" cy=".7"><stop offset="0" stop-color="#fff08a"/><stop offset="1" stop-color="#ffc52e"/></radialGradient>
    </defs><g class="body">
      <path class="horn l" d="M54 84 C28 66 20 34 32 6 C42 34 64 46 98 52Z" fill="url(#${u}n)"/>
      <path class="horn r" d="M186 84 C212 66 220 34 208 6 C198 34 176 46 142 52Z" fill="url(#${u}n)"/>
      <path d="M120 42 C182 42 216 80 216 130 C216 184 176 208 120 208 C64 208 24 184 24 130 C24 80 58 42 120 42Z" fill="url(#${u}h)"/>
      <path d="M52 86 C68 60 92 52 120 52 C148 52 172 60 188 86" fill="none" stroke="#ff9fd0" stroke-opacity=".45" stroke-width="5" stroke-linecap="round"/>
      <ellipse class="cheek" cx="52" cy="158" rx="14" ry="8" fill="#ff7aa8"/><ellipse class="cheek" cx="188" cy="158" rx="14" ry="8" fill="#ff7aa8"/>
      ${eye(80, 1)}${eye(160, -1)}
      <path class="mouth" d="M94 170 Q122 186 152 164 Q122 190 94 170" fill="#2a0d24" stroke="#2a0d24" stroke-width="5" stroke-linejoin="round"/>
      <path class="fang" d="M134 172 L146 167 L142 183Z" fill="#fff6e6"/>
    </g>`;
  let open = 1;
  const ctl = {
    mood(m, o = m === "sleep" ? 0 : m === "ask" ? 1.12 : m === "think" ? .72 : m === "sad" ? .6 : 1) {
      open = o;
      if (svg.dataset.mood !== m) svg.dataset.mood = m;
      svg.style.setProperty("--open", Math.max(o, .05));
      svg.classList.toggle("closed", o < .05);
    },
    look(x, y) { svg.style.setProperty("--x", x * 13 + "px"); svg.style.setProperty("--y", y * 8 + "px"); },
  };
  svg.addEventListener("dblclick", () => { // kafasına çift tıklanınca kızar
    svg.classList.remove("angry");
    void svg.getBoundingClientRect();
    svg.classList.add("angry");
    clearTimeout(ctl.calm);
    ctl.calm = setTimeout(() => svg.classList.remove("angry"), 1700);
  });
  setInterval(() => {
    if (open < .3 || document.hidden || reduced.matches) return;
    svg.classList.add("blink");
    setTimeout(() => svg.classList.remove("blink"), 110);
  }, 4700);
  return ctl;
}

/* İmleci izler */
function follow(svg, ctl, allowed) {
  addEventListener("pointermove", e => {
    if (!allowed()) return;
    const r = svg.getBoundingClientRect(), c = v => Math.max(-1, Math.min(1, v));
    if (r.width) ctl.look(c((e.clientX - r.x - r.width / 2) / 320), c((e.clientY - r.y - r.height / 2) / 260));
  }, { passive: true });
}

/* Pencere kapanınca program da kapansın */
const signal = (name, more) => fetch("/api/" + name, { method: "POST", headers: { "X-EA": "1" }, body: "{}", ...more }).catch(() => {});
signal("ping");
setInterval(() => signal("ping"), 4000);
addEventListener("visibilitychange", () => document.hidden || signal("ping"));
addEventListener("pagehide", () => signal("bye", { keepalive: true }));
