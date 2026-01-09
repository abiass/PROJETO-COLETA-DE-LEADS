# leads.py (ATUALIZADO COM FORMATO DE DATA)
from flask import Blueprint, request, jsonify, send_file
from models.lead import Lead
from database import db
from flask_jwt_extended import jwt_required, get_jwt_identity
from utils.formatters import formatar_telefone
import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
import pandas as pd
from sqlalchemy import text


leads_bp = Blueprint("leads", __name__)

@leads_bp.route("/leads", methods=["POST"])
@jwt_required()
def create_lead():
    data = request.json
    usuario_id = get_jwt_identity()

    try:
        telefone_formatado = formatar_telefone(data["telefone"])
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    lead = Lead(
        nome_cliente=data["nome_cliente"],
        telefone=telefone_formatado,
        cidade=data["cidade"],
        operadora=data["operadora"],
        usuario_id=int(usuario_id)
    )

    db.session.add(lead)
    db.session.commit()

    return jsonify({"message": "Lead criado com sucesso"}), 201

@leads_bp.route("/leads", methods=["GET"])
@jwt_required()
def get_leads():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)
    
    # Obter filtros
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    cidade = request.args.get('cidade')
    operadora = request.args.get('operadora')
    
    # Construir query
    query = Lead.query
    
    # Aplicar filtros
    if start_date:
        query = query.filter(Lead.data_cadastro >= start_date)
    if end_date:
        query = query.filter(Lead.data_cadastro <= end_date)
    if cidade:
        query = query.filter(Lead.cidade == cidade)
    if operadora:
        query = query.filter(Lead.operadora == operadora)
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "items": [lead.to_dict() for lead in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": pagination.page
    })

@leads_bp.route("/leads/<int:id_cadastro>", methods=["GET"])
@jwt_required()
def get_lead(id_cadastro):
    lead = Lead.query.get(id_cadastro)
    if not lead:
        return jsonify({"error": "Lead não encontrado"}), 404
    return jsonify(lead.to_dict())

@leads_bp.route("/leads/<int:id_cadastro>", methods=["PUT"])
@jwt_required()
def update_lead(id_cadastro):
    data = request.json
    lead = Lead.query.get(id_cadastro)
    
    if not lead:
        return jsonify({"error": "Lead não encontrado"}), 404
    
    lead.nome_cliente = data.get("nome_cliente", lead.nome_cliente)
    lead.telefone = data.get("telefone", lead.telefone)
    lead.cidade = data.get("cidade", lead.cidade)
    lead.operadora = data.get("operadora", lead.operadora)
    
    db.session.commit()
    return jsonify({"message": "Lead atualizado com sucesso"})

@leads_bp.route("/leads/<int:id_cadastro>", methods=["DELETE"])
@jwt_required()
def delete_lead(id_cadastro):
    lead = Lead.query.get(id_cadastro)
    
    if not lead:
        return jsonify({"error": "Lead não encontrado"}), 404
    
    db.session.delete(lead)
    db.session.commit()
    
    return jsonify({"message": "Lead deletado com sucesso"})

#  NOVA ROTA PARA EXPORTAÇÃO DE LEADS
@leads_bp.route("/leads/export", methods=["GET"])
@jwt_required()
def export_leads():
    """Exporta leads para Excel com autenticação JWT"""
    try:
        # Obter parâmetros de filtro
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        cidade = request.args.get('cidade')
        operadora = request.args.get('operadora')
        format_type = request.args.get('format', 'excel')  # excel ou csv
        
        # Construir query base com JOIN
        query = """
            SELECT 
                l.id_cadastro,
                l.nome_cliente,
                l.telefone,
                l.cidade,
                l.operadora,
                l.data_cadastro,
                u.name as usuario_nome
            FROM leads l
            LEFT JOIN users u ON l.usuario_id = u.id
            WHERE 1=1
        """
        
        params = {}
        
        # Aplicar filtros
        if start_date:
            query += " AND l.data_cadastro >= :start_date"
            params['start_date'] = start_date
        
        if end_date:
            query += " AND l.data_cadastro <= :end_date"
            params['end_date'] = end_date
        
        if cidade:
            query += " AND l.cidade = :cidade"
            params['cidade'] = cidade
        
        if operadora:
            query += " AND l.operadora = :operadora"
            params['operadora'] = operadora
        
        query += " ORDER BY l.data_cadastro DESC"
        
        # Executar query
        result = db.session.execute(text(query), params)
        columns = result.keys()
        data = result.fetchall()
        
        if not data:
            return jsonify({"error": "Nenhum lead encontrado"}), 404
        
        # Criar DataFrame
        df = pd.DataFrame(data, columns=columns)
        
   
        # Formatar a coluna data_cadastro para DD/MM/AAAA
        if 'data_cadastro' in df.columns:
            # Converter para datetime do pandas (maneira segura)
            df['data_cadastro'] = pd.to_datetime(df['data_cadastro'], errors='coerce')
            
            # Formatar como string no padrão brasileiro DD/MM/AAAA
            # O parâmetro 'errors="coerce"' transforma datas inválidas em NaT (Not a Time)
            # Depois convertemos NaT para string vazia
            df['data_cadastro'] = df['data_cadastro'].dt.strftime('%d/%m/%Y')
            
            # Substituir NaT (valores nulos) por string vazia
            df['data_cadastro'] = df['data_cadastro'].fillna('')

        
        # Criar diretório exports se não existir
        os.makedirs('exports', exist_ok=True)
        
        # Gerar nome do arquivo
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if format_type == 'csv':
            filename = f'leads_{timestamp}.csv'
            filepath = os.path.join('exports', filename)
            
            # Salvar CSV com encoding correto para caracteres especiais
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
            
            return send_file(
                filepath,
                as_attachment=True,
                download_name=filename,
                mimetype='text/csv'
            )
        else:
            # Padrão: Excel
            filename = f'leads_{timestamp}.xlsx'
            filepath = os.path.join('exports', filename)
            
            # Salvar Excel
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Leads', index=False)
                
                # Ajustar largura das colunas
                worksheet = writer.sheets['Leads']
                for idx, col in enumerate(df.columns, 1):
                    column_letter = get_column_letter(idx)
                    
                    max_length = max(
                        df[col].astype(str).apply(len).max(),
                        len(str(col))  # Tamanho do nome da coluna
                    ) + 2  # Adiciona margem de 2 caracteres
                    
                    # Limitar a largura máxima para 50 caracteres
                    adjusted_width = min(max_length, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
                    

                    if col == 'data_cadastro':
                        for row in range(2, worksheet.max_row + 1): 
                            cell = worksheet.cell(row=row, column=idx)
                            cell.number_format = 'DD/MM/YYYY'
            
            return send_file(
                filepath,
                as_attachment=True,
                download_name=filename,
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500