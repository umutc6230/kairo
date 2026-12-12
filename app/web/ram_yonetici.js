// Canli RAM Yoneticisi: yerel/HF modellerde "Bellek az" uyarisini kompakt kart olarak gosterir;
// acilir listeden checkbox ile birden fazla uygulama secip tek tikla kapatmayi saglar.
// Yeterli RAM acilinca yesile donup bekleyen yaniti otomatik baslatir.
import { $, api, bildir, onayla, durum, sayi } from "./ortak.js";
import { kacir } from "./md.js";
import { ikon } from "./ikonlar.js";
import { t } from "./i18n.js";

let acik = false; // varsayilan kompakt kapali serit; tiklayinca veya gonderim bekletilince acilir
let nesil = 0;
let sorgu = false;
let hazirZamanlayici = 0;
let sonGereken = 0;
let sonModelAd = "";
let kuyruk = null;
let kapatiliyor = false;
let sonVeri = { bellek: null, uygulamalar: [] };
const secililer = new Set();

function ramMetin(mb) {
  return mb >= 1024 ? `${sayi(mb / 1024, 1)} GB` : `${Math.round(mb)} MB`;
}

function secilileriTemizle() {
  const mevcut = new Set((sonVeri.uygulamalar || []).map((u) => u.ad));
  for (const ad of [...secililer]) {
    if (!mevcut.has(ad)) secililer.delete(ad);
  }
}

function seciliToplamMb() {
  let toplam = 0;
  for (const u of sonVeri.uygulamalar || []) {
    if (secililer.has(u.ad)) toplam += Number(u.ram_mb) || 0;
  }
  return toplam;
}

function iptal() {
  kuyruk = null;
  $("#ram-iptal")?.remove();
  $("#girdi")?.removeEventListener("input", iptal);
}

function yesilHazirGoster(bant, bosGb) {
  nesil++;
  clearTimeout(hazirZamanlayici);
  secililer.clear();
  acik = false;
  bant.hidden = false;
  bant.classList.add("ram-bant", "ram-hazir");
  bant.classList.remove("ram-acik");
  bant.innerHTML = `<div class="ram-ust" role="status">${ikon("tik")}${kacir(t("Bellek yeterli"))}</div>`;
  if (durum.sunucu?.bellek) durum.sunucu.bellek.bos_gb = bosGb;
  const is = kuyruk;
  iptal();
  hazirZamanlayici = setTimeout(() => {
    bant.classList.remove("ram-hazir", "ram-bant");
    bant.hidden = true;
  }, 1600);
  if (is && is.imza === is.oku() && !document.hidden) is.gonder();
  else if (is) bildir(t("Gönderim iptal edildi. Taslağını kontrol et."), "bilgi");
}

function ciz(bant, gerekenGb, modelAd) {
  const bosGb = sonVeri.bellek?.bos_gb ?? durum.sunucu?.bellek?.bos_gb ?? 0;
  if (bosGb >= gerekenGb) {
    yesilHazirGoster(bant, bosGb, gerekenGb);
    return;
  }
  secilileriTemizle();
  bant.hidden = false;
  bant.classList.add("ram-bant");
  bant.classList.remove("ram-hazir");
  bant.classList.toggle("ram-acik", acik);

  const oran = Math.max(6, Math.min(100, Math.round((bosGb / Math.max(0.1, gerekenGb)) * 100)));
  const seciliMb = seciliToplamMb();
  const seciliGb = seciliMb / 1024;
  const tahminOran = Math.min(100, Math.round(((bosGb + seciliGb) / Math.max(0.1, gerekenGb)) * 100));
  const yeterliOlur = seciliMb > 0 && bosGb + seciliGb >= gerekenGb;
  const uygs = sonVeri.uygulamalar || [];
  const seciliSayi = secililer.size;

  const satirlar = uygs.map((u) => {
    const secili = secililer.has(u.ad);
    const ipucu = u.surec_sayisi > 1
      ? `${u.ad} · ${Number(u.surec_sayisi)} ${t("süreç")}`
      : u.ad;
    return `<label class="ram-satir${secili ? " secili" : ""}" title="${kacir(ipucu)}">
      <input type="checkbox" class="ram-cek" data-exe="${kacir(u.ad)}" ${secili ? "checked" : ""} ${kapatiliyor ? "disabled" : ""}>
      <span class="ram-uyg">
        <span class="ram-ad">${kacir(u.gorunen_ad)}</span>
        ${u.surec_sayisi > 1 ? `<span class="ram-adet">${Number(u.surec_sayisi)}</span>` : ""}
      </span>
      <span class="ram-boyut">${ramMetin(u.ram_mb)}</span>
    </label>`;
  }).join("");

  const altBilgi = seciliSayi > 0
    ? `<span class="ram-secili-ozet">${seciliSayi} ${kacir(t("seçili"))} · ~${ramMetin(seciliMb)}${yeterliOlur ? ` <span class="ram-yeterli">${ikon("tik")}${kacir(t("Yeterli"))}</span>` : ""}</span>`
    : `<span class="ram-secili-ozet soluk">${kacir(t("Kapatmak için uygulama seç"))}</span>`;

  const kapatEtiket = kapatiliyor
    ? t("Kapatılıyor…")
    : (seciliSayi > 0 ? `${t("Kapat")} (${seciliSayi})` : t("Seçilenleri kapat"));

  const govde = acik ? `
    <div class="ram-kart-govde">
      <div class="ram-liste">
        ${satirlar || `<div class="soluk kucuk ram-bos">${kacir(t("Yüksek RAM kullanan kapatılabilir uygulama bulunamadı."))}</div>`}
      </div>
      ${uygs.length ? `<div class="ram-alt">
        ${altBilgi}
        <button class="btn kucuk tehlike ram-toplu-kapat" ${seciliSayi === 0 || kapatiliyor ? "disabled" : ""}>${kacir(kapatEtiket)}</button>
      </div>` : ""}
    </div>` : "";

  const modelIpucu = modelAd ? `${modelAd} (~${sayi(gerekenGb, 0)} GB ${t("gerekli")})` : `~${sayi(gerekenGb, 0)} GB ${t("gerekli")}`;

  const odak = bant.contains(document.activeElement) ? document.activeElement : null;
  const kaydir = bant.querySelector(".ram-liste")?.scrollTop || 0;
  bant.innerHTML = `<div class="ram-ust">
      <span class="vurgu sari">${ikon("uyari")}${kacir(t("Bellek az"))}</span>
      <span class="ram-ozet" title="${kacir(modelIpucu)}">
        <strong>${sayi(bosGb)}</strong>/${sayi(gerekenGb, 0)} GB
      </span>
      <div class="ram-mini-bar" aria-hidden="true">
        <div class="ram-mini-tahmin${yeterliOlur ? " yesil" : ""}" style="width:${tahminOran}%"></div>
        <div class="ram-mini-dolu" style="width:${oran}%"></div>
      </div>
      <div class="ram-eylemler">
        ${acik ? `<button class="ikon-btn kucuk" data-ram-yenile title="${kacir(t("Yenile"))}">${ikon("yenile")}</button>` : ""}
        <button class="ram-ac-btn" data-ram-ac aria-expanded="${acik ? "true" : "false"}">
          <span>${kacir(t(acik ? "Gizle" : "Bellek aç"))}${!acik && uygs.length ? ` (${uygs.length})` : ""}</span>
          ${ikon("asagi")}
        </button>
      </div>
    </div>${govde}`;

  const liste = bant.querySelector(".ram-liste");
  if (liste) liste.scrollTop = kaydir;
  if (odak?.dataset.exe) [...bant.querySelectorAll(".ram-cek")].find(x => x.dataset.exe === odak.dataset.exe)?.focus({preventScroll:true});
  else if (odak?.matches("[data-ram-ac]")) bant.querySelector("[data-ram-ac]")?.focus();
  bant.querySelector("[data-ram-ac]")?.addEventListener("click", () => {
    acik = !acik;
    ciz(bant, gerekenGb, modelAd);
    if (acik) yenile(bant, gerekenGb, modelAd);
  });
  bant.querySelector("[data-ram-yenile]")?.addEventListener("click", () => yenile(bant, gerekenGb, modelAd));
  bant.querySelectorAll(".ram-cek").forEach((inp) => {
    inp.addEventListener("change", () => {
      const exe = inp.dataset.exe;
      if (inp.checked) secililer.add(exe);
      else secililer.delete(exe);
      ciz(bant, gerekenGb, modelAd);
    });
  });
  bant.querySelector(".ram-toplu-kapat")?.addEventListener("click", async () => {
    const hedefler = [...secililer];
    if (!hedefler.length || kapatiliyor) return;
    const an = nesil;
    if (!await onayla(t("Uygulamaları kapat"), hedefler.join(", ") + " — " + t("Tüm pencereler için kapatma isteği gönderilecek. Önce çalışmalarını kaydet."), {evet:t("Kapat")})) return;
    if (an !== nesil) return;
    kapatiliyor = true;
    ciz(bant, gerekenGb, modelAd);
    try {
      const kapat = (adlar, zorla = false) => api("/api/sistem/ram-kapat", { method: "POST", govde: { adlar, zorla } });
      let res = await kapat(hedefler);
      if (an !== nesil) return;
      if (res.basarisizlar?.length && await onayla(t("Zorla kapat?"), res.basarisizlar.join(", ") + " — " + t("Kaydedilmemiş çalışmalar kaybolabilir."), {evet:t("Zorla kapat"), tehlike:true})) {
        if (an !== nesil) return;
        res = await kapat(res.basarisizlar, true);
      }
      if (an !== nesil) return;
      sonVeri = { bellek: res.bellek, uygulamalar: res.uygulamalar || [] };
      if (durum.sunucu?.bellek && res.bellek) durum.sunucu.bellek = res.bellek;
      for (const ad of res.kapatilanlar || []) secililer.delete(ad);
      if (res.basarisizlar?.length) {
        bildir(`${res.basarisizlar.join(", ")}: ${t("Kapatılamadı")}`, "hata", 2600);
      }
    } catch (e) {
      bildir(e.message, "hata");
    } finally {
      kapatiliyor = false;
      if (an === nesil) ciz(bant, gerekenGb, modelAd);
    }
  });
}

async function yenile(bant, gerekenGb, modelAd) {
  if (kapatiliyor || sorgu || !acik) return;
  const an = nesil;
  sorgu = true;
  try {
    const res = await api("/api/sistem/ram-uygulamalar?limit=8");
    if (an !== nesil || kapatiliyor || !acik) return;
    sonVeri = res;
    ciz(bant, gerekenGb, modelAd);
  } catch (e) { bildir(e.message, "hata"); }
  finally { sorgu = false; }
}

export function ramUyarisiGoster(bant, profil, bosGb) {
  const gerekenGb = (profil?.ram_gb || 4) + 1;
  if (sonModelAd !== profil.ad || sonGereken !== gerekenGb) ramUyarisiTemizle(bant);
  if (kuyruk && kuyruk.oku() !== kuyruk.imza) iptal();
  sonGereken = gerekenGb;
  sonModelAd = profil.ad;
  sonVeri.bellek = { bos_gb: bosGb };
  if (bant.classList.contains("ram-hazir")) ramUyarisiTemizle(bant);
  if (!acik || !bant.classList.contains("ram-bant")) ciz(bant, gerekenGb, sonModelAd);
  yenile(bant, gerekenGb, sonModelAd);
}

export function ramHazir(bant, bosGb) {
  if (!bant.classList.contains("ram-bant")) return false;
  if (!bant.classList.contains("ram-hazir")) yesilHazirGoster(bant, bosGb);
  return true;
}

export function ramUyarisiTemizle(bant) {
  nesil++;
  clearTimeout(hazirZamanlayici);
  iptal();
  secililer.clear();
  acik = false;
  bant?.classList.remove("ram-bant", "ram-hazir", "ram-acik");
}

export function ramGonderimBeklet(oku, gonder) {
  const bant = $("#uyari-bandi");
  if (!bant || bant.hidden || !bant.classList.contains("ram-bant") || bant.classList.contains("ram-hazir")) return false;
  iptal();
  kuyruk = { imza: oku(), oku, gonder };
  const btn = document.createElement("button");
  btn.id = "ram-iptal";
  btn.className = "btn kucuk";
  btn.textContent = t("Bekleyen gönderimi iptal et");
  btn.onclick = iptal;
  bant.after(btn);
  $("#girdi").addEventListener("input", iptal);
  acik = true;
  ciz(bant, sonGereken, sonModelAd);
  yenile(bant, sonGereken, sonModelAd);
  return true;
}
