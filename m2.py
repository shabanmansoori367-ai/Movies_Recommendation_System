import streamlit as st
import pandas as pd
import sqlite3
import requests

# ==========================================
# CONFIG
# ==========================================
OMDB_API_KEY = "YOUR_API_KEY_HERE"
st.set_page_config(page_title="Movie Recommender", layout="wide")

# ==========================================
# DATABASE (Login System)
# ==========================================
def init_db():
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT
        )
    """)
    conn.commit()
    conn.close()
init_db()

def register_user(username, password):
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO users VALUES (?,?)", (username, password))
        conn.commit()
        conn.close()
        return True
    except:
        conn.close()
        return False

def login_user(username, password):
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    data = cur.fetchone()
    conn.close()
    return data

# ==========================================
# LOAD MOVIE DATA (Corrected)
# ==========================================
df = pd.read_pickle("movies_df.pkl")          # main movie dataset
#similarity = pd.read_pickle("similarity.pkl")  # keep separate
#vectorizer = pd.read_pickle("vectorizer.pkl")  # keep separate

# ==========================================
# CLEAN TEXT
# ==========================================
def clean(text):
    return "".join(ch.lower() if ch.isalnum() else " " for ch in text)

# ==========================================
# SCORING FUNCTION
# ==========================================
def compute_score(movie, target):
    score = 0
    if isinstance(movie["genres"], str):
        score += len(set(movie["genres"].lower().split(",")) & set(target["genres"].lower().split(","))) * 3
    if isinstance(movie["cast_list"], list):
        score += len(set([c.lower() for c in movie["cast_list"]]) & set([c.lower() for c in target["cast_list"]])) * 2
    if str(movie["director"]).lower() == str(target["director"]).lower():
        score += 2
    d1 = set(clean(str(movie["description"])).split())
    d2 = set(clean(str(target["description"])).split())
    score += len(d1 & d2) * 0.25
    return score

# ==========================================
# RECOMMENDATION ENGINE
# ==========================================
def recommend(movie_name):
    movie_name = movie_name.lower()
    if movie_name not in df["title"].str.lower().values:
        return None
    target = df[df["title"].str.lower() == movie_name].iloc[0]
    df["score"] = df.apply(lambda x: compute_score(x, target), axis=1)
    rec = df.sort_values("score", ascending=False)[1:11]
    result = []
    for _, row in rec.iterrows():
        result.append({
            "title": row["title"],
            "description": row["description"][:300]+"..." if len(row["description"])>300 else row["description"],
            "type": row["type"]
        })
    return result

# ==========================================
# CSS FOR CARD STYLE
# ==========================================
st.markdown("""
<style>
.movie-card {
    background-color: #111;
    color: #fff;
    padding: 18px;
    border-radius: 12px;
    margin: 10px;
    width: 100%;
    box-shadow: 0 4px 12px rgba(0,0,0,0.5);
}
.movie-title { font-size: 18px; font-weight: bold; color: #4da6ff; }
.movie-desc { font-size: 14px; margin-top: 6px; color: #ccc; }
.movie-type { font-size: 13px; color: #aaa; margin-top: 6px; }
.movie-row { display: flex; flex-wrap: wrap; gap: 20px; }

.login-box, .signup-box {
    background-color: #111;
    padding: 30px;
    border-radius: 12px;
    width: 400px;
    margin: auto;
    margin-top: 60px;
    color: white;
    box-shadow: 0 4px 12px rgba(0,0,0,0.4);
}
.login-title {
    font-size: 28px;
    text-align: center;
    font-weight: bold;
    margin-bottom: 20px;
    color: #4da6ff;
}
</style>
""", unsafe_allow_html=True)

# ====================================================
# SESSION STATE FOR LOGIN
# ====================================================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""

# ====================================================
# LOGIN / SIGNUP UI
# ====================================================
if not st.session_state.logged_in:

    st.title("🎬 Movies Recommendation System")

    menu = ["Login", "Create Account"]
    choice = st.radio("", menu, horizontal=True)

    if choice == "Login":
        st.markdown("<div class='login-box'>", unsafe_allow_html=True)
        st.markdown("<div class='login-title'>Login</div>", unsafe_allow_html=True)

        user = st.text_input("Username")
        pwd = st.text_input("Password", type="password")

        if st.button("Login"):
            data = login_user(user, pwd)
            if data:
                st.session_state.logged_in = True
                st.session_state.username = user
                st.success("Login Successful! Redirecting...")
                st.rerun()

            else:
                st.error("Invalid username or password")

        st.markdown("</div>", unsafe_allow_html=True)

    else:  # Signup
        st.markdown("<div class='signup-box'>", unsafe_allow_html=True)
        st.markdown("<div class='login-title'>Create Account</div>", unsafe_allow_html=True)

        new_user = st.text_input("Choose Username")
        new_pwd = st.text_input("Choose Password", type="password")

        if st.button("Create Account"):
            if register_user(new_user, new_pwd):
                st.success("Account created successfully! Please login.")
            else:
                st.error("Username already exists!")

        st.markdown("</div>", unsafe_allow_html=True)

# ====================================================
# HOME RECOMMENDATION SCREEN (AFTER LOGIN)
# ====================================================
else:

    # TOP BAR WITH USERNAME + LOGOUT
    st.markdown(f"### 👋 Welcome, **{st.session_state.username}**")
    if st.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()


    # TITLE
    st.title("🎥 Movies Recommendation System")

    # SEARCH UI
    st.subheader("🔍 Search Movie")
    movie = st.text_input("Enter movie or TV show name")

    if st.button("Recommend"):
        results = recommend(movie)
        if not results:
            st.error(f"No recommendations found for {movie}")
        else:
            st.success(f"🎯 Recommendations for {movie}")

            st.markdown("<div class='movie-row'>", unsafe_allow_html=True)
            for m in results:
                st.markdown(f"""
                <div class="movie-card">
                    <div class="movie-title">{m['title']}</div>
                    <div class="movie-desc">{m['description']}</div>
                    <div class="movie-type">Type: {m['type']}</div>
                </div>
                """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

