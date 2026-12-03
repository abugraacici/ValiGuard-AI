# ValiGuard-AI
### Kredi Riski Model Validasyonu, Veri Kayması Analizi ve Karar Eşiği Optimizasyonu

**ValiGuard-AI**, kredi riski ve skor kartı modellerinin performansını, veri tutarlılığını ve karar kalitesini izlemek amacıyla geliştirilmiş model validasyon ve izleme prototipidir.

Sistem; veri kaymasını (PSI, KS), modelin ayırt etme gücünü (Gini), kalibrasyon performansını (PD vs. ODR) ve beklenen finansal kayıp maliyetini birlikte değerlendirerek model sağlığını analiz eder. Ayrıca yanlış pozitif (FP) ve yanlış negatif (FN) kararların maliyetlerini dikkate alarak optimum karar eşiğini (cutoff) belirler.

---

## 🚀 Temel Yetenekler

| Modül | Açıklama |
|---|---|
| 📊 PSI Analizi | Referans ve güncel veri dağılımları arasındaki değişimi ölçer. |
| 📈 KS Analizi | Değişkenlerin dağılım farklılıklarını istatistiksel olarak değerlendirir. |
| 🎯 Gini Analizi | Kredi risk modelinin ayırt etme gücünü ölçer. |
| ⚖️ Kalibrasyon Analizi | Tahmin edilen temerrüt olasılığı (PD) ile gerçekleşen temerrüt oranını (ODR) karşılaştırır. |
| 💰 Maliyet Optimizasyonu | FP ve FN maliyetlerini dikkate alarak karar eşiklerini değerlendirir. |
| 📝 Otomatik Raporlama | Model sağlık ve validasyon raporları oluşturur. |
| 🖥️ İnteraktif Arayüz | Veri boyutu, kayma şiddeti ve maliyet parametrelerini dinamik olarak inceleme imkânı sunar. |

---

## 🏗️ Sistem Mimarisi

### 1. Veri Üretimi ve Senaryo Simülasyonu

**Dosya:** `src/data_gen.py`

Sistem, model validasyon süreçlerini test edebilmek amacıyla referans (baseline) ve veri kayması (drift) içeren güncel kredi riski veri setleri üretir.

**Temel yetenekler:**

- Referans veri setinin oluşturulması
- Güncel dönem verilerinin simülasyonu
- Kontrollü veri kayması senaryolarının oluşturulması
- Farklı veri boyutlarıyla test yapılabilmesi
- Model performansındaki değişimlerin incelenmesi

Bu yapı sayesinde modelin farklı piyasa ve müşteri profillerindeki davranışları simüle edilerek validasyon senaryoları oluşturulur.

### 2. Veri Kayması ve Model Sağlığı Analizi

**Dosya:** `src/drift_metrics.py`

Referans veri seti ile güncel veri seti karşılaştırılarak modelin veri ve performans sağlığı değerlendirilir.

**Hesaplanan metrikler:**

| Metrik | Açıklama |
|---|---|
| PSI (Population Stability Index) | Değişken dağılımlarındaki kaymayı ölçer. |
| KS (Kolmogorov-Smirnov) | İki dağılım arasındaki maksimum kümülatif farkı ölçer. |
| Gini | Modelin iyi ve kötü müşterileri ayırt etme gücünü değerlendirir. |
| PD vs. ODR | Tahmin edilen risk olasılığı ile gerçekleşen temerrüt oranını karşılaştırır. |

**Analiz sonucunda:**

- Değişken bazında PSI ve KS istatistikleri hesaplanır.
- Modelin Gini performansı değerlendirilir.
- PD ve ODR arasındaki kalibrasyon farkı incelenir.
- Genel model sağlığı değerlendirilerek aksiyon önerisi oluşturulur.
- Sonuçlar `reports/health_report.json` dosyasına kaydedilir.

### 3. Karar Eşiği (Cutoff) Optimizasyonu

**Dosya:** `src/threshold_report.py`

Kredi risk modellerinde karar eşiğinin doğru belirlenmesi, finansal kayıpların kontrol edilmesi açısından kritik öneme sahiptir.

ValiGuard-AI, farklı cutoff değerlerini tarayarak yanlış pozitif (FP) ve yanlış negatif (FN) kararların maliyetlerini değerlendirir.

**Değerlendirilen karar türleri:**

| Karar Türü | Açıklama |
|---|---|
| False Positive (FP) | Gerçekte düşük riskli olan bir müşterinin yüksek riskli olarak sınıflandırılması |
| False Negative (FN) | Gerçekte yüksek riskli olan bir müşterinin düşük riskli olarak sınıflandırılması |
| True Positive (TP) | Yüksek riskli müşterinin doğru tespit edilmesi |
| True Negative (TN) | Düşük riskli müşterinin doğru tespit edilmesi |

**Optimizasyon süreci:**

1. Aday cutoff değerleri belirlenir.
2. Her eşik için model kararları hesaplanır.
3. FP ve FN kararlarının maliyetleri değerlendirilir.
4. Beklenen toplam kayıp maliyeti hesaplanır.
5. En düşük maliyeti sağlayan optimum cutoff belirlenir.
6. Validasyon sonuçları Markdown raporu olarak oluşturulur.

Çıktı dosyası: `reports/validation_report.md`

### 4. İnteraktif Model Validasyon Arayüzü

**Dosya:** `src/app.py`

Streamlit tabanlı kullanıcı arayüzü üzerinden validasyon senaryoları dinamik olarak incelenebilir.

**Kullanıcı tarafından değiştirilebilen parametreler:**

- Veri seti boyutu
- Veri kayması (drift) şiddeti
- False Positive (FP) maliyet parametresi
- False Negative (FN) maliyet parametresi
- Karar eşiği (cutoff) değeri

Bu parametreler üzerinden farklı senaryolar oluşturularak modelin veri sağlığı ve karar maliyeti üzerindeki etkiler gözlemlenebilir.

---

## 🔄 Sistem İş Akışı

ValiGuard-AI, veri üretiminden model sağlığı değerlendirmesine ve karar eşiği optimizasyonuna kadar uzanan bütünleşik bir validasyon süreci yürütür.

```text
┌──────────────────────────────┐
│       DATA GENERATION        │
│                              │
│  Baseline veri üretimi       │
│  Güncel veri üretimi         │
│  Drift senaryosu oluşturma   │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│       DRIFT ANALYSIS         │
│                              │
│  PSI hesaplama               │
│  KS istatistikleri           │
│  Dağılım karşılaştırması     │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│      MODEL HEALTH CHECK      │
│                              │
│  Gini performansı            │
│  PD vs. ODR kalibrasyonu     │
│  Genel sağlık değerlendirmesi│
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│     CUTOFF OPTIMIZATION      │
│                              │
│  FP/FN maliyet analizi       │
│  Aday eşiklerin taranması    │
│  Optimum cutoff seçimi       │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│       REPORT GENERATION      │
│                              │
│  health_report.json          │
│  validation_report.md        │
│  Aksiyon önerileri           │
└──────────────────────────────┘
```

---

## 📁 Proje Klasör Yapısı

```text
valiguard-ai/
│
├── src/
│   ├── data_gen.py              # Baseline ve drift veri üretimi
│   ├── drift_metrics.py         # PSI, KS, Gini ve kalibrasyon analizi
│   ├── threshold_report.py     # Cutoff optimizasyonu ve raporlama
│   └── app.py                   # Streamlit interaktif arayüzü
│
├── reports/
│   ├── health_report.json       # Model sağlık analiz raporu
│   └── validation_report.md    # Cutoff validasyon raporu
│
└── README.md                    # Proje dokümantasyonu
```

---

## ⚙️ Kurulum ve Çalıştırma

### Gereksinimler

- Python 3.x
- Streamlit
- Projede kullanılan veri analizi ve istatistik kütüphaneleri

### 1. Proje Dizinine Geçiş

Terminal veya PowerShell üzerinden proje kök dizinine geçin:

```powershell
cd valiguard-ai
```

### 2. Validasyon Raporu Üretme (CLI)

Model validasyon ve cutoff optimizasyon raporunu oluşturmak için:

```powershell
python -m src.threshold_report
```

Bu komut, ilgili analizleri gerçekleştirerek aşağıdaki raporu üretir:

`reports/validation_report.md`

### 3. İnteraktif Arayüzü Başlatma

Streamlit tabanlı arayüzü başlatmak için:

```powershell
streamlit run src/app.py
```

Arayüz üzerinden veri boyutu, drift şiddeti ve maliyet parametreleri değiştirilerek farklı validasyon senaryoları incelenebilir.

---

## 📏 Validasyon Eşikleri

ValiGuard-AI, Population Stability Index (PSI) değerlerini kullanarak veri kaymasının seviyesini sınıflandırır.

| PSI Değeri | Durum | Açıklama |
|---|---|---|
| PSI < 0.10 | 🟢 Normal | Belirgin bir veri kayması gözlenmez. |
| 0.10 ≤ PSI < 0.25 | 🟡 İzleme | İzlenmesi gereken veri kayması mevcuttur. |
| PSI ≥ 0.25 | 🔴 Kritik Drift | Ciddi veri kayması tespit edilmiştir. |

**Kritik veri kayması durumunda:** `KRITIK_DRIFT` aksiyon durumu oluşturulur.

> **Not:** PSI eşikleri yaygın kullanılan izleme eşikleridir. Tek başına modelin geçerli veya geçersiz olduğunu kanıtlamaz; Gini, KS, kalibrasyon ve iş etkisiyle birlikte değerlendirilmelidir.

---

## 📊 Üretilen Raporlar

ValiGuard-AI, validasyon sonuçlarını iki temel rapor üzerinden sunar.

### 1. Model Sağlık Raporu

**Dosya:** `reports/health_report.json`

İçerdiği temel bilgiler:

- Değişken bazlı PSI sonuçları
- KS istatistikleri
- Model Gini performansı
- PD ve ODR kalibrasyon karşılaştırması
- Genel model sağlık durumu
- Aksiyon önerisi

### 2. Karar Eşiği Validasyon Raporu

**Dosya:** `reports/validation_report.md`

İçerdiği temel bilgiler:

- Aday cutoff değerleri
- FP ve FN karar maliyetleri
- Beklenen toplam kayıp maliyeti
- Optimum karar eşiği
- Validasyon değerlendirmesi

---

## 🎯 Projenin Amacı

ValiGuard-AI'nin temel amacı, kredi riski modellerinin yalnızca tahmin üretmesini değil, aynı zamanda zaman içerisinde güvenilirliğini ve finansal karar kalitesini korumasını sağlamaktır.

Veri dağılımındaki değişimleri izleyerek, modelin ayırt etme ve kalibrasyon performansını değerlendirerek ve karar eşiklerini maliyet odaklı optimize ederek model validasyon süreçlerine bütünleşik bir yaklaşım sunar.

**Temel yaklaşım:**

`Veriyi üret → Kaymayı ölç → Model sağlığını değerlendir → Cutoff değerini optimize et → Raporla`

---

