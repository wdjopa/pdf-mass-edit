// Configuration globale
pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';

// État de l'application
const appState = {
    pdfUrl: null,
    pdfDoc: null,
    currentPage: 1,
    pageCount: 0,
    scale: 1,
    canvas: null,
    ctx: null,
    bboxStart: null,
    bboxEnd: null,
    isDrawing: false,
    sessionId: null,
    namesCount: 0
};

// Initialisation
document.addEventListener('DOMContentLoaded', function() {
    initializeEventListeners();
    initializePdfCanvas();
});

function initializeEventListeners() {
    // Upload
    document.getElementById('pdf-file').addEventListener('change', handleFileSelect);
    document.getElementById('names-file').addEventListener('change', handleFileSelect);
    document.getElementById('upload-btn').addEventListener('click', handleUpload);

    // Bounding box
    const canvas = document.getElementById('pdf-canvas');
    canvas.addEventListener('mousedown', handleMouseDown);
    canvas.addEventListener('mousemove', handleMouseMove);
    canvas.addEventListener('mouseup', handleMouseUp);
    document.getElementById('clear-bbox-btn').addEventListener('click', clearBbox);

    // Paramètres - mise à jour automatique de la bbox
    ['x-position', 'y-position', 'bbox-width', 'bbox-height'].forEach(id => {
        document.getElementById(id).addEventListener('input', updateBboxFromInputs);
    });

    // Preview et génération
    document.getElementById('preview-btn').addEventListener('click', handlePreview);
    document.getElementById('generate-btn').addEventListener('click', handleGenerate);
    document.getElementById('download-btn').addEventListener('click', handleDownload);
    document.getElementById('reset-btn').addEventListener('click', handleReset);

    // Modal
    document.querySelector('.close').addEventListener('click', closeModal);
    document.getElementById('preview-modal').addEventListener('click', function(e) {
        if (e.target === this) closeModal();
    });
}

function initializePdfCanvas() {
    appState.canvas = document.getElementById('pdf-canvas');
    appState.ctx = appState.canvas.getContext('2d');
}

// Gestion des fichiers
function handleFileSelect(e) {
    const file = e.target.files[0];
    const fileNameSpan = e.target.id === 'pdf-file' ? 'pdf-filename' : 'names-filename';
    if (file) {
        document.getElementById(fileNameSpan).textContent = file.name;
    }
}

async function handleUpload() {
    const pdfFile = document.getElementById('pdf-file').files[0];
    const namesFile = document.getElementById('names-file').files[0];

    if (!pdfFile || !namesFile) {
        showStatus('upload-status', 'Veuillez sélectionner les deux fichiers', 'error');
        return;
    }

    const uploadBtn = document.getElementById('upload-btn');
    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<span class="loading"></span> Téléchargement...';

    const formData = new FormData();
    formData.append('pdf_file', pdfFile);
    formData.append('names_file', namesFile);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            appState.sessionId = data.session_id;
            appState.pdfUrl = data.pdf_url;
            appState.namesCount = data.names_count;

            showStatus('upload-status', `✓ Fichiers téléchargés avec succès! ${data.names_count} noms trouvés.`, 'success');

            // Mettre à jour l'interface
            document.getElementById('names-count').textContent = data.names_count;
            document.getElementById('loaded-names-file').textContent = data.names_filename;

            // Charger le PDF
            await loadPdf(data.pdf_url);

            // Afficher les sections suivantes
            document.getElementById('config-section').style.display = 'block';
            document.getElementById('generate-section').style.display = 'block';

            // Scroll vers la section config
            document.getElementById('config-section').scrollIntoView({ behavior: 'smooth' });
        } else {
            showStatus('upload-status', `Erreur: ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus('upload-status', `Erreur: ${error.message}`, 'error');
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Continuer';
    }
}

// Chargement du PDF
async function loadPdf(url) {
    try {
        const loadingTask = pdfjsLib.getDocument(url);
        appState.pdfDoc = await loadingTask.promise;
        appState.pageCount = appState.pdfDoc.numPages;
        await renderPage(1);
    } catch (error) {
        console.error('Erreur lors du chargement du PDF:', error);
    }
}

async function renderPage(pageNum) {
    const page = await appState.pdfDoc.getPage(pageNum);
    const viewport = page.getViewport({ scale: appState.scale });

    // Ajuster la taille du canvas au viewport
    appState.canvas.height = viewport.height;
    appState.canvas.width = viewport.width;

    // Ajuster la taille du container overlay
    const container = document.getElementById('pdf-canvas-container');
    container.style.width = viewport.width + 'px';
    container.style.height = viewport.height + 'px';

    const renderContext = {
        canvasContext: appState.ctx,
        viewport: viewport
    };

    await page.render(renderContext).promise;
    appState.currentPage = pageNum;

    // Redessiner la bbox si elle existe
    if (appState.bboxStart && appState.bboxEnd) {
        drawBbox(appState.bboxStart, appState.bboxEnd);
    }
}

// Gestion de la bounding box avec la souris
function handleMouseDown(e) {
    const rect = appState.canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    appState.isDrawing = true;
    appState.bboxStart = { x, y };
    appState.bboxEnd = { x, y };
}

function handleMouseMove(e) {
    if (!appState.isDrawing) return;

    const rect = appState.canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    appState.bboxEnd = { x, y };
    drawBbox(appState.bboxStart, appState.bboxEnd);
}

function handleMouseUp(e) {
    if (!appState.isDrawing) return;

    appState.isDrawing = false;

    const rect = appState.canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    appState.bboxEnd = { x, y };
    drawBbox(appState.bboxStart, appState.bboxEnd);

    // Convertir en coordonnées PDF (origine en bas à gauche)
    updateInputsFromBbox();
}

function drawBbox(start, end) {
    const selector = document.getElementById('bbox-selector');

    const x = Math.min(start.x, end.x);
    const y = Math.min(start.y, end.y);
    const width = Math.abs(end.x - start.x);
    const height = Math.abs(end.y - start.y);

    selector.style.left = x + 'px';
    selector.style.top = y + 'px';
    selector.style.width = width + 'px';
    selector.style.height = height + 'px';
    selector.classList.add('active');
}

function clearBbox() {
    appState.bboxStart = null;
    appState.bboxEnd = null;
    const selector = document.getElementById('bbox-selector');
    selector.classList.remove('active');
}

function updateInputsFromBbox() {
    if (!appState.bboxStart || !appState.bboxEnd) return;

    const canvasHeight = appState.canvas.height;
    const scale = appState.scale;

    // Calculer les dimensions
    const x1 = Math.min(appState.bboxStart.x, appState.bboxEnd.x);
    const y1 = Math.min(appState.bboxStart.y, appState.bboxEnd.y);
    const x2 = Math.max(appState.bboxStart.x, appState.bboxEnd.x);
    const y2 = Math.max(appState.bboxStart.y, appState.bboxEnd.y);

    const width = x2 - x1;
    const height = y2 - y1;

    // Convertir en coordonnées PDF (origine en bas à gauche)
    const pdfX = x1 / scale;
    const pdfY = (canvasHeight - y2) / scale;
    const pdfWidth = width / scale;
    const pdfHeight = height / scale;

    // Mettre à jour les inputs
    document.getElementById('x-position').value = Math.round(pdfX * 10) / 10;
    document.getElementById('y-position').value = Math.round(pdfY * 10) / 10;
    document.getElementById('bbox-width').value = Math.round(pdfWidth * 10) / 10;
    document.getElementById('bbox-height').value = Math.round(pdfHeight * 10) / 10;
}

function updateBboxFromInputs() {
    const x = parseFloat(document.getElementById('x-position').value);
    const y = parseFloat(document.getElementById('y-position').value);
    const width = parseFloat(document.getElementById('bbox-width').value);
    const height = parseFloat(document.getElementById('bbox-height').value);

    if (isNaN(x) || isNaN(y) || isNaN(width) || isNaN(height)) return;

    const canvasHeight = appState.canvas.height;
    const scale = appState.scale;

    // Convertir les coordonnées PDF en coordonnées canvas
    const canvasX = x * scale;
    const canvasY = canvasHeight - (y + height) * scale;
    const canvasWidth = width * scale;
    const canvasHeight2 = height * scale;

    appState.bboxStart = { x: canvasX, y: canvasY };
    appState.bboxEnd = { x: canvasX + canvasWidth, y: canvasY + canvasHeight2 };

    drawBbox(appState.bboxStart, appState.bboxEnd);
}

// Aperçu
async function handlePreview() {
    const previewBtn = document.getElementById('preview-btn');
    previewBtn.disabled = true;
    previewBtn.innerHTML = '<span class="loading"></span> Chargement...';

    try {
        const config = getConfiguration();

        const response = await fetch('/api/preview', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });

        if (response.ok) {
            const blob = await response.blob();
            const url = URL.createObjectURL(blob);

            document.getElementById('preview-iframe').src = url;
            document.getElementById('preview-modal').classList.add('active');
        } else {
            const data = await response.json();
            alert(`Erreur: ${data.error}`);
        }
    } catch (error) {
        alert(`Erreur: ${error.message}`);
    } finally {
        previewBtn.disabled = false;
        previewBtn.textContent = 'Aperçu';
    }
}

function closeModal() {
    document.getElementById('preview-modal').classList.remove('active');
    document.getElementById('preview-iframe').src = '';
}

// Génération
async function handleGenerate() {
    const generateBtn = document.getElementById('generate-btn');
    generateBtn.disabled = true;
    generateBtn.innerHTML = '<span class="loading"></span> Génération en cours...';

    document.getElementById('progress-container').style.display = 'block';
    document.getElementById('progress-bar-fill').style.width = '0%';

    try {
        const config = getConfiguration();

        // Simuler la progression (en réalité, on devrait utiliser des websockets ou polling)
        let progress = 0;
        const progressInterval = setInterval(() => {
            progress += 5;
            if (progress <= 90) {
                document.getElementById('progress-bar-fill').style.width = progress + '%';
            }
        }, 100);

        const response = await fetch('/api/process', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });

        clearInterval(progressInterval);

        const data = await response.json();

        if (data.success) {
            document.getElementById('progress-bar-fill').style.width = '100%';
            showStatus('generate-status', `✓ ${data.files_count} PDFs générés avec succès!`, 'success');

            // Afficher la section de téléchargement
            document.getElementById('files-count').textContent = data.files_count;
            document.getElementById('download-section').style.display = 'block';
            document.getElementById('download-section').scrollIntoView({ behavior: 'smooth' });
        } else {
            showStatus('generate-status', `Erreur: ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus('generate-status', `Erreur: ${error.message}`, 'error');
    } finally {
        generateBtn.disabled = false;
        generateBtn.textContent = 'Générer tous les PDFs';
    }
}

// Téléchargement
async function handleDownload() {
    const downloadBtn = document.getElementById('download-btn');
    downloadBtn.disabled = true;
    downloadBtn.innerHTML = '<span class="loading"></span> Préparation du ZIP...';

    try {
        const response = await fetch('/api/download');

        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'pdfs_generated.zip';
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } else {
            const data = await response.json();
            alert(`Erreur: ${data.error}`);
        }
    } catch (error) {
        alert(`Erreur: ${error.message}`);
    } finally {
        downloadBtn.disabled = false;
        downloadBtn.textContent = 'Télécharger le ZIP';
    }
}

// Reset
async function handleReset() {
    if (confirm('Voulez-vous vraiment recommencer? Les fichiers générés seront supprimés.')) {
        try {
            await fetch('/api/cleanup', { method: 'POST' });
        } catch (error) {
            console.error('Erreur lors du nettoyage:', error);
        }

        location.reload();
    }
}

// Utilitaires
function getConfiguration() {
    return {
        x: parseFloat(document.getElementById('x-position').value),
        y: parseFloat(document.getElementById('y-position').value),
        bbox_width: parseFloat(document.getElementById('bbox-width').value),
        bbox_height: parseFloat(document.getElementById('bbox-height').value),
        font_name: document.getElementById('font-name').value,
        font_size: parseInt(document.getElementById('font-size').value),
        center_h: document.getElementById('center-h').checked,
        center_v: document.getElementById('center-v').checked,
        draw_border: document.getElementById('draw-border').checked,
        page: 0
    };
}

function showStatus(elementId, message, type) {
    const element = document.getElementById(elementId);
    element.textContent = message;
    element.className = `status-message ${type}`;
    element.style.display = 'block';

    if (type === 'success') {
        setTimeout(() => {
            element.style.display = 'none';
        }, 5001);
    }
}
