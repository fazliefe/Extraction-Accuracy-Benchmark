# 📄 Docling vs LlamaParse: Profesyonel PDF Ayrıştırma ve Doğruluk Karşılaştırma Aracı

Bu proje, sektörün önde gelen iki PDF ayrıştırma (parsing) teknolojisi olan **IBM Docling** ve **LlamaIndex LlamaParse** araçlarını yan yana getirerek; metin, tablo ve matematiksel formül çıkarma başarılarını bilimsel metriklerle karşılaştıran profesyonel bir Streamlit uygulamasıdır.

---

## 🚀 Proje Genel Bakış

Belge analizi süreçlerinde "hangi parser benim için daha iyi?" sorusuna veriye dayalı cevaplar üretmek üzere tasarlanmıştır. Uygulama, karmaşık PDF belgelerini (bilimsel makaleler, finansal raporlar vb.) alır, her iki motorla da işler ve elde edilen sonuçları hem görsel (rendered) hem de ham (raw) formatta kıyaslamanıza olanak tanır.

### Temel Yetenekler:
- **Akıllı Sayfa Kırpma:** Çok büyük PDF'lerde (170+ sayfa) RAM çökmesini engellemek için sadece hedeflenen sayfaları işleme özelliği.
- **Formül Dedektörü:** LaTeX tabanlı matematiksel formüllerin her iki parser tarafından ne kadar doğru yakalandığının analizi.
- **Tablo Analiz Motoru:** Tablo yapılarının (satır/sütun) ve hücre içeriklerinin korunma oranlarının ölçümü.
- **Doğruluk Karnesi:** Levenshtein, ROUGE-L ve Kelime Örtüşme metrikleri ile Ground Truth (Cevap Anahtarı) tabanlı karşılaştırma.
- **Radar Grafikleri:** Farklı boyutlardaki başarı oranlarının görsel karşılaştırması.

---

## 📂 Proje Yapısı ve Dosya Görevleri

Proje, modüler ve genişletilebilir bir mimari üzerine inşa edilmiştir:

```text
docling_llama_vs/
├── app.py                  # Ana uygulama arayüzü (Streamlit). Tüm UI mantığı ve sayfa akışları buradadır.
├── config.py               # Merkezi konfigürasyon; klasör yolları ve parser ayarlarını tutar.
├── .env                    # API anahtarları gibi hassas bilgilerin saklandığı gizli dosya.
├── requirements.txt        # Gerekli kütüphanelerin listesi (Docling, Llama-parse, Streamlit vb.).
│
├── parsers/                # PDF Ayrıştırıcı Motorları
│   ├── docling_parser.py   # IBM Docling kütüphanesini yöneten sınıflar ve OCR ayarları.
│   └── llamaparse_parser.py# LlamaParse Cloud API bağlantısını ve komut istemlerini yöneten modül.
│
└── evaluation/             # Doğruluk ve Karşılaştırma Metrikleri
    ├── metrics.py          # Genel metin benzerliği hesaplamaları (Levenshtein, Jaccard).
    ├── formula_eval.py     # LaTeX formüllerinin yapısal ve içerik bazlı kıyaslama mantığı.
    ├── table_eval.py       # Tabloların satır/sütun bütünlüğünü ölçen F1 skoru hesaplayıcıları.
    └── text_eval.py        # Metin blokları arasındaki farkları analiz eden yardımcı fonksiyonlar.
```

---

## 🛠️ Kurulum ve Hazırlık

### 1. Bağımlılıkların Yüklenmesi
Python 3.10+ yüklü olduğundan emin olun ve terminalde şu komutu çalıştırın:
```bash
pip install -r requirements.txt
```

### 2. API Yapılandırması
Proje kök dizinindeki `.env` dosyasını açın ve LlamaParse anahtarınızı ekleyin:
```env
LLAMA_CLOUD_API_KEY=llx-XIZkO9dkdVJkxr6DXES5bE15tn3NpcW3Bhl6T6twNqLVSqmg
```

---

## 📊 Ölçülen Başarı Metrikleri

Uygulama, karşılaştırma yaparken şu bilimsel yaklaşımları kullanır:

| Metrik | Ne Anlama Gelir? |
| :--- | :--- |
| **Levenshtein Similarity** | İki metin arasındaki karakter düzeyinde değişim farkı. Metin sadakatini ölçer. |
| **ROUGE-L** | En uzun ortak dizi (Longest Common Subsequence). Yapısal metin akışını ölçer. |
| **Table F1 Score** | Tablo hücrelerinin ne kadarının doğru tespit edildiğini ve ne kadarının eksik/hatalı olduğunu ölçer. |
| **Formula Similarity** | LaTeX çıktılarının matematiksel anlam korunarak çıkarılıp çıkarılmadığını puanlar. |

---

## 💡 Kullanım Kılavuzu

1. **Çalıştırma:** `streamlit run app.py` komutuyla arayüzü başlatın.
2. **Kırpma Ayarı:** Soldaki sidebar'dan "Maksimum İşlenecek Sayfa" sayısını belirleyin (Örn: İlk 5 sayfa). Bu, işlem hızını artırır.
3. **Parse Etme:** PDF dosyanızı yükleyin ve "⚡ İkisini Birden Çalıştır" butonuna basın.
4. **Kıyaslama:** "Karşılaştırma Raporu" sekmesine geçerek radar grafiklerini ve doğruluk oranlarını inceleyin.
5. **Detaylı Analiz:** "Detaylı Analiz" sekmesinde her iki parser'ın tabloları nasıl "render" ettiğini (görselleştirdiğini) yan yana görün.

---

## ⚖️ Lisans ve Notlar
- **IBM Docling:** Yerel makinede CPU/GPU gücü kullanarak çalışır. OCR yeteneği yüksektir.
- **LlamaParse:** Cloud tabanlıdır. Çok karmaşık tabloları ve semantik yapıları anlamlandırmada üstündür.

*Bu araç, belgeleriniz için en verimli parse yöntemini belirlemenize yardımcı olmak amacıyla geliştirilmiştir.*
