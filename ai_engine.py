from transformers import pipeline

# Initialisation des pipelines
print("🧠 Chargement du modèle de Sentiment Analysis uniquement...")

# On garde SEULEMENT l'analyse de sentiment (ça marche bien et c'est public)
sentiment_pipeline = pipeline("sentiment-analysis", model="lxyuan/distilbert-base-multilingual-cased-sentiments-student")

def analyze_article(text):
    try:
        # On coupe le texte s'il est trop long
        short_text = text[:512] 
        
        # 1. Analyse de sentiment
        sent_result = sentiment_pipeline(short_text)[0]
        label = sent_result['label'] # positive, negative, neutral
        score = sent_result['score']

        # 2. Résumé (Désactivé pour éviter le crash et gagner du temps)
        summary = "Résumé indisponible (Optimisation MVP)"

        return {
            "sentiment_label": label,
            "sentiment_score": score,
            "summary": summary
        }
    except Exception as e:
        print(f"Erreur IA: {e}")
        return {"sentiment_label": "NEUTRE", "sentiment_score": 0.5, "summary": "Erreur"}