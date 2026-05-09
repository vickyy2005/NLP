from collections import Counter
from threading import Lock

from flask import Flask, render_template, request
import stanza

app = Flask(__name__)

SUPPORTED_LANGUAGES = {
    "hi": "Hindi",
    "en": "English",
    "mr": "Marathi",
    "ta": "Tamil",
    "te": "Telugu",
    "bn": "Bengali",
}

PIPELINE_PROCESSORS = "tokenize,pos"

downloaded_languages = set()
pipelines = {}
pipeline_lock = Lock()


def get_pipeline(lang_code):
    if lang_code not in SUPPORTED_LANGUAGES:
        lang_code = "hi"

    # Protect model download and pipeline creation from concurrent requests.
    with pipeline_lock:
        if lang_code not in downloaded_languages:
            try:
                stanza.download(lang_code, processors=PIPELINE_PROCESSORS, verbose=False)
            except Exception as e:
                print(f"Warning: Could not download Stanza resources for {lang_code}. Assuming it is already downloaded locally. Error: {e}")
            downloaded_languages.add(lang_code)

        if lang_code not in pipelines:
            pipelines[lang_code] = stanza.Pipeline(
                lang_code,
                processors=PIPELINE_PROCESSORS,
                verbose=False,
                download_method=None  # Do not attempt to connect to GitHub for resources.json
            )

    return pipelines[lang_code]


@app.route('/', methods=['GET', 'POST'])
def index():
    result = []
    text = ""
    selected_lang = "hi"
    stats = None
    error = None

    if request.method == 'POST':
        text = request.form['text'].strip()
        selected_lang = request.form.get('language', 'hi')
        try:
            nlp = get_pipeline(selected_lang)
            doc = nlp(text)

            for sentence in doc.sentences:
                for word in sentence.words:
                    result.append({
                        "word": word.text,
                        "pos": word.upos
                    })

            pos_counts = Counter(item["pos"] for item in result)
            stats = {
                "total_sentences": len(doc.sentences),
                "total_tokens": len(result),
                "unique_pos": len(pos_counts),
                "top_tags": pos_counts.most_common(6),
            }
        except Exception as exc:
            error = f"Analysis failed: {exc}"

    return render_template(
        'index.html',
        result=result,
        text=text,
        languages=SUPPORTED_LANGUAGES,
        selected_lang=selected_lang,
        stats=stats,
        error=error,
    )

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)