import os
import telebot
from googleapiclient.discovery import build
import yt_dlp
from datetime import datetime

# --- កំណត់ព័ត៌មានសម្ងាត់ (ប្រើ Environment Variables សម្រាប់ Render) ---
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN', '8622680181:AAED_tafgtbnHj2uiZewObaHDr7rf4s2Voo')
YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY', 'AIzaSyDCK03MFiRjbgR6BCalt4ZAPRtvKR0O_S8')
CHANNEL_ID = os.getenv('CHANNEL_ID', '-1004295713283')
USER_LIST_FILE = 'users.txt'

bot = telebot.TeleBot(TELEGRAM_TOKEN)
youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)

def save_user(user_id):
    # នៅលើ Render ទិន្នន័យក្នុង file អាចនឹងបាត់បង់ពេល Restart បើមិនប្រើ Disk
    if not os.path.exists(USER_LIST_FILE):
        with open(USER_LIST_FILE, 'w') as f:
            f.write(f"{user_id}\n")
    else:
        with open(USER_LIST_FILE, 'r') as f:
            users = f.read().splitlines()
        if str(user_id) not in users:
            with open(USER_LIST_FILE, 'a') as f:
                f.write(f"{user_id}\n")

def get_all_users():
    if os.path.exists(USER_LIST_FILE):
        with open(USER_LIST_FILE, 'r') as f:
            return f.read().splitlines()
    return []

def search_youtube(query):
    try:
        request = youtube.search().list(
            q=query,
            part='snippet',
            maxResults=1,
            type='video'
        )
        response = request.execute()
        if response['items']:
            video_id = response['items'][0]['id']['videoId']
            title = response['items'][0]['snippet']['title']
            return f"https://www.youtube.com/watch?v={video_id}", title
    except Exception as e:
        print(f"YouTube Search Error: {e}")
    return None, None

def download_mp3(url, title):
    if not os.path.exists('downloads'):
        os.makedirs('downloads')
        
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': 'downloads/%(title)s.%(ext)s',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': True,
        'no_warnings': True,
        'nocheckcertificate': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }
    
    # បន្ថែម Cookies ប្រសិនបើមាន file cookies.txt
    if os.path.exists('cookies.txt'):
        ydl_opts['cookiefile'] = 'cookies.txt'
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        actual_filename = ydl.prepare_filename(info).rsplit('.', 1)[0] + ".mp3"
        return actual_filename

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    user_id = message.chat.id
    save_user(user_id)
    user_name = message.from_user.first_name
    welcome_text = f"Hi {user_name}\nសរសេរបទមក Ex: ស្រឡាញ់គេ10នាក់តែម្នាក់ឯង"
    bot.reply_to(message, welcome_text)

@bot.channel_post_handler(func=lambda message: str(message.chat.id) == CHANNEL_ID)
def handle_channel_post(message):
    users = get_all_users()
    count = 0
    for user_id in users:
        try:
            bot.send_message(user_id, message.text)
            count += 1
        except Exception as e:
            print(f"Could not send to {user_id}: {e}")
    bot.send_message(CHANNEL_ID, f"📢 Broadcast រួចរាល់! បានផ្ញើទៅកាន់អ្នកប្រើប្រាស់ចំនួន {count} នាក់។")

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    query = message.text
    user = message.from_user
    save_user(message.chat.id)
    
    user_info = f"{user.first_name} {user.last_name if user.last_name else ''} (@{user.username if user.username else 'N/A'})"
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    msg = bot.reply_to(message, f"កំពុងស្វែងរកបទ: {query}...")
    
    try:
        url, title = search_youtube(query)
        if url:
            log_text = f"🎵 **អ្នកប្រើប្រាស់រកបទចម្រៀង**\n" \
                       f"👤 ឈ្មោះ: {user_info}\n" \
                       f"🔍 បទដែលរក: {query}\n" \
                       f"✅ រកឃើញ: {title}\n" \
                       f"⏰ ម៉ោង: {current_time}"
            try:
                bot.send_message(CHANNEL_ID, log_text, parse_mode='Markdown')
            except Exception as log_error:
                print(f"Error sending log to channel: {log_error}")

            bot.edit_message_text(f"រកឃើញហើយ: {title}\nកំពុងទាញយក...", message.chat.id, msg.message_id)
            file_path = download_mp3(url, title)
            with open(file_path, 'rb') as audio:
                bot.send_audio(message.chat.id, audio, title=title)
            os.remove(file_path)
            bot.delete_message(message.chat.id, msg.message_id)
        else:
            bot.edit_message_text("សុំទោស! ខ្ញុំរកមិនឃើញបទចម្រៀងនេះទេ។", message.chat.id, msg.message_id)
    except Exception as e:
        bot.edit_message_text(f"មានបញ្ហាអ្វីមួយកើតឡើង: {str(e)}", message.chat.id, msg.message_id)

if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling()
