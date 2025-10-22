from flask import Flask, render_template, request, redirect, url_for
from azure.storage.blob import BlobServiceClient
import psycopg2
import os
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Azure Storage
AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = os.getenv("AZURE_STORAGE_CONTAINER")

blob_service_client = BlobServiceClient.from_connection_string(AZURE_STORAGE_CONNECTION_STRING)

# Ensure container exists
container_client = blob_service_client.get_container_client(CONTAINER_NAME)
try:
    container_client.get_container_properties()
except Exception:
    container_client = blob_service_client.create_container(CONTAINER_NAME)

# PostgreSQL
conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    database=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    port=int(os.getenv("DB_PORT", 5432))
)
cursor = conn.cursor()

# Create table if not exists
cursor.execute("""
CREATE TABLE IF NOT EXISTS learners (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100),
    phone VARCHAR(20),
    image_url TEXT
)
""")
conn.commit()

# Routes
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/add', methods=['POST'])
def add_learner():
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    image = request.files.get('image')

    image_url = None
    if image:
        filename = secure_filename(image.filename)
        blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=filename)
        blob_client.upload_blob(image, overwrite=True)
        image_url = blob_client.url

    cursor.execute(
        "INSERT INTO learners (name, email, phone, image_url) VALUES (%s, %s, %s, %s)",
        (name, email, phone, image_url)
    )
    conn.commit()

    return redirect(url_for('learners'))  # Safe redirect


@app.route('/learners/')
def learners():
    cursor.execute("SELECT name, email, phone, image_url FROM learners")
    learners_data = cursor.fetchall()
    return render_template('view.html', learners=learners_data)  # Using view.html


if __name__ == '__main__':
    port = int(os.getenv("PORT", os.getenv("FLASK_RUN_PORT", 5000)))
    app.run(host='0.0.0.0', port=port, debug=True)

