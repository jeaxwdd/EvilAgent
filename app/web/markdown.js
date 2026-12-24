/* Küçük markdown çizici. innerHTML kullanmaz: model ya da dosya metni sayfaya kod sokamaz. */
function inline(parent, text) {
  const re = /`([^`\n]+)`|\*\*([^*\n]+)\*\*|\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)/g;
  let at = 0, m;
  while ((m = re.exec(text))) {
    parent.append(text.slice(at, m.index));
    if (m[1] != null) parent.append(el("code", "", m[1]));
    else if (m[2] != null) parent.append(el("strong", "", m[2]));
    else {
      const a = el("a", "", m[3]);
      a.href = m[4]; a.target = "_blank"; a.rel = "noreferrer noopener"; a.title = m[4];
      parent.append(a);
    }
    at = re.lastIndex;
  }
  parent.append(text.slice(at));
}

const KEYWORDS = new Set(("abstract and as async await begin break case catch class const continue def default del delete do elif else end enum except export extends " +
  "false False final finally fn for foreach from func function global if impl implements import in include instanceof interface is lambda let local match " +
  "namespace new nil None not null of or package param pass print private protected public raise return select self static struct super switch then this throw " +
  "true True try type typeof using var void where while with yield SELECT FROM WHERE INSERT INTO UPDATE DELETE CREATE TABLE JOIN ON AND OR NOT NULL int float double string bool char").split(" "));
const TOKENS = [
  /("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)/,
  /(\b\d[\w.]*\b)/,
  /([A-Za-z_$][\w$]*)(?=(\s*\()?)/,
].map(r => r.source).join("|");
/* Dilden bağımsız, basit renklendirme: yorum, metin, sayı, anahtar sözcük, işlev */
function paintCode(root, code, lang) {
  if (code.length > 40000 || /^(text|txt|metin|)$/i.test(lang)) return root.append(code);
  const slash = /^(js|javascript|ts|typescript|java|c|cpp|cs|csharp|go|rust|css|html|xml|json|jsonc|swift|kotlin|php)$/i.test(lang);
  const comment = slash ? /(\/\/[^\n]*|\/\*[\s\S]*?\*\/|<!--[\s\S]*?-->)/ : /(#[^\n]*)/;
  const re = new RegExp(comment.source + "|" + TOKENS, "g");
  let at = 0, m;
  while ((m = re.exec(code))) {
    const cls = m[1] ? "t-c" : m[2] ? "t-s" : m[3] ? "t-n" : KEYWORDS.has(m[4]) ? "t-k" : m[5] ? "t-f" : "";
    if (!cls) continue;
    root.append(code.slice(at, m.index), el("span", cls, m[0]));
    at = m.index + m[0].length;
  }
  root.append(code.slice(at));
}

function copyButton(get) {
  const b = el("button"), label = el("span", "", t("c_copy"));
  b.type = "button";
  b.append(icon("copy"), label);
  b.onclick = async () => {
    try { await navigator.clipboard.writeText(get()); label.textContent = t("c_copied"); b.firstChild.replaceWith(icon("check")); }
    catch { label.textContent = t("c_failed"); }
    setTimeout(() => { label.textContent = t("c_copy"); b.firstChild.replaceWith(icon("copy")); }, 1500);
  };
  return b;
}

function codeBlock(lang, code) {
  const box = el("div", "code"), head = el("div", "codehead"), pre = el("pre"), c = el("code");
  head.append(el("span", "", lang || "metin"), copyButton(() => code));
  paintCode(c, code, lang);
  pre.append(c);
  box.append(head, pre);
  return box;
}

function markdown(root, src) {
  const lines = src.split("\n"), out = document.createDocumentFragment();
  let para = [], list = null;
  const flush = () => {
    if (para.length) { const p = el("p"); inline(p, para.join("\n")); out.append(p); para = []; }
    list = null;
  };
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    let m;
    if ((m = l.match(/^\s*```\s*([\w+#.-]*)/))) {
      flush();
      const code = [];
      while (++i < lines.length && !/^\s*```\s*$/.test(lines[i])) code.push(lines[i]);
      out.append(codeBlock(m[1], code.join("\n")));
    } else if ((m = l.match(/^(#{1,4})\s+(.*)/))) {
      flush();
      const h = el("h" + Math.min(6, m[1].length + 2)); inline(h, m[2]); out.append(h);
    } else if ((m = l.match(/^\s*(?:([-*+])|(\d+)[.)])\s+(.*)/))) {
      const tag = m[1] ? "UL" : "OL";
      if (!list || list.tagName !== tag) {
        flush();
        list = el(tag.toLowerCase());
        if (m[2]) list.start = +m[2];
        out.append(list);
      }
      const li = el("li"); inline(li, m[3]); list.append(li);
    } else if (/^\s*\|.*\|\s*$/.test(l) && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1] || "")) {
      flush();
      const wrap = el("div", "tablewrap"), t = el("table");
      const row = (s, tag) => {
        const tr = el("tr");
        s.trim().slice(1, -1).split("|").forEach(c => { const td = el(tag); inline(td, c.trim()); tr.append(td); });
        t.append(tr);
      };
      row(l, "th"); i++;
      while (/^\s*\|.*\|\s*$/.test(lines[i + 1] || "")) row(lines[++i], "td");
      wrap.append(t); out.append(wrap);
    } else if (!l.trim()) flush();
    else { if (list) flush(); para.push(l); }
  }
  flush();
  root.replaceChildren(out);
}
