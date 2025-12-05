#!/usr/bin/env python3
"""
Application web Flask pour l'édition de masse de PDFs.
"""

import os
import uuid
import zipfile
from io import BytesIO
from flask import Flask, render_template, request, jsonify, send_file, session
from werkzeug.utils import secure_filename
from add_names_to_pdf import PDFNameAdder, load_names_from_file

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'temp_output'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# Créer les dossiers nécessaires
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf'}
ALLOWED_NAMES_EXTENSIONS = {'txt', 'json', 'csv'}


def allowed_file(filename, extensions):
    """Vérifie si le fichier a une extension autorisée."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in extensions


def generate_session_id():
    """Génère un ID de session unique."""
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
    return session['session_id']


@app.route('/')
def index():
    """Page d'accueil."""
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload_files():
    """Upload du PDF template et du fichier de noms."""
    try:
        # Vérifier les fichiers
        if 'pdf_file' not in request.files or 'names_file' not in request.files:
            return jsonify({'error': 'Fichiers manquants'}), 400

        pdf_file = request.files['pdf_file']
        names_file = request.files['names_file']

        if pdf_file.filename == '' or names_file.filename == '':
            return jsonify({'error': 'Aucun fichier sélectionné'}), 400

        if not allowed_file(pdf_file.filename, ALLOWED_EXTENSIONS):
            return jsonify({'error': 'Format PDF invalide'}), 400

        if not allowed_file(names_file.filename, ALLOWED_NAMES_EXTENSIONS):
            return jsonify({'error': 'Format de noms invalide'}), 400

        # Générer un ID de session
        session_id = generate_session_id()
        session_folder = os.path.join(app.config['UPLOAD_FOLDER'], session_id)
        os.makedirs(session_folder, exist_ok=True)

        # Sauvegarder les fichiers
        pdf_filename = secure_filename(pdf_file.filename)
        names_filename = secure_filename(names_file.filename)

        pdf_path = os.path.join(session_folder, 'template.pdf')
        names_path = os.path.join(session_folder, names_filename)

        pdf_file.save(pdf_path)
        names_file.save(names_path)

        # Charger les noms pour compter
        names_data = load_names_from_file(names_path)
        if isinstance(names_data, list):
            names_count = len(names_data)
        else:
            names_count = 0

        # Sauvegarder les chemins dans la session
        session['pdf_path'] = pdf_path
        session['names_path'] = names_path
        session['names_filename'] = names_filename

        return jsonify({
            'success': True,
            'session_id': session_id,
            'pdf_filename': pdf_filename,
            'names_filename': names_filename,
            'names_count': names_count,
            'pdf_url': f'/api/pdf/{session_id}'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/pdf/<session_id>')
def serve_pdf(session_id):
    """Sert le PDF uploadé."""
    try:
        pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], session_id, 'template.pdf')
        if not os.path.exists(pdf_path):
            return jsonify({'error': 'PDF non trouvé'}), 404
        return send_file(pdf_path, mimetype='application/pdf')
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/process', methods=['POST'])
def process_pdfs():
    """Génère les PDFs avec les noms."""
    try:
        data = request.get_json()

        # Récupérer les paramètres
        session_id = session.get('session_id')
        pdf_path = session.get('pdf_path')
        names_path = session.get('names_path')

        if not session_id or not pdf_path or not names_path:
            return jsonify({'error': 'Session invalide'}), 400

        # Paramètres de configuration
        x = float(data.get('x', 100))
        y = float(data.get('y', 100))
        bbox_width = data.get('bbox_width')
        bbox_height = data.get('bbox_height')
        font_name = data.get('font_name', 'Helvetica')
        font_size = int(data.get('font_size', 14))
        center_h = data.get('center_h', False)
        center_v = data.get('center_v', False)
        draw_border = data.get('draw_border', False)
        page = int(data.get('page', 0))

        bbox = None
        if bbox_width and bbox_height:
            bbox = (float(bbox_width), float(bbox_height))

        # Créer le dossier de sortie
        output_folder = os.path.join(app.config['OUTPUT_FOLDER'], session_id)
        os.makedirs(output_folder, exist_ok=True)

        # Initialiser le générateur
        pdf_adder = PDFNameAdder(
            template_pdf=pdf_path,
            output_dir=output_folder,
            font_name=font_name,
            font_size=font_size
        )

        # Charger les noms
        names_data = load_names_from_file(names_path)

        # Traiter les noms
        if isinstance(names_data, list) and len(names_data) > 0 and isinstance(names_data[0], dict):
            generated_files = pdf_adder.process_names_with_positions(names_data)
        else:
            generated_files = pdf_adder.process_names_list(
                names_data, x, y, page, bbox, center_h, center_v, draw_border
            )

        # Sauvegarder les fichiers générés dans la session
        session['generated_files'] = generated_files

        return jsonify({
            'success': True,
            'files_count': len(generated_files),
            'files': [os.path.basename(f) for f in generated_files]
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/preview', methods=['POST'])
def preview_pdf():
    """Génère un aperçu avec le premier nom."""
    try:
        data = request.get_json()

        session_id = session.get('session_id')
        pdf_path = session.get('pdf_path')
        names_path = session.get('names_path')

        if not session_id or not pdf_path or not names_path:
            return jsonify({'error': 'Session invalide'}), 400

        # Paramètres
        x = float(data.get('x', 100))
        y = float(data.get('y', 100))
        bbox_width = data.get('bbox_width')
        bbox_height = data.get('bbox_height')
        font_name = data.get('font_name', 'Helvetica')
        font_size = int(data.get('font_size', 14))
        center_h = data.get('center_h', False)
        center_v = data.get('center_v', False)
        draw_border = data.get('draw_border', True)  # Toujours activer pour preview
        page = int(data.get('page', 0))

        bbox = None
        if bbox_width and bbox_height:
            bbox = (float(bbox_width), float(bbox_height))

        # Créer un dossier temporaire pour la preview
        preview_folder = os.path.join(app.config['OUTPUT_FOLDER'], session_id, 'preview')
        os.makedirs(preview_folder, exist_ok=True)

        # Initialiser le générateur
        pdf_adder = PDFNameAdder(
            template_pdf=pdf_path,
            output_dir=preview_folder,
            font_name=font_name,
            font_size=font_size
        )

        # Charger le premier nom
        names_data = load_names_from_file(names_path)
        if isinstance(names_data, list) and len(names_data) > 0:
            if isinstance(names_data[0], dict):
                first_name = names_data[0]['name']
            else:
                first_name = names_data[0]
        else:
            return jsonify({'error': 'Aucun nom trouvé'}), 400

        # Générer la preview
        preview_path = pdf_adder.add_name_to_pdf(
            first_name, x, y, 'preview.pdf', page, bbox, center_h, center_v, draw_border
        )

        return send_file(preview_path, mimetype='application/pdf')

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/download')
def download_zip():
    """Télécharge tous les PDFs générés dans un ZIP."""
    try:
        generated_files = session.get('generated_files', [])

        if not generated_files:
            return jsonify({'error': 'Aucun fichier généré'}), 400

        # Créer un ZIP en mémoire
        memory_file = BytesIO()
        with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
            for file_path in generated_files:
                if os.path.exists(file_path):
                    arcname = os.path.basename(file_path)
                    zf.write(file_path, arcname)

        memory_file.seek(0)

        return send_file(
            memory_file,
            mimetype='application/zip',
            as_attachment=True,
            download_name='pdfs_generated.zip'
        )

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/cleanup', methods=['POST'])
def cleanup():
    """Nettoie les fichiers de la session."""
    try:
        session_id = session.get('session_id')
        if session_id:
            # Nettoyer les dossiers
            import shutil
            upload_folder = os.path.join(app.config['UPLOAD_FOLDER'], session_id)
            output_folder = os.path.join(app.config['OUTPUT_FOLDER'], session_id)

            if os.path.exists(upload_folder):
                shutil.rmtree(upload_folder)
            if os.path.exists(output_folder):
                shutil.rmtree(output_folder)

        session.clear()
        return jsonify({'success': True})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
