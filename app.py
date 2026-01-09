# app.py (ATUALIZADO)
from flask import Flask, render_template, request, jsonify, send_from_directory, send_file
from dotenv import load_dotenv
import os
from datetime import timedelta
from database import db, jwt
from routes.users import users_bp
from routes.login import auth_bp
from routes.leads import leads_bp
from export_excel import excel_exporter  # Importe o exportador

load_dotenv()

EXCEL_CONFIG = {
        'default_filename': 'exportacao',
        'date_format': 'DD/MM/YYYY',
        'datetime_format': 'DD/MM/YYYY HH:MM:SS',
        'sheet_name': 'Dados'
}

app = Flask(__name__, template_folder='templates', static_folder='static')

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=2)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

# Configurações para exportação
app.config['EXPORTS_FOLDER'] = 'exports'
os.makedirs(app.config['EXPORTS_FOLDER'], exist_ok=True)

db.init_app(app)
jwt.init_app(app)

# Inicializar o exportador
excel_exporter.init_app(app)

app.register_blueprint(users_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(leads_bp)

os.makedirs('templates', exist_ok=True)
os.makedirs('static', exist_ok=True)

@app.route("/")
def login():
    """Página inicial - Redireciona para login"""
    return render_template('login.html')

@app.route("/home")
def home():
    """Página inicial - Redireciona para login"""
    return render_template('home.html')

@app.route("/dashboard")
def dashboard():
    """Página do dashboard (requer autenticação)"""
    return render_template('dashboard.html')

@app.route("/usersscreen")
def usersscreen():
    return render_template("usersscreen.html")

@app.route("/static/<path:path>")
def serve_static(path):
    """Servir arquivos estáticos"""
    return send_from_directory('static', path)

# ============== NOVAS ROTAS PARA EXPORTAÇÃO ==============

@app.route("/api/export/leads", methods=["GET"])
def export_leads():
    """Exporta todos os leads para Excel"""
    try:
        # Obter parâmetros de filtro
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        cidade = request.args.get('cidade')
        operadora = request.args.get('operadora')
        
        filters = {}
        if start_date:
            filters['start_date'] = start_date
        if end_date:
            filters['end_date'] = end_date
        if cidade:
            filters['cidade'] = cidade
        if operadora:
            filters['operadora'] = operadora
        
        # Exportar
        filename, message = excel_exporter.export_leads_with_filters(filters)
        
        if not filename:
            return jsonify({"error": message}), 400
        
        return jsonify({
            "success": True,
            "filename": filename,
            "message": message,
            "download_url": f"/api/download/{filename}"
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/export/table/<table_name>", methods=["GET"])
def export_table(table_name):
    """Exporta uma tabela específica para Excel"""
    try:
        limit = request.args.get('limit', type=int)
        
        filename, message = excel_exporter.export_table_to_excel(table_name, limit=limit)
        
        if not filename:
            return jsonify({"error": message}), 400
        
        return jsonify({
            "success": True,
            "filename": filename,
            "message": message,
            "download_url": f"/api/download/{filename}"
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/download/<filename>", methods=["GET"])
def download_file(filename):
    """Faz download de um arquivo exportado"""
    try:
        filepath = excel_exporter.get_exported_file_path(filename)
        
        if not os.path.exists(filepath):
            return jsonify({"error": "Arquivo não encontrado"}), 404
        
        return send_file(
            filepath,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/exports", methods=["GET"])
def list_exports():
    """Lista todos os arquivos exportados"""
    try:
        files = []
        exports_folder = app.config['EXPORTS_FOLDER']
        
        for filename in os.listdir(exports_folder):
            if filename.endswith('.xlsx'):
                filepath = os.path.join(exports_folder, filename)
                stats = os.stat(filepath)
                files.append({
                    'filename': filename,
                    'size': stats.st_size,
                    'created': stats.st_ctime,
                    'download_url': f'/api/download/{filename}'
                })
        
        return jsonify({
            "success": True,
            "files": files,
            "count": len(files)
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Recurso não encontrado"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Erro interno do servidor"}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5100)