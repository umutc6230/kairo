import { $, api, bildir, onayla } from "./ortak.js";
import { t } from "./i18n.js";
import { projeDurumu } from "./proje.js";

export function korumaPanel(a) {
  return `<div class="modal-govde" data-panel="koruma" hidden>
    <div class="ay-bolum">Model ve gizlilik</div>
    <div class="ayar-not" id="kr-durum" role="status"></div>
    <label class="anahtar-satir"><input type="checkbox" id="kr-gizli" disabled> Gizli proje (yalnız yerel model)</label>
    <div class="satir"><button class="btn" id="kr-kontrol">Model durumunu denetle</button></div>
    <div class="ayar-not" id="kr-sonuc" role="status"></div>
    <div class="ay-bolum">Sohbet yedekleri</div>
    <div class="ayar-not">Son 7 kopya bu cihazda şifrelenmeden saklanır. Silinen sohbetler yedeklerde kalabilir. Ek dosyalar, ajan görevleri ve ayarlar dahil edilmez.</div>
    <label class="anahtar-satir"><input type="checkbox" id="kr-oto" ${a.sohbet_yedegi ? "checked" : ""}> Günün ilk açılışında yedekle</label>
    <div class="satir"><button class="btn" id="kr-al">Şimdi yedekle</button>
      <select class="alan" id="kr-liste" aria-label="Sohbet yedekleri" style="width:auto"></select></div>
    <div class="satir"><button class="btn" id="kr-ac" disabled>Kopya olarak geri yükle</button>
      <button class="btn tehlike" id="kr-sil" disabled>Yedeği sil</button></div>
    <div class="ayar-not" id="kr-bilgi" role="status"></div>
  </div>`;
}

export function korumaKur(kap, kaydet) {
  const bul = id => $("#kr-" + id, kap);
  const yol = "/api/sohbet-yedekleri";
  const liste = bul("liste");
  const hata = e => bildir(e.message, "hata");
  function doldur(adlar) {
    liste.replaceChildren(...adlar.map(ad => new Option(
      ad.replace(/^(....)(..)(..)-(..)(..)(..).*$/, "$3.$2.$1 · $4:$5:$6"), ad)));
    liste.disabled = bul("ac").disabled = bul("sil").disabled = !adlar.length;
    bul("bilgi").textContent = adlar.length ? "" : t("Henüz yedek yok.");
  }
  async function durum() {
    const d = await api("/api/koruma");
    bul("durum").textContent = [d.model, t(d.bulut ? "Bulut" : "Yerel"),
      t(d.ag ? "Ağ açık" : "Ağ kapalı"), d.neden].filter(Boolean).join(" · ");
    bul("gizli").disabled = !d.alan || !projeDurumu.aktif || projeDurumu.aktif.id !== d.alan;
    bul("gizli").checked = d.gizli;
    bul("gizli").onchange = async e => {
      try {
        const p = await api("/api/projeler/" + encodeURIComponent(d.alan) + "/gizli",
          {method:"PUT", govde:{gizli_proje:e.target.checked}});
        if (projeDurumu.aktif?.id === d.alan) projeDurumu.aktif.gizli_proje = p.gizli_proje;
        await durum();
      } catch (err) { e.target.checked = d.gizli; hata(err); }
    };
    return d;
  }
  const ac = () => Promise.all([durum(), api(yol).then(doldur)]).catch(hata);
  $('[data-sekme="koruma"]', kap).addEventListener("click", ac);
  if (kap.querySelector('[data-panel="koruma"]:not([hidden])')) ac();
  bul("oto").onchange = e => kaydet({sohbet_yedegi:e.target.checked});
  bul("kontrol").onclick = async () => {
    const el = bul("sonuc");
    el.textContent = t("Denetleniyor…");
    try {
      const d = await durum();
      const s = await api("/api/durum");
      const m = s.modeller?.find(x => x.anahtar === d.model);
      if (m) el.textContent = !s.motor_var ? t("Motor bulunamadı") : !m.dosya_var ?
        t("Model dosyası bulunamadı") : s.yuklenen_model === d.model ?
        t("Model hazır") : t("Model dosyası hazır. Model henüz yüklenmedi.");
      else if (d.model.startsWith("ollama:")) {
        const o = await api("/api/ollama/yuklu");
        el.textContent = o.modeller.some(x => [x.ad, x.name, x.model, x].includes(d.model.slice(7))) ?
          t("Model hazır") : t("Model dosyası bulunamadı");
      } else if (!d.ag && d.bulut) el.textContent = t("Ağ kapalı");
      else {
        const [sid, ad] = d.uyumlu || [null, d.model];
        const v = await api(sid ? "/api/saglayicilar/" + encodeURIComponent(sid) + "/modeller?yenile=true" : "/api/openrouter/modeller?yenile=true");
        el.textContent = v.modeller.some(x => [d.model, ad].includes(x.id)) ?
          t("Model katalogda bulundu. Ücretli istek yapılmadı.") : t("Model katalogda bulunamadı.");
      }
    } catch (e) { el.textContent = e.message; }
  };
  for (const is of ["al", "sil", "ac"]) {
    const btn = bul(is);
    btn.onclick = async () => {
      const ad = liste.value;
      if (is !== "al" && (!ad || !await onayla(btn.textContent,
        is === "ac" ? t("Sohbetler yeni kopyalar olarak eklenecek.") : t("Seçilen yedek kalıcı olarak silinecek."),
        {evet:btn.textContent, tehlike:is === "sil"}))) return;
      btn.disabled = true;
      try {
        const v = await api(is === "al" ? yol : yol + "/" + ad, {method:is === "sil" ? "DELETE" : "POST"});
        if (is === "ac") {
          bul("bilgi").textContent = t("Geri yüklenen sohbet sayısı") + " · " + v.adet;
          document.dispatchEvent(new Event("oturumlar-degisti"));
        }
        else if (is === "al") {
          doldur(v.yedekler);
          if (v.atlanan) bul("bilgi").textContent = t("Okunamadığı için yedeğe alınmayan sohbet sayısı") + " · " + v.atlanan;
        } else doldur(v);
      } catch (e) { hata(e); }
      finally { btn.disabled = is !== "al" && !liste.value; }
    };
  }
}
