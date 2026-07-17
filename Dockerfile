FROM python:3.11-slim

# ត្រូវការ ffmpeg សម្រាប់ yt-dlp បម្លែងជា mp3
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY telegram_music_bot.py .

CMD ["python", "telegram_music_bot.py"]
