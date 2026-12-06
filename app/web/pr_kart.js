// Evrensel hover mini bilgi kartlari: GitHub PR (+ kisa "PR #37"), Issue, proje dosya/klasor (.yol-link)
// ve dis web linklerinin uzerine gelince yuzen onizleme karti acar.
import { $, api, durum } from "./ortak.js";
import { kacir } from "./md.js";
import { ikon } from "./ikonlar.js";
import { t } from "./i18n.js";

const PR_URL = /^https:\/\/github\.com\/([\w.-]+\/[\w.-]+)\/pull\/(\d+)\/?$/;
const ISSUE_URL = /^https:\/\/github\.com\/([\w.-]+\/[\w.-]+)\/issues\/(\d+)\/?$/;
const KISA_PR = /\bPR\s+#(\d{1,6})\b/g;
const LOGIN = /^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$/;

const onbellek = new Map(); // anahtar -> Promise<veri|null>
const getir = (anahtar, yol) => {
  if (!onbellek.has(anahtar)) {
    onbellek.set(anahtar, api(yol).catch(() => null));
  }
  return onbellek.get(anahtar);
};

const PR_DURUM = { OPEN: ["Open", "acik"], MERGED: ["Merged", "birlesti"], CLOSED: ["Closed", "kapali"] };
const ISSUE_DURUM = { OPEN: ["Open", "acik"], CLOSED: ["Closed", "kapali"] };

export function goreli(iso) {
  if (!iso) return "";
  const sn = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (sn < 60) return t("az önce");
  if (sn < 3600) return `${Math.floor(sn / 60)} ${t("dk önce")}`;
  if (sn < 86400) return `${Math.floor(sn / 3600)} ${t("sa önce")}`;
  return `${Math.floor(sn / 86400)} ${t("gün önce")}`;
}

function boyutMetin(b) {
  const n = Number(b || 0);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function avatarHtml(login) {
  if (!login || !LOGIN.test(login)) return "";
  const l = kacir(login);
  return `<img class="hk-avatar" src="https://github.com/${l}.png?size=40" alt="" loading="lazy" onerror="this.style.display='none'">`;
}

function prKartHtml(p, repo) {
  const [ad, sinif] = p.isDraft ? ["Draft", "taslak"] : PR_DURUM[p.state] || [p.state || "Open", ""];
  const login = p.author?.login || "";
  const parcalar = [];
  if (login) parcalar.push(`<span class="hk-yazar">${avatarHtml(login)}${kacir(login)}</span>`);
  if (p.createdAt) parcalar.push(kacir(goreli(p.createdAt)));
  if (p.additions != null || p.deletions != null) {
    parcalar.push(`<span class="hk-fark"><span class="arti">+${Number(p.additions || 0)}</span> <span class="eksi">-${Number(p.deletions || 0)}</span></span>`);
  }
  if (p.changedFiles != null) parcalar.push(`${Number(p.changedFiles)} ${kacir(t("dosya"))}`);
  return `<div class="hk-baslik">${kacir(p.title || `#${p.number}`)}</div>
    <div class="hk-alt">${kacir(repo)} #${Number(p.number)}</div>
    <div class="hk-meta">${parcalar.join('<span class="hk-nokta">·</span>')}</div>
    <div class="hk-etiketler"><span class="pr-durum ${sinif}">${ikon("pr")}${kacir(ad)}</span></div>`;
}

function issueKartHtml(i, repo) {
  const [ad, sinif] = ISSUE_DURUM[i.state] || [i.state || "Open", ""];
  const login = i.author?.login || "";
  const parcalar = [];
  if (login) parcalar.push(`<span class="hk-yazar">${avatarHtml(login)}${kacir(login)}</span>`);
  if (i.createdAt) parcalar.push(kacir(goreli(i.createdAt)));
  if (i.commentCount != null) parcalar.push(`${Number(i.commentCount)} ${kacir(t("yorum"))}`);
  const etiketler = (i.labels || []).slice(0, 3).map((l) => `<span class="rozet">${kacir(l.name || "")}</span>`).join("");
  return `<div class="hk-baslik">${kacir(i.title || `#${i.number}`)}</div>
    <div class="hk-alt">${kacir(repo)} #${Number(i.number)}</div>
    <div class="hk-meta">${parcalar.join('<span class="hk-nokta">·</span>')}</div>
    <div class="hk-etiketler"><span class="pr-durum ${sinif}">${kacir(ad)}</span>${etiketler}</div>`;
}

function dosyaKartHtml(d, hamYol) {
  if (!d || d.hata) {
    return `<div class="hk-baslik">${ikon("dosya")}<span>${kacir(hamYol)}</span></div>
      <div class="hk-alt">${kacir(d?.hata || t("Önizleme alınamadı."))}</div>`;
  }
  if (d.tur === "klasor") {
    const liste = (d.ogeler || []).map((o) => `<div>${kacir(o)}</div>`).join("");
    return `<div class="hk-baslik">${ikon("klasor")}<span>${kacir(d.ad)}</span><span class="rozet">${Number(d.oge_sayisi || 0)} ${kacir(t("öğe"))}</span></div>
      <div class="hk-alt hk-yol">${kacir(d.yol)}</div>
      ${liste ? `<pre class="hk-kod">${liste}</pre>` : ""}
      <div class="hk-ipucu">${kacir(t("Açmak için tıkla"))}</div>`;
  }
  const meta = [];
  if (d.boyut != null) meta.push(boyutMetin(d.boyut));
  if (d.satir_sayisi) meta.push(`${Number(d.satir_sayisi)} ${kacir(t("satır"))}`);
  if (d.satir_hedef) meta.push(`:${Number(d.satir_hedef)}`);
  if (d.guncelleme) meta.push(kacir(goreli(d.guncelleme)));
  return `<div class="hk-baslik">${ikon("dosya")}<span>${kacir(d.ad)}</span>${d.uzanti ? `<span class="rozet">${kacir(d.uzanti)}</span>` : ""}</div>
    <div class="hk-alt hk-yol">${kacir(d.yol)}</div>
    <div class="hk-meta">${meta.join('<span class="hk-nokta">·</span>')}</div>
    ${d.onizleme ? `<pre class="hk-kod">${kacir(d.onizleme)}</pre>` : ""}
    <div class="hk-ipucu">${kacir(t("Açmak için tıkla"))}</div>`;
}

function linkKartHtml(l, hamUrl) {
  const host = l?.site || l?.host || "";
  const baslik = l?.baslik || host || hamUrl;
  const aciklama = l?.aciklama || (l?.ag_kapali ? t("Ağ erişimi kapalı; yalnız adres gösteriliyor.") : "");
  return `<div class="hk-alt hk-site">${ikon("dunya")}<span>${kacir(host)}</span></div>
    <div class="hk-baslik">${kacir(baslik)}</div>
    ${aciklama ? `<div class="hk-aciklama">${kacir(aciklama)}</div>` : ""}
    <div class="hk-alt hk-yol">${kacir(l?.url || hamUrl)}</div>`;
}

function prCipYap(a, repo, no) {
  a.classList.add("pr-cip");
  a.dataset.pr = "1";
  const ayniRepo = durum.projeRepo && durum.projeRepo.toLowerCase() === repo.toLowerCase();
  a.innerHTML = `${ikon("pr")}<span>${ayniRepo ? `#${no}` : `${kacir(repo)}#${no}`}</span>`;
  a.removeAttribute("title");
}

function issueCipYap(a, repo, no) {
  a.classList.add("issue-cip");
  a.dataset.issue = "1";
  const ayniRepo = durum.projeRepo && durum.projeRepo.toLowerCase() === repo.toLowerCase();
  a.innerHTML = `<span class="issue-nokta">●</span><span>${ayniRepo ? `#${no}` : `${kacir(repo)}#${no}`}</span>`;
  a.removeAttribute("title");
}

// Aktif proje GitHub reposu biliniyorsa duz metindeki "PR #37" ifadelerini kisa PR cipine cevirir
function kisaPrleriDonustur(mdKok) {
  const repo = durum.projeRepo || "";
  if (!repo) return;
  const yuruyucu = document.createTreeWalker(mdKok, NodeFilter.SHOW_TEXT, {
    acceptNode(n) {
      if (!n.nodeValue || !n.nodeValue.includes("#")) return NodeFilter.FILTER_REJECT;
      const p = n.parentElement;
      if (!p || p.closest("a, code, pre, .yol-link")) return NodeFilter.FILTER_REJECT;
      return KISA_PR.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
    },
  });
  const dugumler = [];
  for (let n = yuruyucu.nextNode(); n; n = yuruyucu.nextNode()) dugumler.push(n);
  for (const n of dugumler) {
    KISA_PR.lastIndex = 0;
    const metin = n.nodeValue;
    const frag = document.createDocumentFragment();
    let son = 0;
    for (const m of metin.matchAll(KISA_PR)) {
      const bas = m.index ?? 0;
      if (bas > son) frag.append(metin.slice(son, bas));
      const no = m[1];
      const a = document.createElement("a");
      a.href = `https://github.com/${repo}/pull/${no}`;
      a.target = "_blank";
      a.rel = "noopener";
      prCipYap(a, repo, no);
      frag.append("PR ", a);
      son = bas + m[0].length;
    }
    if (son < metin.length) frag.append(metin.slice(son));
    n.replaceWith(frag);
  }
}

function baglantilariTara(kap) {
  kap.querySelectorAll('.md a[href^="https://github.com/"]:not([data-pr]):not([data-issue])').forEach((a) => {
    const href = a.getAttribute("href") || "";
    const pm = PR_URL.exec(href);
    if (pm) { prCipYap(a, pm[1], pm[2]); return; }
    const im = ISSUE_URL.exec(href);
    if (im) issueCipYap(a, im[1], im[2]);
  });
  kap.querySelectorAll(".md").forEach(kisaPrleriDonustur);
}

// ---- Ortak yuzen hover karti ----
let kartEl = null;
let acTimer = 0;
let kapatTimer = 0;
let aktifHedef = null;
let istekNo = 0;

function kartOlustur() {
  if (kartEl) return kartEl;
  kartEl = document.createElement("div");
  kartEl.id = "hover-kart";
  kartEl.className = "hover-kart";
  kartEl.setAttribute("role", "tooltip");
  kartEl.hidden = true;
  kartEl.addEventListener("mouseenter", () => clearTimeout(kapatTimer));
  kartEl.addEventListener("mouseleave", () => kapatPlanla());
  document.body.append(kartEl);
  return kartEl;
}

function konumla(hedef) {
  const el = kartOlustur();
  const r = hedef.getBoundingClientRect();
  const w = el.offsetWidth || 340;
  const h = el.offsetHeight || 120;
  const bosluk = 8;
  let ust = r.bottom + bosluk;
  if (ust + h > window.innerHeight - 12 && r.top - h - bosluk > 12) {
    ust = r.top - h - bosluk;
  }
  let sol = r.left;
  if (sol + w > window.innerWidth - 12) sol = window.innerWidth - w - 12;
  if (sol < 12) sol = 12;
  el.style.top = `${Math.round(ust)}px`;
  el.style.left = `${Math.round(sol)}px`;
}

function gizle() {
  clearTimeout(acTimer);
  clearTimeout(kapatTimer);
  aktifHedef = null;
  if (kartEl) kartEl.hidden = true;
}

function kapatPlanla() {
  clearTimeout(acTimer);
  clearTimeout(kapatTimer);
  kapatTimer = setTimeout(gizle, 170);
}

async function goster(hedef) {
  const el = kartOlustur();
  aktifHedef = hedef;
  const no = ++istekNo;
  el.innerHTML = `<div class="hk-yukleniyor">${kacir(t("Yükleniyor…"))}</div>`;
  el.hidden = false;
  konumla(hedef);

  let html = "";
  if (hedef.classList.contains("yol-link")) {
    const yol = hedef.dataset.yol || hedef.textContent.trim();
    const d = await getir(`dosya:${yol}`, `/api/onizleme/dosya?yol=${encodeURIComponent(yol)}`);
    html = dosyaKartHtml(d, yol);
  } else if (hedef.matches("a[href]")) {
    const url = hedef.href.replace(/\/$/, "");
    const pm = PR_URL.exec(url);
    const im = ISSUE_URL.exec(url);
    if (pm) {
      const p = await getir(`pr:${url}`, `/api/github/pr?url=${encodeURIComponent(url)}`);
      html = p?.number ? prKartHtml(p, pm[1]) : linkKartHtml({ url, host: "github.com", baslik: `${pm[1]} #${pm[2]}` }, url);
    } else if (im) {
      const i = await getir(`issue:${url}`, `/api/github/issue?url=${encodeURIComponent(url)}`);
      html = i?.number ? issueKartHtml(i, im[1]) : linkKartHtml({ url, host: "github.com", baslik: `${im[1]} #${im[2]}` }, url);
    } else {
      const l = await getir(`link:${url}`, `/api/onizleme/link?url=${encodeURIComponent(url)}`);
      html = linkKartHtml(l, url);
    }
  }
  if (no !== istekNo || aktifHedef !== hedef || !hedef.isConnected) return;
  el.innerHTML = html;
  konumla(hedef);
}

function hedefBul(node) {
  if (!node || !node.closest) return null;
  return node.closest('.md .yol-link, .md a[href^="http://"], .md a[href^="https://"]');
}

let kuruldu = false;
let bekleyen = 0;
export function prKartlariKur() {
  const kap = $("#mesajlar");
  if (!kap || kuruldu) return;
  kuruldu = true;
  const tara = () => { bekleyen = 0; baglantilariTara(kap); };
  new MutationObserver(() => { if (!bekleyen) bekleyen = setTimeout(tara, 120); }).observe(kap, { childList: true, subtree: true });

  kap.addEventListener("mouseover", (e) => {
    const h = hedefBul(e.target);
    if (!h) return;
    clearTimeout(kapatTimer);
    if (aktifHedef === h && kartEl && !kartEl.hidden) return;
    clearTimeout(acTimer);
    acTimer = setTimeout(() => goster(h), 200);
  });
  kap.addEventListener("mouseout", (e) => {
    const h = hedefBul(e.target);
    if (!h) return;
    if (e.relatedTarget && (h.contains(e.relatedTarget) || kartEl?.contains(e.relatedTarget))) return;
    kapatPlanla();
  });
  kap.addEventListener("focusin", (e) => {
    const h = hedefBul(e.target);
    if (!h) return;
    clearTimeout(kapatTimer);
    clearTimeout(acTimer);
    acTimer = setTimeout(() => goster(h), 250);
  });
  kap.addEventListener("focusout", () => kapatPlanla());
  kap.addEventListener("scroll", gizle, { passive: true });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") gizle(); });
}
