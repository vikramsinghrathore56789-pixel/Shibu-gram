from flask import Flask, request, redirect, render_template_string, session, send_from_directory
import sqlite3
import os
import random
import time
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'shibu_super_secret_key'

UPLOAD_FOLDER = 'uploads'
ALLOWED_IMAGE = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_VIDEO = {'mp4', 'webm', 'mkv', 'mov'}
ALLOWED_AUDIO = {'mp3', 'wav', 'ogg', 'm4a'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def get_ext(filename):
    return filename.rsplit('.', 1)[1].lower() if '.' in filename else ''

def init_db():
    conn = sqlite3.connect('app.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            phone TEXT NOT NULL,
            is_verified INTEGER DEFAULT 0
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            content TEXT NOT NULL,
            media_path TEXT,
            media_type TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            image_path TEXT NOT NULL,
            audio_path TEXT,
            timestamp INTEGER
        )
    ''')
    conn.commit()
    conn.close()

init_db()

HTML_LAYOUT = '''
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Shibu Gram</title>
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Poppins', sans-serif; }
        body { background: #0f172a; color: #f8fafc; min-height: 100vh; padding: 15px; display: flex; justify-content: center; }
        .container { width: 100%; max-width: 480px; }
        .glass-card { background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 16px; padding: 20px; margin-bottom: 20px; }
        h2 { font-size: 22px; font-weight: 700; background: linear-gradient(45deg, #f09433, #dc2743, #bc1888); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        input[type="text"], input[type="password"], textarea { width: 100%; background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(255, 255, 255, 0.15); color: white; padding: 10px 12px; border-radius: 8px; margin-bottom: 10px; font-size: 14px; outline: none; }
        .btn { width: 100%; background: linear-gradient(45deg, #e6683c, #bc1888); color: white; border: none; padding: 10px; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; }
        .msg { color: #ef4444; margin-bottom: 10px; font-size: 13px; text-align: center; }
        .link { color: #38bdf8; text-decoration: none; font-size: 13px; display: inline-block; margin-top: 10px; }
        
        .navbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
        .search-bar { display: flex; gap: 8px; margin-bottom: 15px; }
        .search-bar input { margin-bottom: 0; }
        .search-bar button { width: 80px; background: #38bdf8; color: #0f172a; border: none; border-radius: 8px; font-weight: 600; }

        .story-container { display: flex; gap: 12px; overflow-x: auto; padding-bottom: 10px; margin-bottom: 15px; }
        .story-item { text-align: center; flex-shrink: 0; text-decoration: none; color: white; }
        .story-ring { width: 65px; height: 65px; border-radius: 50%; padding: 3px; background: linear-gradient(45deg, #f09433, #dc2743, #bc1888); display: flex; align-items: center; justify-content: center; }
        .story-avatar { width: 100%; height: 100%; border-radius: 50%; background: #1e293b; display: flex; align-items: center; justify-content: center; font-weight: bold; overflow: hidden; border: 2px solid #0f172a; }
        .story-user { font-size: 11px; margin-top: 4px; max-width: 65px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

        .insta-post { background: #1e293b; border-radius: 16px; overflow: hidden; margin-bottom: 20px; border: 1px solid rgba(255, 255, 255, 0.08); }
        .post-header { padding: 12px; display: flex; align-items: center; gap: 10px; text-decoration: none; color: white; }
        .avatar { width: 35px; height: 35px; background: linear-gradient(45deg, #f09433, #bc1888); border-radius: 50%; display: flex; justify-content: center; align-items: center; font-weight: bold; }
        .post-media { width: 100%; max-height: 420px; object-fit: cover; display: block; }
        .post-body { padding: 12px; }

        .story-viewer { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: #000; z-index: 200; display: flex; flex-direction: column; align-items: center; justify-content: center; }
        .story-viewer img { max-width: 100%; max-height: 70vh; border-radius: 12px; }
        .close-btn { position: absolute; top: 20px; right: 20px; color: white; text-decoration: none; font-size: 24px; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">

        {% if page == 'signup' %}
            <div class="glass-card" style="text-align: center;">
                <h2>Create Account 🚀</h2>
                {% if msg %}<p class="msg">{{ msg }}</p>{% endif %}
                <form action="/signup" method="POST">
                    <input type="text" name="username" placeholder="Choose Username" required>
                    <input type="password" name="password" placeholder="Create Password" required>
                    <input type="text" name="phone" placeholder="Phone Number (+91...)" required>
                    <button type="submit" class="btn">Sign Up & Get OTP</button>
                </form>
                <a href="/login" class="link">Pehle se Account hai? Login</a>
            </div>

        {% elif page == 'verify' %}
            <div class="glass-card" style="text-align: center;">
                <h2>Phone Verification 📱</h2>
                <p style="font-size: 13px; color: #94a3b8; margin-bottom: 12px;">
                   Verification Code (OTP): <strong style="color: #4ade80; font-size: 18px;">{{ otp }}</strong>
                </p>
                {% if msg %}<p class="msg">{{ msg }}</p>{% endif %}
                <form action="/verify" method="POST">
                    <input type="text" name="code" placeholder="Enter OTP Code" required>
                    <button type="submit" class="btn">Verify Phone</button>
                </form>
            </div>

        {% elif page == 'login' %}
            <div class="glass-card" style="text-align: center;">
                <h2>Login to Shibu Gram 🔑</h2>
                {% if msg %}<p class="msg">{{ msg }}</p>{% endif %}
                <form action="/login" method="POST">
                    <input type="text" name="username" placeholder="Username" required>
                    <input type="password" name="password" placeholder="Password" required>
                    <button type="submit" class="btn">Login</button>
                </form>
                <a href="/signup" class="link">Naya Account Banayein</a>
            </div>

        {% elif page == 'feed' %}
            <div class="navbar">
                <h2>📸 Shibu Gram</h2>
                <a href="/logout" style="color: #ef4444; text-decoration: none; font-size: 13px; font-weight: 600;">Logout (@{{ user }})</a>
            </div>

            <!-- Search Bar -->
            <form action="/search" method="GET" class="search-bar">
                <input type="text" name="q" placeholder="Search Username..." required>
                <button type="submit">Search</button>
            </form>

            <!-- Story Section -->
            <div class="story-container">
                <a href="/add_story" class="story-item">
                    <div class="story-ring" style="background: #334155;">
                        <div class="story-avatar" style="font-size: 20px; color: #38bdf8;">+</div>
                    </div>
                    <div class="story-user">Add Story</div>
                </a>

                {% for st in stories %}
                    <a href="/view_story/{{ st[0] }}" class="story-item">
                        <div class="story-ring">
                            <div class="story-avatar">{{ st[1][0] | upper }}</div>
                        </div>
                        <div class="story-user">@{{ st[1] }}</div>
                    </a>
                {% endfor %}
            </div>

            <!-- Create Post Box (Photo / Video / Text) -->
            <div class="glass-card">
                <h3 style="margin-bottom: 10px; font-size: 14px; color: #cbd5e1;">Create New Post</h3>
                <form action="/add" method="POST" enctype="multipart/form-data">
                    <textarea name="content" placeholder="Write caption or text post..." rows="2" required></textarea>
                    <label style="font-size: 12px; color: #94a3b8;">Select Photo or Video (Optional):</label>
                    <input type="file" name="media" accept="image/*,video/*" style="margin-bottom: 10px; display: block;">
                    <button type="submit" class="btn">Share Post ✨</button>
                </form>
            </div>

            <h3 style="margin-bottom: 10px; font-size: 15px; color: #94a3b8;">Feed</h3>

            <!-- Posts Feed -->
            {% for post in posts %}
                <div class="insta-post">
                    <a href="/profile/{{ post[1] }}" class="post-header">
                        <div class="avatar">{{ post[1][0] | upper }}</div>
                        <div style="font-weight: 600;">@{{ post[1] }}</div>
                    </a>
                    
                    {% if post[3] %}
                        {% if post[4] == 'video' %}
                            <video controls class="post-media">
                                <source src="/uploads/{{ post[3] }}">
                                Your browser does not support video tag.
                            </video>
                        {% else %}
                            <img src="/uploads/{{ post[3] }}" class="post-media">
                        {% endif %}
                    {% endif %}

                    <div class="post-body">
                        <p><strong><a href="/profile/{{ post[1] }}" style="color: white; text-decoration: none;">@{{ post[1] }}</a></strong> {{ post[2] }}</p>
                    </div>
                </div>
            {% endfor %}

        {% elif page == 'add_story' %}
            <div class="glass-card">
                <h2>Add Story with Song 🎵</h2>
                <form action="/add_story" method="POST" enctype="multipart/form-data">
                    <label style="font-size: 12px; color: #cbd5e1; display: block; margin-top: 10px;">Select Story Photo:</label>
                    <input type="file" name="story_photo" accept="image/*" required>
                    
                    <label style="font-size: 12px; color: #cbd5e1; display: block; margin-top: 10px;">Select Background Music (Audio/MP3):</label>
                    <input type="file" name="story_audio" accept="audio/*">
                    
                    <button type="submit" class="btn" style="margin-top: 15px;">Post Story 🚀</button>
                </form>
                <a href="/" class="link">Back to Feed</a>
            </div>

        {% elif page == 'view_story' %}
            <div class="story-viewer">
                <a href="/" class="close-btn">&times;</a>
                <p style="margin-bottom: 15px; font-size: 18px; font-weight: 600;">@{{ story[1] }}'s Story</p>
                
                <img src="/uploads/{{ story[2] }}" alt="Story Photo">

                {% if story[3] %}
                    <div style="margin-top: 20px; width: 80%;">
                        <p style="font-size: 12px; color: #38bdf8; text-align: center; margin-bottom: 5px;">🎵 Playing Song</p>
                        <audio controls autoplay style="width: 100%;">
                            <source src="/uploads/{{ story[3] }}">
                            Your browser does not support audio.
                        </audio>
                    </div>
                {% endif %}
            </div>

        {% elif page == 'profile' %}
            <div style="margin-bottom: 15px;">
                <a href="/" style="color: #38bdf8; text-decoration: none; font-size: 13px;">&larr; Back to Feed</a>
            </div>

            <div class="glass-card" style="text-align: center;">
                <div class="avatar" style="width: 70px; height: 70px; font-size: 28px; margin: 0 auto 10px auto;">{{ profile_user[1][0] | upper }}</div>
                <h2 style="margin-bottom: 5px;">@{{ profile_user[1] }}</h2>
                <p style="font-size: 13px; color: #94a3b8;">Phone: {{ profile_user[3] }}</p>
                <div style="margin-top: 15px; font-size: 14px; font-weight: 600; color: #cbd5e1;">
                   Total Posts: {{ posts | length }}
                </div>
            </div>

            <h3 style="margin-bottom: 12px; font-size: 15px; color: #94a3b8;">Posts by @{{ profile_user[1] }}</h3>

            {% for post in posts %}
                <div class="insta-post">
                    {% if post[3] %}
                        {% if post[4] == 'video' %}
                            <video controls class="post-media">
                                <source src="/uploads/{{ post[3] }}">
                            </video>
                        {% else %}
                            <img src="/uploads/{{ post[3] }}" class="post-media">
                        {% endif %}
                    {% endif %}
                    <div class="post-body">
                        <p><strong>@{{ post[1] }}</strong> {{ post[2] }}</p>
                    </div>
                </div>
            {% endfor %}

        {% elif page == 'search_results' %}
            <div style="margin-bottom: 15px;">
                <a href="/" style="color: #38bdf8; text-decoration: none; font-size: 13px;">&larr; Back to Feed</a>
            </div>
            <h2>Search Results for "{{ query }}"</h2>
            <div style="margin-top: 15px;">
                {% if users %}
                    {% for u in users %}
                        <a href="/profile/{{ u[1] }}" class="glass-card" style="display: flex; align-items: center; gap: 15px; text-decoration: none; color: white; padding: 12px; margin-bottom: 10px;">
                            <div class="avatar">{{ u[1][0] | upper }}</div>
                            <div>
                                <div style="font-weight: 600;">@{{ u[1] }}</div>
                                <div style="font-size: 12px; color: #94a3b8;">View Profile</div>
                            </div>
                        </a>
                    {% endfor %}
                {% else %}
                    <p style="color: #94a3b8; font-size: 14px; margin-top: 10px;">Koi user nahi mila!</p>
                {% endif %}
            </div>
        {% endif %}

    </div>
</body>
</html>
'''

@app.route('/')
def home():
    if 'username' in session:
        conn = sqlite3.connect('app.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM posts ORDER BY id DESC')
        posts = cursor.fetchall()
        
        cursor.execute('SELECT * FROM stories ORDER BY id DESC')
        stories = cursor.fetchall()
        conn.close()
        return render_template_string(HTML_LAYOUT, page='feed', user=session['username'], posts=posts, stories=stories)
    return redirect('/login')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username'].strip().lower()
        password = request.form['password']
        phone = request.form['phone']
        
        conn = sqlite3.connect('app.db')
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO users (username, password, phone) VALUES (?, ?, ?)', (username, password, phone))
            conn.commit()
            conn.close()
            
            otp = random.randint(1000, 9999)
            session['temp_user'] = username
            session['otp'] = str(otp)
            return redirect('/verify')
        except sqlite3.IntegrityError:
            conn.close()
            return render_template_string(HTML_LAYOUT, page='signup', msg="Username pehle se maujood hai!")
            
    return render_template_string(HTML_LAYOUT, page='signup')

@app.route('/verify', methods=['GET', 'POST'])
def verify():
    if 'temp_user' not in session:
        return redirect('/signup')
        
    if request.method == 'POST':
        user_code = request.form['code']
        if user_code == session.get('otp'):
            conn = sqlite3.connect('app.db')
            cursor = conn.cursor()
            cursor.execute('UPDATE users SET is_verified = 1 WHERE username = ?', (session['temp_user'],))
            conn.commit()
            conn.close()
            
            session.pop('otp', None)
            session.pop('temp_user', None)
            return render_template_string(HTML_LAYOUT, page='login', msg="Account Verified! Login karein.")
        else:
            return render_template_string(HTML_LAYOUT, page='verify', otp=session.get('otp'), msg="Galat OTP Code!")
            
    return render_template_string(HTML_LAYOUT, page='verify', otp=session.get('otp'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip().lower()
        password = request.form['password']
        
        conn = sqlite3.connect('app.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            if user[4] == 1:
                session['username'] = username
                return redirect('/')
            else:
                return render_template_string(HTML_LAYOUT, page='login', msg="Pehle Phone OTP Verify karein!")
        else:
            return render_template_string(HTML_LAYOUT, page='login', msg="Galat Username ya Password!")
            
    return render_template_string(HTML_LAYOUT, page='login')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect('/login')

@app.route('/search')
def search():
    if 'username' not in session:
        return redirect('/login')
    query = request.args.get('q', '').strip().lower()
    conn = sqlite3.connect('app.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username LIKE ?', ('%' + query + '%',))
    users = cursor.fetchall()
    conn.close()
    return render_template_string(HTML_LAYOUT, page='search_results', users=users, query=query)

@app.route('/profile/<username>')
def profile(username):
    if 'username' not in session:
        return redirect('/login')
    conn = sqlite3.connect('app.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    
    if not user:
        conn.close()
        return "User not found", 404
        
    cursor.execute('SELECT * FROM posts WHERE username = ? ORDER BY id DESC', (username,))
    posts = cursor.fetchall()
    conn.close()
    return render_template_string(HTML_LAYOUT, page='profile', profile_user=user, posts=posts)

@app.route('/add', methods=['POST'])
def add_post():
    if 'username' not in session:
        return redirect('/login')
        
    content = request.form['content']
    file = request.files.get('media')
    
    filename = None
    media_type = None

    if file and file.filename != '':
        ext = get_ext(file.filename)
        filename = f"{int(time.time())}_{secure_filename(file.filename)}"
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        if ext in ALLOWED_VIDEO:
            media_type = 'video'
        else:
            media_type = 'image'

    conn = sqlite3.connect('app.db')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO posts (username, content, media_path, media_type) VALUES (?, ?, ?, ?)', 
                   (session['username'], content, filename, media_type))
    conn.commit()
    conn.close()
    return redirect('/')

@app.route('/add_story', methods=['GET', 'POST'])
def add_story():
    if 'username' not in session:
        return redirect('/login')

    if request.method == 'POST':
        photo = request.files.get('story_photo')
        audio = request.files.get('story_audio')

        photo_filename = None
        audio_filename = None

        if photo and photo.filename != '':
            photo_filename = f"story_{int(time.time())}_{secure_filename(photo.filename)}"
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], photo_filename))

        if audio and audio.filename != '':
            audio_filename = f"audio_{int(time.time())}_{secure_filename(audio.filename)}"
            audio.save(os.path.join(app.config['UPLOAD_FOLDER'], audio_filename))

        if photo_filename:
            conn = sqlite3.connect('app.db')
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO stories (username, image_path, audio_path, timestamp) VALUES (?, ?, ?, ?)',
                (session['username'], photo_filename, audio_filename, int(time.time()))
            )
            conn.commit()
            conn.close()

        return redirect('/')

    return render_template_string(HTML_LAYOUT, page='add_story')

@app.route('/view_story/<int:story_id>')
def view_story(story_id):
    if 'username' not in session:
        return redirect('/login')
    conn = sqlite3.connect('app.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM stories WHERE id = ?', (story_id,))
    story = cursor.fetchone()
    conn.close()

    if not story:
        return "Story not found", 404

    return render_template_string(HTML_LAYOUT, page='view_story', story=story)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
