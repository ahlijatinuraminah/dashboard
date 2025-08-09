from flask import Flask, render_template, request, redirect, url_for, flash
import pandas as pd
import matplotlib.pyplot as plt
import os
import google.generativeai as genai

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

EXPECTED_HEADERS = ["Tanggal", "Inflasi", "Suku Bunga", "Cadangan Devisa", "Transaksi"]

def valid_csv_header(df):
    cols = list(df.columns[:5])
    return all(cols[i].strip() == EXPECTED_HEADERS[i] for i in range(5))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    uploaded_file = request.files['file']
    if uploaded_file.filename == '':
        return redirect(url_for('index'))

    file_path = os.path.join(app.config['UPLOAD_FOLDER'], uploaded_file.filename)
    uploaded_file.save(file_path)

    if uploaded_file.filename.endswith('.csv'):
        try:
            df = pd.read_csv(file_path)
        except Exception:
            flash("Tidak dapat membaca file CSV.", "danger")
            return redirect(url_for('index'))

        if not valid_csv_header(df):
            flash(f"Header CSV tidak sesuai. Harus: {', '.join(EXPECTED_HEADERS)}", "danger")
            return redirect(url_for('index'))

        
        plt.figure()
        df.plot(x='Tanggal', y=['Inflasi', 'Suku Bunga'], kind='line')
        plt.title('Tren Inflasi & Suku Bunga')
        plt.xlabel('Tanggal')
        plt.ylabel('Persentase')
        plt.xticks(rotation=45)
        plt.tight_layout()
        line_path = os.path.join('static', 'line_chart.png')
        plt.savefig(line_path)

        plt.figure()
        df.plot(x='Tanggal', y=['Cadangan Devisa', 'Transaksi'], kind='bar')
        plt.title('Cadangan Devisa & Transaksi')
        plt.xlabel('Tanggal')
        plt.ylabel('Jumlah')
        plt.xticks(rotation=45)
        plt.tight_layout()
        bar_path = os.path.join('static', 'bar_chart.png')
        plt.savefig(bar_path)

        return render_template('dashboard.html', type='csv', line_chart=line_path, bar_chart=bar_path)

    elif uploaded_file.filename.endswith('.txt'):
        with open(file_path, 'r', encoding='utf-8') as f:
                    laporan = f.read()

        prompt = f"""
                Buat ringkasan isi laporan ini dalam 3–5 kalimat yang mudah dipahami, menyoroti poin-poin utama dan temuan penting. Sertakan insight atau rekomendasi strategis yang relevan bagi pengambilan keputusan manajemen Bank Indonesia. Gunakan bahasa yang ringkas, jelas, dan profesional.
                Teks laporan:
                {laporan}
                """

        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)

        return render_template('dashboard.html',
                                       grafik1=None,
                                       grafik2=None,
                                       ringkasan=response.text)
    else:
        return "Unsupported file type."

if __name__ == '__main__':
    app.run(debug=True)
