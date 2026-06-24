import asyncio
import os
from google import genai
from google.genai import types

# Google AI Studio'dan aldığın API anahtarını buraya tırnak içine yapıştır kanka
os.environ["GEMINI_API_KEY"] = "GEÇİCİ_BOŞ_ANAHTAR"

class VoiceAssistant:
    def __init__(self):
        self.client = genai.Client()
        self.model_id = "gemini-2.0-flash-exp" 
        
    async def start_live_session(self, fastapi_websocket):
        """
        Tarayıcıdan (FastAPI üzerinden) gelen ses paketlerini doğrudan Gemini'a,
        Gemini'dan gelenleri de tarayıcıya akıtan köprü.
        """
        config = types.LiveConnectConfig(
            response_modalities=["audio"],
            system_instruction=types.Content(
                parts=[types.Part.from_text(text="Sen Sultan Oğuz'un cana yakın, zeki ve hızlı yazılım asistanısın. Kısa, net ve samimi konuş.")]
            )
        )

        async with self.client.aio.live.connect(model=self.model_id, config=config) as session:
            print("🔴 Gemini Canlı Oturumu Başladı!")

            # Tarayıcıdan gelen sesi Gemini'a gönderen görev
            async def send_to_gemini():
                try:
                    while True:
                        # Tarayıcıdan ham ses verisini (PCM) alıyoruz
                        data = await fastapi_websocket.receive_bytes()
                        if data:
                            await session.send(
                                input={"data": data, "mime_type": "audio/pcm"},
                                end_of_turn=False
                            )
                except Exception as e:
                    print(f"Tarayıcı veri alma durdu: {e}")

            # Gemini'dan gelen ses verisini tarayıcıya gönderen görev
            async def receive_from_gemini():
                try:
                    async for response in session.receive():
                        server_content = response.server_content
                        if server_content and server_content.model_turn:
                            for part in server_content.model_turn.parts:
                                if part.inline_data:
                                    # Tarayıcıya (hoparlöre gitmesi için) sesi fırlatıyoruz
                                    await fastapi_websocket.send_bytes(part.inline_data.data)
                        
                        if response.activated_interruption:
                            # Eğer kullanıcı araya girerse tarayıcıya 'kes' sinyali gönderiyoruz
                            await fastapi_websocket.send_text("STOP_AUDIO")
                except Exception as e:
                    print(f"Gemini veri iletimi durdu: {e}")

            await asyncio.gather(send_to_gemini(), receive_from_gemini())