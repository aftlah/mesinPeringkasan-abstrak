import pandas as pd
import re
import nltk
import mysql.connector
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords

nltk.download("punkt")
nltk.download("stopwords")

STOPWORDS_ID = set(stopwords.words("indonesian"))

def koneksi_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="ringkasan"
    )

def simpan_batch_ke_database(data):
    if not data:
        return

    conn = koneksi_db()
    cursor = conn.cursor()

    sql = "INSERT INTO tb_kalimat (kalimat, bobot) VALUES (%s, %s)"
    cursor.executemany(sql, data)

    conn.commit()
    cursor.close()
    conn.close()

# SPLIT KALIMAT
def split_kalimat(text):
    return re.split(r'(?<=[.!?])\s+', text.lower())

# PREPROCESS
def preprocess_text(text):
    tokens = word_tokenize(text)
    return [t for t in tokens if t.isalpha() and t not in STOPWORDS_ID]

# TF
# tf(wi) = jumlah kemunculan term / total term semua kalimat
def hitung_tf(kata, semua_kata):
    return semua_kata.count(kata) / len(semua_kata)

# IDF
# idf(wi) = jumlah kalimat / jumlah kalimat yang memuat term
def hitung_idf(kata, daftar_kalimat_token):
    N = len(daftar_kalimat_token)
    df = sum(1 for kalimat in daftar_kalimat_token if kata in kalimat)
    return N / df if df != 0 else 0

# THRESHOLD
def hitung_threshold(daftar_kalimat_token):
    total_kata = sum(len(k) for k in daftar_kalimat_token)
    threshold = total_kata / len(daftar_kalimat_token)

    print("\n" + "=" * 75)
    print(f"THRESHOLD GLOBAL: {threshold:.4f} (Total Kata: {total_kata} / Total Kalimat: {len(daftar_kalimat_token)})")
    print("=" * 75)

    return threshold

# NF
def hitung_nf(kalimat_token, threshold):
    return max(threshold, len(kalimat_token))

# HITUNG BOBOT KALIMAT
def hitung_bobot_kalimat(kalimat, kalimat_token, semua_kata, daftar_kalimat_token, threshold, idx):
    print(f"\nPROSES KALIMAT [{idx + 1}]: {kalimat}")
    sigma_w = 0

    for kata in kalimat_token:
        tf = hitung_tf(kata, semua_kata)
        idf = hitung_idf(kata, daftar_kalimat_token)
        w_wi = tf * idf
        sigma_w += w_wi

        print(f"      [TF]  '{kata:<10}' | Hasil: {tf:.6f}")
        print(f"      [IDF] '{kata:<10}' | N:{len(daftar_kalimat_token):<3} | df:{sum(1 for k in daftar_kalimat_token if kata in k):<3} | Hasil: {idf:.6f}")
        print(f"      => W(wi) '{kata}': {w_wi:.6f}")

    nf = hitung_nf(kalimat_token, threshold)
    w_s = sigma_w / nf

    print(f"   RESULT nf(S): {nf:.4f} | Sigma W(wi): {sigma_w:.6f} | W(S): {w_s:.6f}")
    print("-" * 75)

    return w_s

# MAIN PROCESS
def proses_ringkasan_excel(path_excel):
    df = pd.read_excel(path_excel, header=None)
    abstracts = df[0].dropna().astype(str).tolist()

    kalimat_asli = []
    kalimat_token = []

    # Pecah abstrak menjadi kalimat
    for abstrak in abstracts:
        for s in split_kalimat(abstrak):
            tokens = preprocess_text(s)
            if tokens:
                kalimat_asli.append(s)
                kalimat_token.append(tokens)

    # Gabungkan semua kata
    semua_kata = []
    for t in kalimat_token:
        semua_kata.extend(t)

    # Hitung threshold
    threshold = hitung_threshold(kalimat_token)

    # Simpan hasil untuk batch insert
    data_db = []

    # Proses setiap kalimat
    for i in range(len(kalimat_token)):
        bobot = hitung_bobot_kalimat(
            kalimat_asli[i],
            kalimat_token[i],
            semua_kata,
            kalimat_token,
            threshold,
            i
        )
        data_db.append((kalimat_asli[i], bobot))

    print("\nMENYIMPAN DATA KE DATABASE (BATCH)...")
    simpan_batch_ke_database(data_db)
    print("SELESAI MENYIMPAN DATA.")

    # STATISTIK AKHIR
    total_abstrak = len(abstracts)
    total_kalimat = len(kalimat_token)
    total_kata = len(semua_kata)

    stats = {
        "total_abstrak": total_abstrak,
        "total_kalimat": total_kalimat,
        "total_kata": total_kata,
        "threshold": threshold
    }

    print("\n" + "=" * 67)
    print("RINGKASAN STATISTIK")
    print(f"Jumlah Abstrak : {total_abstrak}")
    print(f"Jumlah Kalimat : {total_kalimat}")
    print(f"Jumlah Kata    : {total_kata}")
    print("=" * 67)
    
    return data_db, stats

if __name__ == "__main__":
    proses_ringkasan_excel("data.xlsx")
