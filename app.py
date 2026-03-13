import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify
from gdeltdoc import GdeltDoc, Filters
from datetime import datetime, timedelta
from supabase import create_client, Client
from ai_engine import analyze_article

# Chargement des variables d'environnement
load_dotenv()

app = Flask(__name__)

# --- CONFIGURATION SUPABASE ---
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("Connecté à Supabase")
    except Exception as e:
        print(f"Erreur connexion Supabase : {e}")

# Fonction utilitaire date
def format_gdelt_date(date_str):
    try:
        dt = datetime.strptime(str(date_str), "%Y%m%dT%H%M%SZ")
        return dt.strftime("%d/%m/%Y")
    except:
        return str(date_str)[:10]

@app.route('/')
def home():
    return render_template('index.html')

# --- ROUTE HISTORIQUE ---
@app.route('/api/history', methods=['GET'])
def get_history():
    if not supabase:
        return jsonify([])
    try:
        response = supabase.table('searches').select('*').order('created_at', desc=True).limit(5).execute()
        return jsonify(response.data)
    except Exception as e:
        print(f"Erreur History: {e}")
        return jsonify([])

# --- ROUTE À LA UNE ---
@app.route('/api/headlines', methods=['GET'])
def headlines():
    # IMPORTANT : Il faut le 'return' ici !
    return perform_search("Economy")

# --- ROUTE ANALYSE ---
@app.route('/api/analyze', methods=['POST'])
def analyze():
    data = request.json
    topic = data.get('topic')
    
    if not topic:
        return jsonify({"error": "Sujet vide"}), 400

    # Sauvegarde Supabase
    if supabase:
        try:
            supabase.table('searches').insert({"query": topic}).execute()
        except Exception as e:
            print(f"Impossible de sauver la recherche: {e}")

    # IMPORTANT : Il faut le 'return' ici aussi !
    return perform_search(topic)

# --- MOTEUR DE RECHERCHE COMMUN ---
def perform_search(query):
    try:
        print(f"Recherche GDELT pour : {query}")
        
        # Filtres GDELT
        f = Filters(
            keyword=query,
            start_date=(datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'),
            end_date=datetime.now().strftime('%Y-%m-%d'),
            num_records=15
        )
        gd = GdeltDoc()
        articles_df = gd.article_search(f)

        # Si vide
        if articles_df is None or articles_df.empty:
            return jsonify({
                "articles": [],
                "stats": {"pos": 0, "neg": 0, "neu": 0, "total": 0},
                "sources": {}
            })

        results = []
        pos = neg = neu = 0
        sources = {}

        # Boucle sur les articles
        for i, row in articles_df.iterrows():
            try:
                title = row['title']
                analysis = analyze_article(title)
                
                # Sentiment
                label = analysis['sentiment_label'].upper()
                if 'POSITIVE' in label: 
                    pos += 1
                    clean_label = 'POSITIVE'
                elif 'NEGATIVE' in label: 
                    neg += 1
                    clean_label = 'NEGATIVE'
                else: 
                    neu += 1
                    clean_label = 'NEUTRAL'
                
                # Source
                src = row['domain']
                sources[src] = sources.get(src, 0) + 1

                results.append({
                    "title": title,
                    "source": src,
                    "url": row['url'],
                    "sentiment_label": clean_label,
                    "sentiment_score": analysis['sentiment_score'],
                    "summary": analysis['summary'],
                    "published_at": format_gdelt_date(row['seendate'])
                })
            except Exception as e:
                continue

        return jsonify({
            "articles": results,
            "stats": {
                "pos": pos, 
                "neg": neg, 
                "neu": neu, 
                "total": len(results)
            },
            "sources": sources
        })

    except Exception as e:
        print(f"Erreur critique perform_search : {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)