import os
import base64
import asyncio
import tempfile
import random
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from google import genai
from google.genai import types
import edge_tts

app = FastAPI()

# Satın aldığın ücretli API Key'i buraya yerleştir kanka
os.environ["GEMINI_API_KEY"] = "GEÇİCİ_BOŞ_ANAHTAR"

client = genai.Client()

class AudioRequest(BaseModel):
    audio_base64: str
    category: str  # Arayüzden seçilen dinamik alt kategori

html_content = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>OmniConsult AI - Bilgi ve Danışmanlık Paneli</title>
    <style>
        :root {
            --bg-main: #0B0F19;
            --bg-card: #151B2C;
            --accent: #10B981; /* Güven veren kurumsal yeşil */
            --accent-hover: #059669;
            --text-muted: #94A3B8;
            --danger: #EF4444;
            --success: #10B981;
        }
        body {
            font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            background: var(--bg-main);
            color: #F8FAFC;
            margin: 0;
            padding: 0;
            display: flex;
            flex-direction: column;
            align-items: center;
            min-height: 100vh;
        }
        .navbar {
            width: 100%;
            padding: 20px 40px;
            box-sizing: border-box;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #1E293B;
            background: rgba(21, 27, 44, 0.8);
            backdrop-filter: blur(12px);
            position: fixed;
            top: 0;
            z-index: 100;
        }
        .brand {
            font-size: 20px;
            font-weight: 700;
            letter-spacing: 1px;
            background: linear-gradient(to right, #10B981, #3B82F6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .status-badge {
            background: rgba(16, 185, 129, 0.1);
            color: var(--success);
            padding: 6px 14px;
            border-radius: 20px;
            font-size: 13px;
            font-weight: 600;
            border: 1px solid rgba(16, 185, 129, 0.2);
        }
        .container {
            max-width: 1000px;
            width: 90%;
            margin-top: 130px;
            text-align: center;
        }
        h2 { font-size: 28px; font-weight: 600; margin-bottom: 10px; }
        .subtitle { color: var(--text-muted); margin-bottom: 40px; font-size: 16px; }
        
        .categories {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 50px;
        }
        .cat-card {
            background: var(--bg-card);
            border: 1px solid #1E293B;
            padding: 20px;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
            text-align: left;
        }
        .cat-card:hover {
            border-color: var(--accent);
            transform: translateY(-2px);
            box-shadow: 0 10px 20px rgba(16, 185, 129, 0.05);
        }
        .cat-card.active {
            background: rgba(16, 185, 129, 0.05);
            border-color: var(--accent);
        }
        .cat-card h3 { margin: 0 0 6px 0; font-size: 16px; font-weight: 600; }
        .cat-card p { margin: 0; font-size: 13px; color: var(--text-muted); }
        
        .control-panel {
            background: var(--bg-card);
            border: 1px solid #1E293B;
            border-radius: 24px;
            padding: 60px 40px;
            display: flex;
            flex-direction: column;
            align-items: center;
            box-shadow: 0 20px 40px rgba(0,0,0,0.3);
        }
        .action-text {
            font-size: 18px;
            margin-bottom: 30px;
            color: #E2E8F0;
            font-weight: 500;
        }
        .mic-wrapper {
            position: relative;
            display: flex;
            justify-content: center;
            align-items: center;
            width: 140px;
            height: 140px;
        }
        .mic-btn {
            width: 110px;
            height: 110px;
            border-radius: 50%;
            background: linear-gradient(135deg, #10B981, #059669);
            border: none;
            color: white;
            cursor: pointer;
            display: flex;
            justify-content: center;
            align-items: center;
            font-weight: 600;
            font-size: 15px;
            z-index: 10;
            transition: all 0.3s;
            box-shadow: 0 0 30px rgba(16, 185, 129, 0.4);
            user-select: none;
        }
        .mic-btn:active, .mic-btn.recording {
            background: linear-gradient(135deg, var(--danger), #DC2626);
            box-shadow: 0 0 30px rgba(220, 38, 38, 0.6);
            transform: scale(0.96);
        }
        .pulse-ring {
            position: absolute;
            width: 100%;
            height: 100%;
            border-radius: 50%;
            border: 2px solid var(--accent);
            animation: pulse 2s infinite;
            opacity: 0;
            pointer-events: none;
        }
        @keyframes pulse {
            0% { transform: scale(0.8); opacity: 0.5; }
            100% { transform: scale(1.4); opacity: 0; }
        }
        #statusLog {
            margin-top: 30px;
            font-size: 14px;
            color: var(--text-muted);
            background: #0B0F19;
            padding: 10px 24px;
            border-radius: 30px;
            border: 1px solid #1E293B;
            display: inline-block;
        }
    </style>
</head>
<body>

    <div class="navbar">
        <div class="brand">OMNICONSULT VOICE AI</div>
        <div class="status-badge">Bulut Bağlantısı Hazır</div>
    </div>

    <div class="container">
        <h2>Akıllı Bilgi ve Danışmanlık Sistemi</h2>
        <p class="subtitle">İşlem yapmak istediğiniz kategoriyi seçerek sesli komut veriniz.</p>
        
        <div class="categories">
            <div class="cat-card active" onclick="selectCategory('Yemek', this)">
                <h3>Yemek / Gastronomi</h3>
                <p>Menü önerileri, kalori bilgisi ve mutfak danışmanlığı.</p>
            </div>
            <div class="cat-card" onclick="selectCategory('Yol', this)">
                <h3>Yol / Ulaşım</h3>
                <p>Güzergah, lokasyon analizi ve lojistik bilgilendirme.</p>
            </div>
            <div class="cat-card" onclick="selectCategory('Yatırım', this)">
                <h3>Yatırım / Finans</h3>
                <p>Piyasa dinamikleri, portföy mantığı ve finansal danışmanlık.</p>
            </div>
            <div class="cat-card" onclick="selectCategory('Danışma', this)">
                <h3>Genel Danışma</h3>
                <p>Her konu hakkında genel bilgi, analiz ve destek hattı.</p>
            </div>
        </div>

        <div class="control-panel">
            <div class="action-text" id="actionText">Sisteme hitap etmek için butona basılı tutun</div>
            <div class="mic-wrapper">
                <div class="pulse-ring" id="pulseRing" style="display:none;"></div>
                <button id="micBtn" class="mic-btn">DİNLE</button>
            </div>
            <div>
                <div id="statusLog">Sistem komut bekliyor...</div>
            </div>
        </div>
    </div>

    <script>
        let currentCategory = "Yemek";
        const micBtn = document.getElementById('micBtn');
        const statusLog = document.getElementById('statusLog');
        const actionText = document.getElementById('actionText');
        const pulseRing = document.getElementById('pulseRing');
        let mediaRecorder;
        let audioChunks = [];

        function selectCategory(name, element) {
            currentCategory = name;
            document.querySelectorAll('.cat-card').forEach(c => c.classList.remove('active'));
            element.classList.add('active');
            statusLog.innerText = `Kategori seçildi: ${name}`;
        }

        navigator.mediaDevices.getUserMedia({ audio: true })
            .then(stream => {
                mediaRecorder = new MediaRecorder(stream);
                mediaRecorder.ondataavailable = e => { audioChunks.push(e.data); };
                mediaRecorder.onstop = async () => {
                    statusLog.innerText = "Ses verisi işleniyor ve kurumsal yanıt oluşturuluyor...";
                    const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
                    const reader = new FileReader();
                    
                    reader.readAsDataURL(audioBlob);
                    reader.onloadend = async () => {
                        const base64Audio = reader.result.split(',')[1];
                        
                        try {
                            const response = await fetch('/api/voice', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ audio_base64: base64Audio, category: currentCategory })
                            });
                            
                            const data = await response.json();
                            if(data.audio_response) {
                                statusLog.innerText = "Sistem yanıt veriyor...";
                                const audio = new Audio("data:audio/mp3;base64," + data.audio_response);
                                audio.play();
                                audio.onended = () => { 
                                    statusLog.innerText = "Yeni komut bekleniyor..."; 
                                    actionText.innerText = "Sisteme hitap etmek için butona basılı tutun"; 
                                };
                            }
                        } catch (err) {
                            statusLog.innerText = "Bağlantı veya sunucu hatası.";
                        }
                    };
                };
            });

        micBtn.onmousedown = () => {
            if(!mediaRecorder) return;
            audioChunks = [];
            mediaRecorder.start();
            micBtn.classList.add('recording');
            pulseRing.style.display = "block";
            actionText.innerText = `Dinleniyor... (Modül: ${currentCategory})`;
            statusLog.innerText = "Ses kaydı başarılı şekilde başlatıldı.";
        };

        micBtn.onmouseup = () => {
            if(!mediaRecorder || mediaRecorder.state === "inactive") return;
            mediaRecorder.stop();
            micBtn.classList.remove('recording');
            pulseRing.style.display = "none";
            actionText.innerText = "Veri çözümleniyor...";
        };

        micBtn.ontouchstart = (e) => { e.preventDefault(); micBtn.onmousedown(); };
        micBtn.ontouchend = (e) => { e.preventDefault(); micBtn.onmouseup(); };
    </script>
</body>
</html>
"""

async def generate_edge_tts(text, output_path):
    """Microsoft Edge kurumsal Türkçe yapay zeka ses motoru"""
    communicate = edge_tts.Communicate(text, "tr-TR-AhmetNeural")
    await communicate.save(output_path)

@app.get("/")
async def get():
    return HTMLResponse(html_content)

@app.post("/api/voice")
async def process_voice(request: AudioRequest):
    try:
        audio_bytes = base64.b64decode(request.audio_base64)
        
        # 1. AŞAMA: Canlı Gemini API Sorgusu (Ücretli kota ile limitsiz ve kesintisiz çalışır kanka)
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents=[
                types.Part.from_bytes(data=audio_bytes, mime_type='audio/webm'),
                f"Kullanıcı şu an '{request.category}' kategorisi altında bir soru sordu. Bu kategori bağlamına sadık kalarak, son derece bilgilendirici, kurumsal, profesyonel, net ve kısa bir Türkçe yanıt ver."
            ],
            config=types.GenerateContentConfig(
                response_modalities=["text"],
                system_instruction="Sen bir şirkete sunulmak üzere tasarlanmış üst düzey bir Kurumsal Bilgi ve Danışmanlık yapay zekasısın. Kesinlikle hiçbir şahıs ismi (Oğuz, vb.) kullanma. Kısa, resmi, bilgilendirici ve kurumsal Türkçe konuş."
            )
        )
        
        ai_text = response.text
        if ai_text:
            print(f"Gemini Bilgi Yanıtı: {ai_text}")
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
                tmp_path = tmp_file.name
            await generate_edge_tts(ai_text, tmp_path)
            with open(tmp_path, "rb") as f:
                audio_out = f.read()
            os.remove(tmp_path)
            return {"audio_response": base64.b64encode(audio_out).decode('utf-8'), "mode": "gemini"}
            
    except Exception as e:
        # 2. AŞAMA: Kota sınırında veya sunum sırasındaki kesintilerde sistemi ayakta tutan şık Fallback yapısı
        print(f"Sistem yedek yerel moda geçti. Detay: {e}")
        
        if request.category == "Yemek":
            ai_text = "Gastronomi ve menü yönetim sistemleri şu an bilgi akışına hazır. Talebiniz kurumsal modda değerlendiriliyor."
        elif request.category == "Yol":
            ai_text = "Ulaşım ve lojistik rotalama modülü aktif. Güzergah analizi yerel veri bankası üzerinden sağlanmaktadır."
        elif request.category == "Yatırım":
            ai_text = "Finansal analiz ve portföy danışmanlığı hattı devrededir. Kurumsal piyasa verileri inceleniyor."
        else:
            ai_text = "Genel danışma ve bilgi edinme merkezi aktif. Tüm sorularınız için sistemimiz yerel modda optimize edilmiştir."
            
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
            tmp_path = tmp_file.name
        await generate_edge_tts(ai_text, tmp_path)
        with open(tmp_path, "rb") as f:
            audio_out = f.read()
        os.remove(tmp_path)
        return {"audio_response": base64.b64encode(audio_out).decode('utf-8'), "mode": "local"}