from flask import Flask, request, render_template, send_file, jsonify
import os
import uuid
import tempfile
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

app = Flask(__name__)

def create_mcq_video(mcq_data, output_path):
    clips = []
    for i, mcq in enumerate(mcq_data):
        # Image banayein (720x1280 - Mobile ke liye)
        img = Image.new('RGB', (720, 1280), color=(10, 10, 30))
        d = ImageDraw.Draw(img)
        
        try:
            font = ImageFont.truetype("arial.ttf", 40)
            font_small = ImageFont.truetype("arial.ttf", 28)
        except:
            font = ImageFont.load_default()
            font_small = font

        text = f"Q{i+1}. {mcq['question']}\n\n"
        for opt in ['a', 'b', 'c', 'd']:
            text += f"{opt.upper()}. {mcq[opt]}\n"
        text += f"\n✓ Correct: {mcq['answer']}"

        lines = text.split('\n')
        y = 80
        for line in lines:
            d.text((60, y), line, font=font if len(line) < 40 else font_small, fill=(255, 255, 255))
            y += 50 if len(line) < 40 else 35

        img_path = tempfile.NamedTemporaryFile(suffix=".png", delete=False).name
        img.save(img_path)

        tts = gTTS(text=text.replace('✓', 'correct'), lang='en', slow=False)
        audio_path = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
        tts.save(audio_path)

        audio_clip = AudioFileClip(audio_path)
        image_clip = ImageClip(img_path, duration=audio_clip.duration)
        video_clip = image_clip.set_audio(audio_clip)
        clips.append(video_clip)

    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile(
        output_path, 
        fps=20, 
        codec='libx264', 
        audio_codec='aac',
        ffmpeg_params=['-preset', 'ultrafast', '-crf', '30']
    )
    
    for clip in clips:
        try:
            os.remove(clip.filename)
            os.remove(clip.audio.filename)
        except: pass

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    try:
        data = request.get_json()
        mcqs = data.get('mcqs', [])
        if not mcqs or len(mcqs) > 5:
            return jsonify({'error': '1 to 5 MCQs hi daalo'}), 400

        temp_file = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
        temp_file.close()
        create_mcq_video(mcqs, temp_file.name)
        return jsonify({
            'success': True,
            'video_url': f'/download/{os.path.basename(temp_file.name)}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download(filename):
    temp_dir = tempfile.gettempdir()
    path = os.path.join(temp_dir, filename)
    if not os.path.exists(path):
        return "File not found", 404
    return send_file(path, as_attachment=True)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)