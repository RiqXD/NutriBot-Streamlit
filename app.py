import streamlit as st
from openai import OpenAI  # <-- KITA PAKAI LIBRARY OPENAI
import os
from dotenv import load_dotenv

# Muat environment variables (API key)
load_dotenv()
# Ambil key OpenRouter dari file .env
api_key = os.getenv("OPENROUTER_API_KEY")

# --- Konfigurasi OpenRouter Client ---
try:
    if not api_key:
        raise ValueError("API key OpenRouter tidak ditemukan. Silakan set OPENROUTER_API_KEY di .env")
    
    # Arahkan client OpenAI ke server OpenRouter
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key
    )
    
except Exception as e:
    st.error(f"Gagal mengkonfigurasi OpenRouter: {e}")
    st.stop()

# --- Fungsi untuk interaksi dengan Chatbot (DITULIS ULANG) ---
def get_openrouter_response(chat_history_format_asli, user_prompt, system_prompt):
    """
    Mengirim riwayat chat ke OpenRouter API menggunakan format OpenAI.
    """
    
    # Format OpenRouter/OpenAI membutuhkan 'messages' list
    # Ini juga cara yang lebih baik untuk memberi tahu persona/system prompt
    messages = [{"role": "system", "content": system_prompt}]
    
    # Ubah format history lama kita ke format OpenAI
    for message in chat_history_format_asli:
        role = "assistant" if message["role"] == "model" else "user"
        content = message["parts"][0]
        
        # Jangan tambahkan pesan sapaan awal ke history API
        if "Baik! Saya mengerti." in content:
            continue
            
        messages.append({"role": role, "content": content})
        
    # Tambahkan pesan baru dari user
    messages.append({"role": "user", "content": user_prompt})

    try:
        # Panggil API OpenRouter
        chat_completion = client.chat.completions.create(
            # Ini adalah nama model dari screenshot Anda
            model="google/gemini-2.5-flash", 
            messages=messages,
            temperature=0.7,
            max_tokens=1024,
            # Header ini disarankan oleh OpenRouter
            extra_headers={
                "HTTP-Referer": "http://localhost:8501", # Ganti dengan URL deploy Anda nanti
                "X-Title": "Chatbot Gizi Cerdas"
            }
        )
        
        response_text = chat_completion.choices[0].message.content
        
        # Kembalikan history dalam format ASLI kita untuk session_state
        updated_history = chat_history_format_asli + [
            {"role": "user", "parts": [user_prompt]},
            {"role": "model", "parts": [response_text]}
        ]
        
        return response_text, updated_history
        
    except Exception as e:
        st.error(f"Terjadi kesalahan saat memanggil API OpenRouter: {e}")
        return None, chat_history_format_asli # Kembalikan yg lama jika error

# --- UI Aplikasi Streamlit ---

st.set_page_config(page_title="Chatbot Gizi Cerdas", page_icon="🥗")
st.title("🥗 Chatbot Gizi Cerdas")
st.caption("Dibuat dengan Gemini (via OpenRouter) & Streamlit") # <-- Update caption

# --- Parameter Kreatif: Gaya Bahasa ---
st.sidebar.header("Konfigurasi Bot")
gaya_bahasa = st.sidebar.selectbox(
    "Pilih gaya bahasa:",
    ("Santai", "Formal", "Ahli Gizi Profesional")
)

# Definisikan system_prompt_map
system_prompt_map = {
    "Santai": "Kamu adalah GiziBot, teman yang asik dan jago masak. Jawab semua pertanyaan tentang gizi dan makanan dengan gaya bahasa santai, seolah-olah ngobrol sama teman.",
    "Formal": "Anda adalah asisten gizi virtual. Berikan jawaban yang informatif, akurat, dan terstruktur mengenai pertanyaan gizi dan kesehatan.",
    "Ahli Gizi Profesional": "Anda adalah seorang ahli gizi bersertifikat. Berikan jawaban yang mendalam, berbasis data ilmiah, dan profesional. Gunakan terminologi gizi yang tepat."
}
system_instruction = system_prompt_map[gaya_bahasa]

# --- Inisialisasi Riwayat Chat (Session State) ---
# Disederhanakan, kita tidak perlu 'trick' system prompt lagi
if "chat_history_gizi" not in st.session_state or st.session_state.current_gaya != gaya_bahasa:
    st.session_state.chat_history_gizi = [
        {"role": "model", "parts": ["Baik! Saya mengerti. Saya akan berperan sebagai " + gaya_bahasa + ". Ada yang bisa saya bantu?"]}
    ]
    st.session_state.current_gaya = gaya_bahasa

# --- Menampilkan Riwayat Chat ---
for message in st.session_state.chat_history_gizi:
    with st.chat_message(message["role"]):
        st.markdown(message["parts"][0])

# --- Input dari Pengguna ---
user_input = st.chat_input("Tanyakan sesuatu tentang makanan (misal: 'kalori 1 buah apel')")

if user_input:
    # Tampilkan pesan pengguna di UI
    with st.chat_message("user"):
        st.markdown(user_input)

    # Dapatkan respons dari OpenRouter
    with st.spinner("Chatbot sedang berpikir..."):
        response_text, updated_history = get_openrouter_response(
            st.session_state.chat_history_gizi,
            user_input,
            system_instruction  # <-- Kita kirim 'peran' bot secara terpisah
        )
    
    if response_text:
        # Tampilkan respons chatbot di UI
        with st.chat_message("model"):
            st.markdown(response_text)
        
        st.session_state.chat_history_gizi = updated_history
    else:
        st.warning("Gagal mendapatkan respons dari bot. Cek pesan error di atas (jika ada).")