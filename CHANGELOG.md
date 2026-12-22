# Changelog

Kairo icin onemli degisiklikler. En yeni en ustte. Tweet'e girmemis kayitlar "Yayinlanmamis" altinda birikir.

## Yayinlanmamis

## 2026-12-22 (tweet: 2026-12-22)
- Sabitlenen sohbetler, panel düzeni ve kapalı gruplar uygulama yeniden açılınca kaybolmaz.
- "/export" ve hafıza dışa aktarma masaüstünde gerçekten dosya kaydeder.
- Terminal uzun çıktıdan sonra da yeni satırları gösterir; Esc ile kapanan Claude Code izin penceresi yeniden sorulur.
- Karışık sohbetlerde ajan turları mesajların arasında doğru sırada görünür; numaralı listeler kod bloğundan sonra kaldığı sayıdan sürer.
- İş akışı: onay bekleyen ajan adımı artık başarısız sayılmaz, uygulama kapanınca yarıda kalan akış sürdürülebilir.
- Rutin ve webhook görevleri sonradan başka projeye geçilse de kendi projesinde çalışır.
- Türkçe Excel CSV'si ve UTF-16 metin ekleri doğru okunur; sohbet araması "İSTANBUL" yazısını "istanbul" ile bulur.
- Hafızadaki tek uzun not diğer notları susturmaz; geçersiz ajan düzenlemesi ajan listesini kilitlemez.
- OpenAI akıl yürütme modellerine (o serisi, GPT-5/6) desteklemedikleri ayarlar gönderilmez.
- Ajan son cevabını yazarken gönderdiğin mesaj kaybolmaz.
- Durdurulan ya da hata veren cevapların ücreti de günlük bütçeye yazılır; sağlayıcının bildirmediği kısım liste fiyatından tahmin edilip "~" ile gösterilir.
- Hiç araç kullanmadan "düzelttim" ya da "düzeltiyorum" diyen ajan cevabı başarılı sayılmaz; ajan işi gerçekten yapmaya yönlendirilir.
- Cevap sırasında bağlantı koparsa o ana kadar yazılan metin saklanır; hatalı bir araç çağrısı artık sohbeti ya da görevi düşürmez.
- Uzun görevlerde bağlam dolunca ajan asıl görevi ve son adımını unutmaz.
- Bitiş koşullu rutinler hedefe ulaşınca durur ve diğer rutinleri engellemez; Telegram cevabı gidemezse kanal çalışmaya devam eder, aynı mesaj iki kez işlenmez.
- Görevi iptal etmek alt ajanın çalıştırdığı komutu da durdurur; aynı Codex sohbetine ikinci mesaj yazılabilir.
- Kairo ikinci kez açılınca yeni kopya yerine açık pencere öne gelir; komut satırı ajanı penceredeki çalışan görevleri duraklatmaz.
- Yedi ve üzeri canlı görev açıkken arayüz kilitlenmez.
- Gizli projede özet, öneri, kod incelemesi ve skill seçimi de artık yalnız yerel modelle çalışır; OpenRouter seçiliyken de yerel yedek model açılır.
- Ajan Kairo'nun kendi arayüzünü, penceresini ve ayar dosyalarını kullanamaz; onay verilen düğme değişirse onay geçersiz olur.
- Tam yetkide de ev/sistem klasörünü silen komutların yazılış farkları ve `git push +dal` sorulur; diff ekranı `.env` gibi gizli dosyaların içeriğini göstermez, içerik basan git komutları (`git diff`, `git show`, `git log -p`) onay ister.
- Son projelerden geçiş yapmak projenin "güvenilir" ayarını artık sıfırlamaz.
- Güncellenen plugin'in hook ve MCP izni yeni sürüm için yeniden sorulur; Claude Code hook'larının JSON ile verdiği ret kararına uyulur.
- Sessiz veri kayıpları giderildi: "Düzenle" kutuyu boşaltınca iptal olur, cevap akarken sohbete tıklamak cevabı silmez, sıradaki mesaj taslağın üstüne yazılmaz ve silinen ajan turları geri gelmez.
- Dosya taşımayı geri almak kullanıcının sonraki değişikliğini korur; bozuk bir sohbet diğerlerinin yedeğini engellemez; bozuk ayar/veri dosyasının kopyası üstüne yazılmadan saklanır.
- Model Mağazası aynı adlı görüntü modülü (mmproj) olan modellerin dosyalarını artık birbirine karıştırmaz.
- Bellek azken `/komut`, `!kabuk` ve `#not` beklemeden çalışır.
- RAM yöneticisi normal kapatma ve ayrı zorlama onayı kullanıyor. Yalnızca gönderilmiş ve değişmemiş taslaklar iptal edilebilir kuyrukta bekliyor.
- Sohbet ve ajan harcamaları ortak SQLite kaydından hesaplanıyor. Kopyalama ve silme bütçeyi değiştirmiyor.
- Ayarlara gizlilik, model denetimi, isteğe bağlı otomatik sohbet yedekleri ve kopya olarak geri yükleme eklendi.
- Ajan sonuç rozetleri düzeltildi, değişiklik geçmişi ve yanıt performansı ayrıntıları eklendi. Sohbet listesinin gereksiz disk okumaları azaltıldı.
- Ürün sahibi profil bağlantıları güncellendi.
- Etkileşimli ajan sohbetlerinde araç/dosya değişikliği gerektirmeyen düz soru-cevaplarda çıkan "Not verified / Gecerli arac kaniti gosterilmedi" uyarısı kaldırıldı, düz metin yanıtların ikinci LLM turuna girmeden tek turda bitmesi ve olay akışının 4 kat daha hızlı (0.25 sn) güncellenmesi sağlandı; sohbet mini haritasının sol kenarda mesaj metniyle üst üste binmesi giderildi.
- Canlı RAM Yöneticisi kompakt açılır kart tasarımına dönüştürüldü: varsayılan olarak tek satırlık özet şerit görünür, açıldığında çalışan uygulamalar 2 sütunlu kompakt ızgarada onay kutularıyla seçilip tek tıkla toplu kapatılır ve tahmini RAM kazanımı canlı çubukta gösterilir.
- "Görevi iptal et" onay penceresindeki çift "Cancel" düğmesi ("Keep running" / "Stop task", Türkçe "Çalışmaya devam et" / "Görevi durdur") ve alt durum çubuğunda proje/izin etiketinin kesilip sunucu göstergesiyle çakışması düzeltildi.
- Yerel/Hugging Face modellerde "Bellek az" uyarısında en çok RAM kullanan uygulamaları tek tıkla "Kapat" düğmesiyle listeleyen canlı RAM Yöneticisi eklendi; yeterli bellek açılınca bant yeşile dönüp bekleyen yanıtı otomatik başlatır.
- Ajan görev motoru (`AgentRunner`) artık "Hafif" bağlam profiline uyar; küçük yerel modellerde takım/alt-ajan şemaları ve uzun rapor talimatı düşürülerek 16K bağlam taşması engellenir.
- Sohbet arayüzüne 12 mikro-animasyon eklendi: yaşayan Kairo baykuşu, canlı düşünme küresi ve tok/sn nabız grafiği, dikte dalga görselleştirici, mikro-kutlama parçacıkları, enerji kenarlıklı yazma kutusu, sıvı dolumlu bağlam halkası, yaylı ikon tepkileri, araç satırı tarama ışığı, model vites geçişi, güneş-ay tema morfu ve mıknatıslı öneri çipleri.
- Sohbetteki tüm tıklanabilir öğeler (GitHub PR ve kısa `PR #no`, GitHub Issue, proje dosya/klasör yolları ve web linkleri) için fareyle üzerine gelince açılan yüzen mini bilgi kartları eklendi.

## 2026-12-06 (tweet: 2026-12-06)
- Sohbette "Devam et" düğmesi: durdurulan ya da token sınırına takılan yerel model cevabı kaldığı yerden aynı mesajda sürer (llama.cpp prefill).
- AI Ayarları'na "Gelişmiş örnekleme": top-k, top-p, min-p, tekrar/varlık/sıklık cezası, DRY ve XTC; boş bırakılan gönderilmez, sağlayıcının desteklediği alanlar gider.
- Resmi Gemma 4 E4B modeli varsayılan yapıldı ve MTP (speculative decoding, `--spec-type draft-mtp`) hızlandırma desteği `yerel_llm`, Model Mağazası ve arayüze eklendi.
- Sabit/uygulayıcı modelli görevlerde bağlam penceresi aktif model yerine görevin kendi modeline göre hesaplanır; CLI izin köprüsü Codex ve Antigravity CLI sağlayıcılarını da kapsayacak şekilde genişletildi.

## 2026-11-26 (tweet: 2026-11-26)
- VS Code köprüsü uçtan uca bağlandı: Kairo etkin port ve oturum bilgisini `data/baglanti.json` ile paylaşır, eklenti otomatik bağlanır ve seçili kod sohbet kutusunda bağlam çipi olarak görünür.
- Gizli proje ve günlük bütçe yönlendirmesi artık ajan görevlerini (abonelik CLI dahil) ve sohbet maliyetlerini kapsar; yerel yedek olarak Ollama ve LM Studio desteklenir.
- Claude Code izin köprüsü (`PreToolUse` hook ve arayüz onay kartı) ile güvenilir projede otomatik geliştirici komut izni eklendi.
- Diğer bulut sağlayıcılarında SSRF/loopback koruması, destekleyen modellere `reasoning_effort` ve kart komutu boş klasör koruması eklendi.
- Ollama modellerinde önbellek boşken bağlamın 8192 token'a kırpılması düzeltildi; küçük bağlamla açılmış Ollama sunucularında Türkçe çözüm yönlendirmesi ve ayar değişiminde süreç yenileme eklendi.
- Mini arayüz kart köprüsüne onaylı `yenile` desteği (`window.kairo.yenile`) eklendi; kartlar modeli kullanıcı onayıyla yeni istemle tekrar çağırabilir.
- Hafif VS Code bağlantısı eklendi: `/api/editor/baglam` uçları ve sıfır bağımlılıklı `integrations/vscode/` eklentisi (`Ctrl+Alt+K`).
- Kayıtlı ve parametreli iş akışı şablonları (`/api/akis-sablonlari` ve `/akis <şablon_id>`) eklendi; yerleşik `pr-incele-test`, `hata-avcisi` ve `surum-hazirla` şablonlarıyla gelir.
- Uygulama içi sürüm kontrolü (`/api/guncelleme`, durum çubuğu bildirimi ve Ayarlar > Hakkında denetimi) eklendi.
- Kum dışı `git`/`worktree` çağrılarında `core.pager`, `core.sshCommand`, `protocol.file.allow` ve `diff.external` sertleştirmesi, Proje penceresinde tek tıkla Windows Kum Havuzu anahtarı eklendi.
- Proje kodunda AST/regex ve BM25 ile hızlı sınıf, fonksiyon ve metod araması yapan `proje_sembol_ara` aracı eklendi.
- Sağ panel ve `/maliyet` komutuyla günlük/7 günlük/30 günlük harcama, önbellek ve yerel kullanım tasarrufunu gösteren analitik panosu eklendi.
- Yazma kutusuna tek tıkla eller serbest "Sesli sohbet modu" (dikte -> otomatik gönder -> cevabı sesli oku) eklendi.
- Oturumlar arası koordinasyon panosu `koordinasyon.json` dosyasında kalıcı hale getirildi; çoklu süreçlerde dosya kilitleri ve mesajlar korunur.
- Gizli proje ve günlük bulut bütçe sınırı (`gunluk_butce_usd`) eklendi; koşul oluştuğunda sohbet istekleri otomatik yerel modele yönlendirilir.
- Çalışan ajan görevlerinde sohbet akışı 1.5 sn yoklama yerine artımlı SSE (`mod=artimli`) ile güncellenir.
- Telegram kanalına `/onaylar`, `/onayla <id>`, `/reddet <id>` komutları ve onay gerektiğinde otomatik bildirim eklendi.
- Uzak web arayüzünde oturum yenileme, mobil uyumluluk, tema/kontrast ve İngilizce çeviri eksikleri (1903 anahtar) tamamlandı.
- Güvenlik ve izin kontrolleri sertleştirildi: Telegram, MCP ve webhook sırları DPAPI ile şifrelendi; dosya/yol kapsamı, SSRF ve API geçidi korumaları güçlendirildi.
- Sağlayıcı akış hataları (OpenRouter, Ollama, yerel LLM), ajan döngü/özetleme korumaları ve arka uç hata yönetimi düzeltildi.
- Arayüzde kopyala/durdur kontrolleri, kısayol yönetimi, dikte/eklenti/görev görünümleri ve açık tema okunabilirliği iyileştirildi.
- Alt ajan profilleri model, düşünme seviyesi, skill, MCP ve izin kapsamı ile ayrı çalışma dalı tanımlayabilir.
- Kapanan çalışma dalının sonucu sohbet kartında görünür ve gönderilemeyen mesaj taslağa geri gelir.
- İki model ayarlı görevlerde koordinatör planlar ve inceler, uygulama işleri ayrı modele devredilir.
- Ayrıntılı raporlar için Markdown dosyası hazırlanır ve tamamlanan yanıtın altında Kopyala ve Paylaş bulunur.
- Sohbette aktif işlem, karakter ve Plan step öneki olmadan tek satırda gösterilir.
- Sohbet kartındaki Pause, Continue ve Cancel düğmeleri kaldırıldı. Bitmemiş görevler yazma kutusundan durdurulabilir.
- Sohbette çalışan görev aktif işlemi gösterir ve yazma kutusundan durdurulur.
- Görevleri durduran toplam token sınırı kaldırıldı.
- Plan yalnız sohbet kartında gösterilir.
- Worktree görevleri plan öncesinde uygun skill'i seçip görev kartında gösterir.
- Görev kartı ve adımlarında kullanılan model görünür.
- Sohbette İzleyici uyarıları bilgi ikonuyla gösterilir.
- İngilizce arayüzde ajan izin menüsünün tüm mod adları ve açıklamaları çevrildi.
- Proje yok ve Kişisel klasörler grubundaki sohbetler menüden silinebilir.
- Proje dışı dosya işlemleri varsayılan olarak Windows kullanıcı klasöründen başlar.
- Sohbet durduruldugunda tamamlanan arac sonuclari gecmiste korunur.

## 2026-11-19 (tweet: 2026-11-19)
- Docker'siz Windows kum havuzu (AppContainer): ajan yalniz proje icine yazar, ag kapali
- Mesajda metin secince menu: yan sohbet baslat, alintiyla yanitla, kopyala
- Mesaj altinda dallan, sabitle, yeniden dene, duzenle; solda mesaj gezinme seridi
- Yazma kutusunda baglam halkasi ve dokum penceresi
- Exe'de metin secme/kopyalama, acilista son sohbet acilir, masaustu araci (comtypes) duzeldi
- Bulut model ile ses dikte (varsayilan kapali), GitHub Action (action.yml)

## 2026-11-18
- Prompt onbellegi, gorev basina maliyet, konusmayi geri sarma
- Alt klasor talimatlari, notebook okuma/duzenleme, GitHub issue/PR araclari
- TS SDK ve OpenTelemetry
- Olcum: 30 gorevde Kairo + DeepSeek V4.1 Flash 90/90 $0.46, Claude Code + Opus 90/90 $10.00
