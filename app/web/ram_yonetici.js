// Canli RAM Yoneticisi: yerel/HF modellerde "Bellek az" uyarisi ciktiginda en cok RAM kullanan
// uygulamalari listeler, tek tikla kapatmayi saglar; yeterli RAM acilinca yesile donup
// bekleyen yaniti otomatik baslatir.
import { $, api, bildir, durum, sayi } from "./ortak.js";
import { kacir } from "./md.js";
import { ikon } from "./ikonlar.js";
import { t } from "./i18n.js";

let acik = true; // bellek az uyarisi cikinca liste gorunur
let izleyici = 0;
let hazirZamanlayici = 0;
let sonGereken = 0;
let sonModelAd = "";
let bekleyenBaslat = false;
let sonVeri = { bellek: null, uygulamalar: [] };

function ramMetin(mb) {
  return mb >= 1024 ? `${sayi(mb / 1024, 1)} GB` : `${Math.round(mb)} MB`;
}

function izleyiciDurdur() {
  if (izleyici) { clearInterval(izleyici); izleyici = 0; }
}

function otomatikYanitBaslat() {
  const girdi = $("#girdi");
  const gonderBtn = $("#btn-gonder");
  if (girdi && girdi.value.trim() && gonderBtn && !gonderBtn.disabled && !gonderBtn.classList.contains("durdur")) {
    gonderBtn.click();
    return true;
  }
  // Bekleyen mesaj yoksa ama son asistan cevabi basarisizsa "Tekrar dene" dugmesini tetikle
  const tekrar = [...document.querySelectorAll("#mesajlar .gorev-kart button, #mesajlar .mesaj-alt .tekrar")].at(-1);
  if (bekleyenBaslat && tekrar) {
    tekrar.click();
    return true;
  }
  return false;
}

function yesilHazirGoster(bant, bosGb, gerekenGb) {
  izleyiciDurdur();
  clearTimeout(hazirZamanlayici);
  bant.hidden = false;
  bant.classList.add("ram-bant", "ram-hazir");
  const baslatilacak = Boolean($("#girdi")?.value?.trim()) || bekleyenBaslat;
  bant.innerHTML = `<div class="ram-ust">
    <span class="vurgu yesil">${ikon("tik")}${kacir(t("Bellek yeterli"))}</span>
    <span>${sayi(bosGb)} GB ${kacir(t("boş"))} (${sayi(gerekenGb, 0)} GB ${kacir(t("gerekli"))}) — ${kacir(t(baslatilacak ? "Yanıt başlatılıyor…" : "Model artık rahatça çalışabilir."))}</span>
  </div>
  <div class="ram-bar"><div class="ram-bar-dolu yesil" style="width:100%"></div></div>`;
  if (durum.sunucu?.bellek) durum.sunucu.bellek.bos_gb = bosGb;
  if (baslatilacak) {
    hazirZamanlayici = setTimeout(() => {
      bekleyenBaslat = false;
      const basladi = otomatikYanitBaslat();
      if (basladi) {
        setTimeout(() => { bant.classList.remove("ram-hazir", "ram-bant"); bant.hidden = true; }, 1600);
      } else {
        setTimeout(() => { bant.classList.remove("ram-hazir", "ram-bant"); bant.hidden = true; }, 3200);
      }
    }, 650);
  } else {
    hazirZamanlayici = setTimeout(() => {
      bant.classList.remove("ram-hazir", "ram-bant");
      bant.hidden = true;
    }, 3500);
  }
}

function ciz(bant, gerekenGb, modelAd) {
  const bosGb = sonVeri.bellek?.bos_gb ?? durum.sunucu?.bellek?.bos_gb ?? 0;
  if (bosGb >= gerekenGb) {
    yesilHazirGoster(bant, bosGb, gerekenGb);
    return;
  }
  bant.hidden = false;
  bant.classList.add("ram-bant");
  bant.classList.remove("ram-hazir");
  const oran = Math.max(6, Math.min(100, Math.round((bosGb / Math.max(0.1, gerekenGb)) * 100)));
  const satirlar = (sonVeri.uygulamalar || []).map((u) => `
    <div class="ram-satir">
      <div class="ram-uyg">
        <b>${kacir(u.gorunen_ad)}</b>
        <span class="soluk kucuk">${u.surec_sayisi > 1 ? `${Number(u.surec_sayisi)} ${kacir(t("süreç"))} · ` : ""}<code>${kacir(u.ad)}</code></span>
      </div>
      <span class="ram-boyut">${ramMetin(u.ram_mb)}</span>
      <button class="btn kucuk tehlike ram-kapat-btn" data-exe="${kacir(u.ad)}">${kacir(t("Kapat"))}</button>
    </div>`).join("");

  bant.innerHTML = `<div class="ram-ust">
      <span class="vurgu sari">${ikon("uyari")}${kacir(t("Bellek az"))}</span>
      <span class="ram-ozet">${sayi(bosGb)} GB ${kacir(t("boş"))}; ${kacir(modelAd)} ~${sayi(gerekenGb, 0)} GB ${kacir(t("istiyor"))}.</span>
      <div class="ram-eylemler">
        <button class="ikon-btn kucuk" data-ram-yenile title="${kacir(t("Yenile"))}">${ikon("yenile")}</button>
        <button class="btn kucuk" data-ram-ac>${kacir(t(acik ? "Gizle" : "Uygulamaları gör"))}</button>
      </div>
    </div>
    <div class="ram-bar"><div class="ram-bar-dolu" style="width:${oran}%"></div></div>
    <div class="ram-liste" ${acik ? "" : "hidden"}>
      ${satirlar || `<div class="soluk kucuk ram-bos">${kacir(t("Yüksek RAM kullanan kapatılabilir uygulama bulunamadı."))}</div>`}
    </div>`;

  bant.querySelector("[data-ram-ac]")?.addEventListener("click", () => {
    acik = !acik;
    ciz(bant, gerekenGb, modelAd);
  });
  bant.querySelector("[data-ram-yenile]")?.addEventListener("click", () => yenile(bant, gerekenGb, modelAd));
  bant.querySelectorAll(".ram-kapat-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const exe = btn.dataset.exe;
      btn.disabled = true;
      btn.textContent = t("Kapatılıyor…");
      try {
        const res = await api("/api/sistem/ram-kapat", { method: "POST", govde: { ad: exe } });
        sonVeri = { bellek: res.bellek, uygulamalar: res.uygulamalar || [] };
        if (durum.sunucu?.bellek && res.bellek) durum.sunucu.bellek = res.bellek;
        if (!res.kapatildi) bildir(`${exe}: ${t("Kapatılamadı")}`, "hata", 2400);
        ciz(bant, gerekenGb, modelAd);
      } catch (e) {
        bildir(e.message, "hata");
        btn.disabled = false;
        btn.textContent = t("Kapat");
      }
    });
  });
}

async function yenile(bant, gerekenGb, modelAd) {
  try {
    const res = await api("/api/sistem/ram-uygulamalar?limit=8");
    sonVeri = { bellek: res.bellek, uygulamalar: res.uygulamalar || [] };
    if (durum.sunucu?.bellek && res.bellek) durum.sunucu.bellek = res.bellek;
    ciz(bant, gerekenGb, modelAd);
  } catch {
    // sessiz: ag/oturum gecici hatasi
  }
}

export function ramUyarisiGoster(bant, profil, bosGb) {
  const gerekenGb = (profil?.ram_gb || 4) + 1;
  sonGereken = gerekenGb;
  sonModelAd = profil?.ad || "";
  if (bant.classList.contains("ram-hazir")) return; // yesil gecis suruyor
  if (!sonVeri.bellek) sonVeri.bellek = { bos_gb: bosGb };
  else sonVeri.bellek.bos_gb = bosGb;
  ciz(bant, gerekenGb, sonModelAd);
  yenile(bant, gerekenGb, sonModelAd);
  if (!izleyici) {
    izleyici = setInterval(() => {
      if (bant.hidden || !bant.classList.contains("ram-bant") || bant.classList.contains("ram-hazir")) {
        izleyiciDurdur();
        return;
      }
      yenile(bant, sonGereken, sonModelAd);
    }, 3000);
  }
}

export function ramUyarisiTemizle(bant) {
  if (bant?.classList.contains("ram-hazir")) return;
  izleyiciDurdur();
  bant?.classList.remove("ram-bant", "ram-hazir");
}

// Kullanici bellek azken mesaj gondermeye calisirsa listeyi acar ve RAM yeterli olunca otomatik gonderir
export function ramGonderimBeklet() {
  const bant = $("#uyari-bandi");
  if (!bant || bant.hidden || !bant.classList.contains("ram-bant") || bant.classList.contains("ram-hazir")) {
    return false;
  }
  bekleyenBaslat = true;
  acik = true;
  if (sonGereken) ciz(bant, sonGereken, sonModelAd);
  return true;
}
