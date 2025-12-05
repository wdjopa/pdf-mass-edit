#!/usr/bin/env python3
"""
Script pour ajouter des noms à un PDF à des positions spécifiques.
"""

import os
import sys
import argparse
from PyPDF2 import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
import json


class PDFNameAdder:
    def __init__(self, template_pdf, output_dir="output", font_name="Helvetica", font_size=12):
        """
        Initialise le générateur de PDF avec noms.

        Args:
            template_pdf: Chemin vers le PDF template
            output_dir: Dossier de sortie pour les PDFs générés
            font_name: Nom de la police à utiliser
            font_size: Taille de la police
        """
        self.template_pdf = template_pdf
        self.output_dir = output_dir
        self.font_name = font_name
        self.font_size = font_size

        # Créer le dossier de sortie s'il n'existe pas
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def register_custom_font(self, font_path, font_name):
        """
        Enregistre une police personnalisée (fichier .ttf).

        Args:
            font_path: Chemin vers le fichier .ttf
            font_name: Nom à donner à la police
        """
        try:
            pdfmetrics.registerFont(TTFont(font_name, font_path))
            self.font_name = font_name
            print(f"Police personnalisée '{font_name}' enregistrée avec succès.")
        except Exception as e:
            print(f"Erreur lors de l'enregistrement de la police: {e}")
            print("Utilisation de la police par défaut.")

    def calculate_font_size_for_box(self, can, text, box_width, box_height, max_font_size):
        """
        Calcule la taille de police optimale pour que le texte tienne dans la bounding box.

        Args:
            can: Canvas reportlab
            text: Texte à mesurer
            box_width: Largeur de la bounding box
            box_height: Hauteur de la bounding box
            max_font_size: Taille de police maximale

        Returns:
            Taille de police optimale
        """
        font_size = max_font_size
        min_font_size = 4  # Taille minimale pour rester lisible

        while font_size >= min_font_size:
            can.setFont(self.font_name, font_size)
            text_width = can.stringWidth(text, self.font_name, font_size)
            text_height = font_size  # Approximation de la hauteur du texte

            # Ajouter une petite marge pour éviter que le texte touche les bords
            margin = 2
            if text_width <= (box_width - 2 * margin) and text_height <= (box_height - 2 * margin):
                return font_size

            font_size -= 0.5

        return min_font_size

    def create_overlay(self, text, x, y, page_width, page_height, bbox=None,
                      center_h=False, center_v=False, draw_border=False):
        """
        Crée un overlay PDF avec le texte à la position spécifiée.

        Args:
            text: Texte à ajouter
            x: Position X (en points, depuis le bas gauche) ou coin inférieur gauche de la bbox
            y: Position Y (en points, depuis le bas gauche) ou coin inférieur gauche de la bbox
            page_width: Largeur de la page
            page_height: Hauteur de la page
            bbox: Tuple (width, height) définissant une bounding box. Si fourni, le texte sera ajusté
            center_h: Centrer horizontalement dans la bbox
            center_v: Centrer verticalement dans la bbox
            draw_border: Dessiner une bordure autour de la bounding box

        Returns:
            BytesIO contenant le PDF overlay
        """
        packet = BytesIO()
        can = canvas.Canvas(packet, pagesize=(page_width, page_height))

        if bbox:
            box_width, box_height = bbox
            font_size = self.calculate_font_size_for_box(can, text, box_width, box_height, self.font_size)
            can.setFont(self.font_name, font_size)

            # Calculer la position du texte
            text_width = can.stringWidth(text, self.font_name, font_size)
            text_height = font_size

            # Position de base
            text_x = x
            text_y = y

            # Centrage horizontal
            if center_h:
                text_x = x + (box_width - text_width) / 2

            # Centrage vertical
            if center_v:
                text_y = y + (box_height - text_height) / 2

            # Dessiner le texte
            can.drawString(text_x, text_y, text)

            # Dessiner la bordure si demandé
            if draw_border:
                can.rect(x, y, box_width, box_height, stroke=1, fill=0)
        else:
            # Mode simple sans bounding box
            can.setFont(self.font_name, self.font_size)
            can.drawString(x, y, text)

        can.save()
        packet.seek(0)
        return packet

    def add_name_to_pdf(self, name, x, y, output_filename=None, page_number=0,
                       bbox=None, center_h=False, center_v=False, draw_border=False):
        """
        Ajoute un nom au PDF template et sauvegarde le résultat.

        Args:
            name: Nom à ajouter
            x: Position X (en points, depuis le bas gauche)
            y: Position Y (en points, depuis le bas gauche)
            output_filename: Nom du fichier de sortie (optionnel)
            page_number: Numéro de la page où ajouter le nom (0 = première page)
            bbox: Tuple (width, height) pour définir une bounding box
            center_h: Centrer horizontalement dans la bbox
            center_v: Centrer verticalement dans la bbox
            draw_border: Dessiner une bordure autour de la bounding box

        Returns:
            Chemin du fichier généré
        """
        # Lire le PDF template
        reader = PdfReader(self.template_pdf)
        writer = PdfWriter()

        # Obtenir les dimensions de la page
        page = reader.pages[page_number]
        page_width = float(page.mediabox.width)
        page_height = float(page.mediabox.height)

        # Créer l'overlay avec le nom
        overlay_packet = self.create_overlay(name, x, y, page_width, page_height,
                                            bbox, center_h, center_v, draw_border)
        overlay_reader = PdfReader(overlay_packet)
        overlay_page = overlay_reader.pages[0]

        # Fusionner les pages
        for i, page in enumerate(reader.pages):
            if i == page_number:
                page.merge_page(overlay_page)
            writer.add_page(page)

        # Générer le nom de fichier de sortie
        if output_filename is None:
            safe_name = "".join(c for c in name if c.isalnum() or c in (' ', '-', '_')).strip()
            output_filename = f"{safe_name}.pdf"

        output_path = os.path.join(self.output_dir, output_filename)

        # Sauvegarder le PDF
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)

        return output_path

    def process_names_list(self, names_list, x, y, page_number=0,
                          bbox=None, center_h=False, center_v=False, draw_border=False):
        """
        Traite une liste de noms et génère un PDF pour chacun.

        Args:
            names_list: Liste des noms à traiter
            x: Position X
            y: Position Y
            page_number: Numéro de la page
            bbox: Tuple (width, height) pour définir une bounding box
            center_h: Centrer horizontalement dans la bbox
            center_v: Centrer verticalement dans la bbox
            draw_border: Dessiner une bordure autour de la bounding box

        Returns:
            Liste des chemins des fichiers générés
        """
        generated_files = []
        total = len(names_list)

        print(f"\nTraitement de {total} noms...")

        for i, name in enumerate(names_list, 1):
            try:
                output_path = self.add_name_to_pdf(name, x, y, page_number=page_number,
                                                   bbox=bbox, center_h=center_h,
                                                   center_v=center_v, draw_border=draw_border)
                generated_files.append(output_path)
                print(f"[{i}/{total}] ✓ {name} -> {output_path}")
            except Exception as e:
                print(f"[{i}/{total}] ✗ Erreur pour '{name}': {e}")

        print(f"\n✓ {len(generated_files)} PDFs générés dans le dossier '{self.output_dir}'")
        return generated_files

    def process_names_with_positions(self, names_data):
        """
        Traite une liste de noms avec leurs positions individuelles.

        Args:
            names_data: Liste de dictionnaires avec les clés 'name', 'x', 'y', et optionnellement:
                       'page', 'bbox' (tuple [width, height]), 'center_h', 'center_v', 'draw_border'

        Returns:
            Liste des chemins des fichiers générés
        """
        generated_files = []
        total = len(names_data)

        print(f"\nTraitement de {total} noms avec positions personnalisées...")

        for i, data in enumerate(names_data, 1):
            try:
                name = data['name']
                x = data['x']
                y = data['y']
                page = data.get('page', 0)
                output_filename = data.get('output_filename')

                # Paramètres de bounding box
                bbox = None
                if 'bbox' in data and data['bbox']:
                    bbox = tuple(data['bbox'])
                center_h = data.get('center_h', False)
                center_v = data.get('center_v', False)
                draw_border = data.get('draw_border', False)

                output_path = self.add_name_to_pdf(name, x, y, output_filename, page,
                                                   bbox, center_h, center_v, draw_border)
                generated_files.append(output_path)

                bbox_info = f", bbox={bbox}" if bbox else ""
                print(f"[{i}/{total}] ✓ {name} (x={x}, y={y}{bbox_info}) -> {output_path}")
            except Exception as e:
                print(f"[{i}/{total}] ✗ Erreur pour '{data}': {e}")

        print(f"\n✓ {len(generated_files)} PDFs générés dans le dossier '{self.output_dir}'")
        return generated_files


def load_names_from_file(filepath):
    """
    Charge les noms depuis un fichier (txt, csv, ou json).

    Args:
        filepath: Chemin vers le fichier

    Returns:
        Liste de noms ou liste de dictionnaires
    """
    ext = os.path.splitext(filepath)[1].lower()

    if ext == '.txt':
        with open(filepath, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]

    elif ext == '.csv':
        import csv
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            return [row[0] for row in reader if row]

    elif ext == '.json':
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    else:
        raise ValueError(f"Format de fichier non supporté: {ext}")


def parse_arguments():
    """Parse les arguments de ligne de commande."""
    parser = argparse.ArgumentParser(
        description="Ajoute automatiquement des noms à un PDF template.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  %(prog)s -t template.pdf -n names.txt -x 200 -y 400
  %(prog)s --template mon_certificat.pdf --names liste.json --font-size 16
  %(prog)s -t template.pdf -n names.txt -x 200 -y 400 -o mes_pdfs/ --font-size 20
        """
    )

    parser.add_argument(
        '-t', '--template',
        required=True,
        help='Chemin vers le PDF template (requis)'
    )

    parser.add_argument(
        '-n', '--names',
        help='Chemin vers le fichier de noms (.txt, .csv, .json). Si non spécifié, cherche names.txt ou names.json'
    )

    parser.add_argument(
        '-o', '--output',
        default='output',
        help='Dossier de sortie pour les PDFs générés (défaut: output)'
    )

    parser.add_argument(
        '-x', '--x-position',
        type=float,
        default=200,
        help='Position X du texte en points (défaut: 200)'
    )

    parser.add_argument(
        '-y', '--y-position',
        type=float,
        default=400,
        help='Position Y du texte en points (défaut: 400)'
    )

    parser.add_argument(
        '-p', '--page',
        type=int,
        default=0,
        help='Numéro de la page où ajouter le nom (0 = première page, défaut: 0)'
    )

    parser.add_argument(
        '--font-name',
        default='Helvetica',
        help='Nom de la police à utiliser (défaut: Helvetica)'
    )

    parser.add_argument(
        '--font-size',
        type=int,
        default=14,
        help='Taille de la police (défaut: 14)'
    )

    parser.add_argument(
        '--font-file',
        help='Chemin vers un fichier de police personnalisée (.ttf)'
    )

    # Arguments pour la bounding box
    parser.add_argument(
        '--bbox-width',
        type=float,
        help='Largeur de la bounding box en points'
    )

    parser.add_argument(
        '--bbox-height',
        type=float,
        help='Hauteur de la bounding box en points'
    )

    parser.add_argument(
        '--center-h',
        action='store_true',
        help='Centrer le texte horizontalement dans la bounding box'
    )

    parser.add_argument(
        '--center-v',
        action='store_true',
        help='Centrer le texte verticalement dans la bounding box'
    )

    parser.add_argument(
        '--draw-border',
        action='store_true',
        help='Dessiner une bordure autour de la bounding box'
    )

    return parser.parse_args()


def main():
    """Fonction principale."""
    args = parse_arguments()

    # Vérifier si le template existe
    if not os.path.exists(args.template):
        print(f"ERREUR: Le fichier template '{args.template}' n'existe pas.")
        sys.exit(1)

    # Configuration de la bounding box
    bbox = None
    if args.bbox_width and args.bbox_height:
        bbox = (args.bbox_width, args.bbox_height)

    print(f"Template PDF: {args.template}")
    print(f"Dossier de sortie: {args.output}")
    print(f"Position: x={args.x_position}, y={args.y_position}")
    if bbox:
        print(f"Bounding box: {bbox[0]}x{bbox[1]} points")
        print(f"Centrage: horizontal={args.center_h}, vertical={args.center_v}")
        print(f"Bordure: {args.draw_border}")
    print(f"Page: {args.page}")
    print(f"Police: {args.font_name}, taille max: {args.font_size}")

    # Initialiser le générateur
    pdf_adder = PDFNameAdder(
        template_pdf=args.template,
        output_dir=args.output,
        font_name=args.font_name,
        font_size=args.font_size
    )

    # Enregistrer une police personnalisée si fournie
    if args.font_file:
        if os.path.exists(args.font_file):
            pdf_adder.register_custom_font(args.font_file, args.font_name)
        else:
            print(f"AVERTISSEMENT: Fichier de police '{args.font_file}' introuvable. Utilisation de la police par défaut.")

    # Déterminer le fichier de noms à utiliser
    names_file = None
    if args.names:
        if os.path.exists(args.names):
            names_file = args.names
        else:
            print(f"ERREUR: Le fichier de noms '{args.names}' n'existe pas.")
            sys.exit(1)
    else:
        # Chercher automatiquement names.txt ou names.json
        if os.path.exists("names.txt"):
            names_file = "names.txt"
        elif os.path.exists("names.json"):
            names_file = "names.json"

    # Traiter les noms
    if names_file:
        print(f"Chargement des noms depuis '{names_file}'...")
        names_data = load_names_from_file(names_file)

        # Si le JSON contient des positions individuelles
        if isinstance(names_data, list) and len(names_data) > 0 and isinstance(names_data[0], dict):
            pdf_adder.process_names_with_positions(names_data)
        else:
            # Si c'est juste une liste de noms
            pdf_adder.process_names_list(names_data, args.x_position, args.y_position, args.page,
                                        bbox, args.center_h, args.center_v, args.draw_border)
    else:
        print("ERREUR: Aucun fichier de noms trouvé.")
        print("Veuillez:")
        print("1. Spécifier un fichier avec -n/--names")
        print("2. Ou placer un fichier 'names.txt' ou 'names.json' dans le dossier courant")
        sys.exit(1)


if __name__ == "__main__":
    main()
