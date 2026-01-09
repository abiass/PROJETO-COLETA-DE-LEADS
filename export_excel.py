# export_excel.py
import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
import pandas as pd
from flask import current_app
from sqlalchemy import text
from database import db

class ExcelExporter:
    def __init__(self, app=None):
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Inicializa o exportador com a app Flask"""
        self.app = app
        # Cria pasta de exports se não existir
        self.exports_folder = os.path.join(app.root_path, 'exports')
        os.makedirs(self.exports_folder, exist_ok=True)
    
    def export_table_to_excel(self, table_name, query_params=None, limit=None):
        """Exporta dados de uma tabela para Excel"""
        try:
            with self.app.app_context():
                # Query base para obter dados
                if table_name.lower() == 'leads':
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
                        ORDER BY l.data_cadastro DESC
                    """
                else:
                    query = f"SELECT * FROM {table_name} ORDER BY 1 DESC"
                
                # Adicionar LIMIT se especificado
                if limit:
                    query += f" LIMIT {limit}"
                
                # Executar query
                result = db.session.execute(text(query))
                
                # Obter nomes das colunas
                columns = result.keys()
                data = result.fetchall()
                
                if not data:
                    return None, "Nenhum dado encontrado"
                
                # Criar workbook
                wb = Workbook()
                ws = wb.active
                ws.title = table_name[:31]  # Excel limita a 31 caracteres
                
                # Estilos
                header_font = Font(bold=True, color="FFFFFF")
                header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                header_alignment = Alignment(horizontal="center", vertical="center")
                
                data_font = Font(size=11)
                data_alignment = Alignment(vertical="center")
                thin_border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )
                
                # Escrever cabeçalho
                for col_idx, column in enumerate(columns, 1):
                    cell = ws.cell(row=1, column=col_idx, value=str(column))
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = header_alignment
                    cell.border = thin_border
                
                # Escrever dados
                for row_idx, row in enumerate(data, 2):
                    for col_idx, value in enumerate(row, 1):
                        cell = ws.cell(row=row_idx, column=col_idx, value=value)
                        cell.font = data_font
                        cell.alignment = data_alignment
                        cell.border = thin_border
                
                # Ajustar largura das colunas
                for col_idx, column in enumerate(columns, 1):
                    column_letter = get_column_letter(col_idx)
                    max_length = 0
                    
                    # Encontrar o maior valor na coluna
                    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=col_idx, max_col=col_idx):
                        cell = row[0]
                        if cell.value:
                            max_length = max(max_length, len(str(cell.value)))
                    
                    # Definir largura (mínimo 10, máximo 50)
                    adjusted_width = min(max(max_length + 2, 10), 50)
                    ws.column_dimensions[column_letter].width = adjusted_width
                
                # Gerar nome do arquivo
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f'{table_name}_{timestamp}.xlsx'
                filepath = os.path.join(self.exports_folder, filename)
                
                # Salvar arquivo
                wb.save(filepath)
                
                return filename, f"Exportado {len(data)} registros"
                
        except Exception as e:
            return None, f"Erro ao exportar: {str(e)}"
    
    def export_leads_with_filters(self, filters=None):
        """Exporta leads com filtros aplicados"""
        try:
            with self.app.app_context():
                # Query base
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
                if filters:
                    if filters.get('start_date'):
                        query += " AND l.data_cadastro >= :start_date"
                        params['start_date'] = filters['start_date']
                    
                    if filters.get('end_date'):
                        query += " AND l.data_cadastro <= :end_date"
                        params['end_date'] = filters['end_date']
                    
                    if filters.get('cidade'):
                        query += " AND l.cidade = :cidade"
                        params['cidade'] = filters['cidade']
                    
                    if filters.get('operadora'):
                        query += " AND l.operadora = :operadora"
                        params['operadora'] = filters['operadora']
                
                query += " ORDER BY l.data_cadastro DESC"
                
                # Executar query
                result = db.session.execute(text(query), params)
                columns = result.keys()
                data = result.fetchall()
                
                if not data:
                    return None, "Nenhum lead encontrado com os filtros aplicados"
                
                # Criar DataFrame e exportar
                df = pd.DataFrame(data, columns=columns)
                
                # Gerar nome do arquivo
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f'leads_filtrados_{timestamp}.xlsx'
                filepath = os.path.join(self.exports_folder, filename)
                
                # Salvar com openpyxl engine
                with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                    df.to_excel(writer, sheet_name='Leads', index=False)
                    
                    # Ajustar largura das colunas
                    worksheet = writer.sheets['Leads']
                    for idx, col in enumerate(df.columns, 1):
                        column_letter = get_column_letter(idx)
                        max_length = max(
                            df[col].astype(str).apply(len).max(),
                            len(col)
                        ) + 2
                        worksheet.column_dimensions[column_letter].width = min(max_length, 50)
                
                return filename, f"Exportado {len(data)} leads"
                
        except Exception as e:
            return None, f"Erro ao exportar leads: {str(e)}"
    
    def get_exported_file_path(self, filename):
        """Retorna o caminho completo de um arquivo exportado"""
        return os.path.join(self.exports_folder, filename)

# Instância global do exportador
excel_exporter = ExcelExporter()