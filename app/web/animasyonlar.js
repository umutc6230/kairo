// Kairo mikro-animasyon katmani (01-12):
// 01 Yasayan baykus maskotu | 02 Canli token/MTP nabiz grafigi | 03 Baglamsal dusunme kuresi
// 04 Dikte/ses dalga gorsellestirici | 05 Mikro-kutlama parcaciklari | 06 Enerji kenarlikli yazma kutusu
// 07 Sivi dolumlu baglam halkasi | 08 Kopyala/Sabitle/Gonder yayli tepkiler | 09 Arac satiri shimmer+tik
// 10 Model vites gecis hapi | 11 Gunes<->Ay tema morfu | 12 Spotlight + miknatisli oneri cipleri
import { $, api, durum } from "./ortak.js";
import { t } from "./i18n.js";

const hareketAzaltildi = () =>
  document.documentElement.dataset.hareket === "azalt" ||
  window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

// ---- 05. Mikro-kutlama Canvas Parcaciklari ----
let kutlaCanvas = null;
let kutlaCtx = null;
let parcaciklar = [];
let kutlaCalisiyor = false;
const PALET = ["#2bb6a8", "#e07a4f", "#f2b24c", "#4fd27e", "#7aa2f7", "#bd93f9"];

export function kutla(x = window.innerWidth / 2, y = window.innerHeight * 0.42, adet = 34) {
  if (hareketAzaltildi()) return;
  if (!kutlaCanvas) {
    kutlaCanvas = document.createElement("canvas");
    kutlaCanvas.id = "kairo-kutla-canvas";
    kutlaCanvas.className = "kairo-kutla-canvas";
    document.body.append(kutlaCanvas);
    kutlaCtx = kutlaCanvas.getContext("2d");
  }
  const dpr = window.devicePixelRatio || 1;
  kutlaCanvas.width = window.innerWidth * dpr;
  kutlaCanvas.height = window.innerHeight * dpr;
  for (let i = 0; i < adet; i++) {
    const a = Math.random() * Math.PI * 2;
    const hiz = (1.8 + Math.random() * 4.8) * dpr;
    parcaciklar.push({
      x: x * dpr,
      y: y * dpr,
      vx: Math.cos(a) * hiz,
      vy: Math.sin(a) * hiz - 1.8 * dpr,
      s: (2.6 + Math.random() * 3.4) * dpr,
      c: PALET[i % PALET.length],
      al: 1,
      r: Math.random() * Math.PI,
      vr: (Math.random() - 0.5) * 0.22,
    });
  }
  if (!kutlaCalisiyor) {
    kutlaCalisiyor = true;
    requestAnimationFrame(kutlaCiz);
  }
}

function kutlaCiz() {
  if (!kutlaCtx || !kutlaCanvas) { kutlaCalisiyor = false; return; }
  const dpr = window.devicePixelRatio || 1;
  kutlaCtx.clearRect(0, 0, kutlaCanvas.width, kutlaCanvas.height);
  parcaciklar = parcaciklar.filter((p) => p.al > 0.02);
  for (const p of parcaciklar) {
    p.x += p.vx;
    p.y += p.vy;
    p.vy += 0.12 * dpr;
    p.vx *= 0.985;
    p.al -= 0.018;
    p.r += p.vr;
    kutlaCtx.save();
    kutlaCtx.globalAlpha = Math.max(0, p.al);
    kutlaCtx.translate(p.x, p.y);
    kutlaCtx.rotate(p.r);
    kutlaCtx.fillStyle = p.c;
    kutlaCtx.fillRect(-p.s / 2, -p.s / 2, p.s, p.s * 0.65);
    kutlaCtx.restore();
  }
  if (parcaciklar.length) requestAnimationFrame(kutlaCiz);
  else { kutlaCtx.clearRect(0, 0, kutlaCanvas.width, kutlaCanvas.height); kutlaCalisiyor = false; }
}

// ---- 01. Yasayan Kairo Baykus Maskotu (fare takibi + goz kirpma) ----
function baykusKur() {
  const bos = $("#bos-durum");
  if (!bos) return;
  let raf = 0;
  document.addEventListener("mousemove", (e) => {
    if (hareketAzaltildi() || bos.hidden || raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      const svg = bos.querySelector(".logo svg.baykus");
      if (!svg) return;
      const r = svg.getBoundingClientRect();
      if (!r.width) return;
      const dx = (e.clientX - (r.left + r.width / 2)) / 240;
      const dy = (e.clientY - (r.top + r.height / 2)) / 180;
      const ox = dx < -0.25 ? -1 : dx > 0.25 ? 1 : 0;
      const oy = dy < -0.25 ? -1 : dy > 0.25 ? 1 : 0;
      const bebekler = svg.querySelectorAll(".bk-bebek");
      if (bebekler.length >= 2) {
        bebekler[0].setAttribute("x", String(4 + ox));
        bebekler[0].setAttribute("y", String(3 + oy));
        bebekler[1].setAttribute("x", String(8 + ox));
        bebekler[1].setAttribute("y", String(3 + oy));
      }
    });
  }, { passive: true });
}

// ---- 02 & 03. Canli Dusunme Kuresi + Token/MTP Nabiz Grafigi ----
function durumSatiriZenginlestir(satir) {
  if (!satir || satir.dataset.animHazir) return;
  satir.dataset.animHazir = "1";
  const kure = document.createElement("span");
  kure.className = "kure-canli";
  kure.setAttribute("aria-hidden", "true");
  satir.prepend(kure);

  const spark = document.createElement("canvas");
  spark.className = "ak-spark";
  spark.width = 48;
  spark.height = 16;
  spark.setAttribute("aria-hidden", "true");
  satir.append(spark);

  const ctx = spark.getContext("2d");
  const noktalar = Array.from({ length: 16 }, () => 8);
  const ciz = () => {
    if (!satir.isConnected || satir.hidden) return;
    const metin = (satir.textContent || "").toLowerCase();
    let mod = "think";
    if (/web|ara|taray|url/.test(metin)) mod = "web";
    else if (/oku|dosya|kod|sembol/.test(metin)) mod = "code";
    else if (/komut|test|arac|calis|git/.test(metin)) mod = "tool";
    kure.dataset.mod = mod;

    if (!hareketAzaltildi() && ctx) {
      const son = noktalar[noktalar.length - 1];
      noktalar.push(Math.max(2, Math.min(14, son * 0.65 + (4 + Math.random() * 9) * 0.35)));
      noktalar.shift();
      ctx.clearRect(0, 0, 48, 16);
      ctx.beginPath();
      noktalar.forEach((v, i) => {
        const x = (i / (noktalar.length - 1)) * 48;
        const y = 15 - v;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.strokeStyle = mod === "tool" ? "#e07a4f" : mod === "code" ? "#4fd27e" : "#2bb6a8";
      ctx.lineWidth = 1.6;
      ctx.stroke();
    }
    setTimeout(() => requestAnimationFrame(ciz), 180);
  };
  requestAnimationFrame(ciz);
}

// ---- 04. Sesli Sohbet / Dikte Dalga Gorsellestirici ----
function dikteDalgaKur() {
  const kap = $("#dikte-durum");
  if (!kap) return;
  let canvas = null;
  let faz = 0;
  let aktif = false;

  const ciz = () => {
    if (!aktif || !canvas || kap.hidden) { aktif = false; return; }
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);
    const barSay = 14;
    const gap = w / barSay;
    const bw = Math.max(2, gap * 0.55);
    faz += 0.14;
    for (let i = 0; i < barSay; i++) {
      const merkez = 1 - Math.abs((i - (barSay - 1) / 2) / (barSay / 2));
      const amp = (0.25 + 0.75 * Math.abs(Math.sin(faz + i * 0.55))) * merkez;
      const bh = Math.max(3, amp * (h - 2));
      const x = i * gap + (gap - bw) / 2;
      ctx.fillStyle = "#2bb6a8";
      ctx.beginPath();
      ctx.roundRect(x, (h - bh) / 2, bw, bh, bw / 2);
      ctx.fill();
    }
    requestAnimationFrame(ciz);
  };

  new MutationObserver(() => {
    if (!kap.hidden && !hareketAzaltildi()) {
      if (!kap.querySelector(".dikte-dalga")) {
        canvas = document.createElement("canvas");
        canvas.className = "dikte-dalga";
        canvas.width = 76;
        canvas.height = 18;
        kap.prepend(canvas);
      } else {
        canvas = kap.querySelector(".dikte-dalga");
      }
      if (!aktif) { aktif = true; requestAnimationFrame(ciz); }
    } else {
      aktif = false;
    }
  }).observe(kap, { attributes: true, attributeFilter: ["hidden"], childList: true });
}

// ---- 06. Enerji Kenarlikli Yazma Kutusu ----
function enerjiKutusuKur() {
  const btn = $("#btn-gonder");
  const yazma = $("#yazma");
  if (!btn || !yazma) return;
  const guncelle = () => {
    const akista = btn.classList.contains("durdur");
    yazma.classList.toggle("akista", akista);
    const logo = $("#bos-durum .logo");
    if (logo) logo.classList.toggle("dusunuyor", akista);
  };
  new MutationObserver(guncelle).observe(btn, { attributes: true, attributeFilter: ["class"] });
  guncelle();
}

// ---- 07. Sivi Dolumlu Canli Baglam Halkasi ----
function siviBaglamKur() {
  const halka = $("#hap-baglam");
  const svg = halka?.querySelector("svg");
  const dolu = svg?.querySelector(".bh-dolu");
  if (!halka || !svg || !dolu) return;

  const ns = "http://www.w3.org/2000/svg";
  const defs = document.createElementNS(ns, "defs");
  const cp = document.createElementNS(ns, "clipPath");
  cp.id = "bh-sivi-clip";
  const c = document.createElementNS(ns, "circle");
  c.setAttribute("cx", "10"); c.setAttribute("cy", "10"); c.setAttribute("r", "6.2");
  cp.append(c); defs.append(cp); svg.prepend(defs);

  const g = document.createElementNS(ns, "g");
  g.setAttribute("clip-path", "url(#bh-sivi-clip)");
  const ic = document.createElementNS(ns, "g");
  ic.classList.add("bh-sivi-seviye");
  const p = document.createElementNS(ns, "path");
  p.classList.add("bh-sivi-dalga");
  p.setAttribute("d", "M0 2 Q 5 0, 10 2 T 20 2 T 30 2 T 40 2 V 22 H 0 Z");
  ic.append(p); g.append(ic);
  svg.insertBefore(g, dolu);

  const senkronla = () => {
    const da = dolu.getAttribute("stroke-dasharray") || "0";
    const yuzde = Math.max(0, Math.min(100, parseFloat(da) || 0));
    const y = 17 - (yuzde / 100) * 14.5;
    ic.style.transform = `translateY(${y.toFixed(1)}px)`;
    halka.classList.toggle("kritik-nabiz", yuzde >= 90);
  };
  new MutationObserver(senkronla).observe(dolu, { attributes: true, attributeFilter: ["stroke-dasharray"] });
  senkronla();
}

// ---- 08. Kopyala / Sabitle / Gonder Yayli Mikro-Tepkiler ----
function yayliTepkilerKur() {
  document.addEventListener("click", (e) => {
    if (hareketAzaltildi()) return;
    const gonder = e.target.closest("#btn-gonder:not(.durdur)");
    if (gonder && !gonder.disabled) {
      gonder.classList.remove("gonder-firla");
      void gonder.offsetWidth;
      gonder.classList.add("gonder-firla");
    }
    const sabitle = e.target.closest(".sabitle");
    if (sabitle) {
      sabitle.classList.remove("raptiye-zipla");
      void sabitle.offsetWidth;
      sabitle.classList.add("raptiye-zipla");
    }
    const kopya = e.target.closest(".kopya, .kod-kopyala");
    if (kopya) {
      kopya.classList.remove("kopya-ok");
      void kopya.offsetWidth;
      kopya.classList.add("kopya-ok");
      const r = kopya.getBoundingClientRect();
      const hap = document.createElement("span");
      hap.className = "kopya-ucan";
      hap.textContent = t("Kopyalandı");
      hap.style.left = `${Math.round(r.left + r.width / 2)}px`;
      hap.style.top = `${Math.round(r.top - 6)}px`;
      document.body.append(hap);
      setTimeout(() => hap.remove(), 950);
    }
  });
}

// ---- 10. Model & MTP Vites Gecis Hapi (Slot Flip) ----
function modelVitesKur() {
  const metin = $("#hap-model-metni");
  if (!metin) return;
  let onceki = metin.textContent;
  new MutationObserver(() => {
    if (hareketAzaltildi() || metin.textContent === onceki) return;
    onceki = metin.textContent;
    metin.classList.remove("vites-giris");
    void metin.offsetWidth;
    metin.classList.add("vites-giris");
  }).observe(metin, { childList: true, characterData: true, subtree: true });
}

// ---- 11. Gunes <-> Ay Akici SVG Morf Tema Dugmesi ----
function temaMorfKur() {
  const btn = $("#btn-tema-morf");
  if (!btn) return;
  const guncelle = () => {
    const acik = document.documentElement.dataset.tema === "acik";
    btn.classList.toggle("ay-modu", !acik);
    const cut = btn.querySelector(".tm-cutout");
    const core = btn.querySelector(".tm-core");
    if (cut) { cut.setAttribute("cx", acik ? "26" : "16"); cut.setAttribute("cy", acik ? "2" : "9"); }
    if (core) core.setAttribute("r", acik ? "5" : "7");
    btn.title = t(acik ? "Koyu temaya geç" : "Açık temaya geç");
  };
  btn.addEventListener("click", async () => {
    const yeni = document.documentElement.dataset.tema === "acik" ? "koyu" : "acik";
    document.documentElement.dataset.tema = yeni;
    if (durum.ayarlar) durum.ayarlar.tema = yeni;
    guncelle();
    await api("/api/ayarlar", { method: "PUT", govde: { tema: yeni } }).catch(() => {});
  });
  new MutationObserver(guncelle).observe(document.documentElement, { attributes: true, attributeFilter: ["data-tema"] });
  guncelle();
}

// ---- 12. Isik Takipli & Miknatisli Oneri Cipleri ----
function miknatisCiplerKur() {
  const secici = "#bos-durum .kart-satir, .oneri-cip, .ornek, .bos-kart";
  document.addEventListener("mousemove", (e) => {
    if (hareketAzaltildi()) return;
    const cip = e.target.closest?.(secici);
    if (!cip) return;
    const r = cip.getBoundingClientRect();
    const x = e.clientX - r.left;
    const y = e.clientY - r.top;
    cip.style.setProperty("--mx", `${x.toFixed(0)}px`);
    cip.style.setProperty("--my", `${y.toFixed(0)}px`);
    const dx = ((x / r.width) - 0.5) * 4;
    const dy = ((y / r.height) - 0.5) * 3;
    cip.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`;
    cip.dataset.magAktif = "1";
  }, { passive: true });
  document.addEventListener("mouseout", (e) => {
    const cip = e.target.closest?.("[data-mag-aktif]");
    if (!cip || (e.relatedTarget && cip.contains(e.relatedTarget))) return;
    cip.style.transform = "";
    delete cip.dataset.magAktif;
  }, { passive: true });
}

// ---- 02/03/05/09 Mesaj akisi gozlemcisi ----
function mesajAnimasyonlariKur() {
  const kap = $("#mesajlar");
  if (!kap) return;
  const tara = () => {
    kap.querySelectorAll(".durum-satiri:not([data-anim-hazir])").forEach(durumSatiriZenginlestir);
    // Tamamlanan gorev kartinda bir kez mikro-kutlama
    kap.querySelectorAll(".gorev-kart[data-durum='tamamlandi']:not([data-kutlandi])").forEach((k) => {
      k.dataset.kutlandi = "1";
      const r = k.getBoundingClientRect();
      if (r.width && r.top > 0 && r.top < window.innerHeight) {
        kutla(r.left + r.width / 2, r.top + 28, 28);
      }
    });
  };
  new MutationObserver(tara).observe(kap, { childList: true, subtree: true, attributes: true, attributeFilter: ["data-durum"] });
  tara();
}

let kuruldu = false;
export function animasyonlariKur() {
  if (kuruldu) return;
  kuruldu = true;
  window.kairoKutla = kutla;
  baykusKur();
  dikteDalgaKur();
  enerjiKutusuKur();
  siviBaglamKur();
  yayliTepkilerKur();
  modelVitesKur();
  temaMorfKur();
  miknatisCiplerKur();
  mesajAnimasyonlariKur();
}
