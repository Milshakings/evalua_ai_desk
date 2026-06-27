"""
PDF Generator for EvaluaLite
Generates formatted PDF documents from extracted text or document content.
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image as RLImage
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List
import os


class PDFGenerator:
    """
    Genera documentos PDF con formato profesional.
    Soporta títulos, metadatos, contenido de texto y múltiples páginas.
    """
    
    def __init__(self, page_size=letter, orientation='portrait'):
        """
        Inicializa el generador de PDF.
        
        Args:
            page_size: Tamaño de página (letter por defecto)
            orientation: 'portrait' o 'landscape'
        """
        self.page_size = page_size
        self.orientation = orientation
        self.styles = self._setup_styles()
    
    def _setup_styles(self) -> Dict:
        """Configura estilos personalizados para el PDF."""
        styles = getSampleStyleSheet()
        
        # Estilo para títulos principales
        styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Estilo para subtítulos
        styles.add(ParagraphStyle(
            name='CustomHeading2',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#2e5c8a'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        ))
        
        # Estilo para texto normal
        styles.add(ParagraphStyle(
            name='CustomBody',
            parent=styles['BodyText'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=12,
            leading=14
        ))
        
        # Estilo para metadatos/información
        styles.add(ParagraphStyle(
            name='MetaInfo',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.grey,
            alignment=TA_LEFT,
            spaceAfter=6
        ))
        
        return styles
    
    def generate_ocr_pdf(
        self,
        output_path: str,
        extracted_text: str,
        document_name: str = "Documento Escaneado",
        document_description: str = "",
        source_image: Optional[str] = None,
        include_metadata: bool = True
    ) -> bool:
        """
        Genera un PDF a partir de texto extraído por OCR.
        
        Args:
            output_path: Ruta donde guardar el PDF
            extracted_text: Texto extraído del documento
            document_name: Nombre del documento
            document_description: Descripción adicional
            source_image: Ruta de la imagen original (opcional)
            include_metadata: Incluir metadatos en el PDF
            
        Returns:
            True si se generó exitosamente, False en caso contrario
        """
        try:
            doc = SimpleDocTemplate(
                output_path,
                pagesize=self.page_size,
                rightMargin=0.75*inch,
                leftMargin=0.75*inch,
                topMargin=0.75*inch,
                bottomMargin=0.75*inch
            )
            
            story = []
            
            # Título del documento
            title = Paragraph(document_name, self.styles['CustomTitle'])
            story.append(title)
            story.append(Spacer(1, 0.2*inch))
            
            # Metadatos si están habilitados
            if include_metadata:
                story.extend(self._create_metadata_section(
                    source_image=source_image,
                    description=document_description
                ))
                story.append(Spacer(1, 0.3*inch))
            
            # Contenido principal del texto
            if extracted_text.strip():
                story.append(Paragraph("Contenido Extraído", self.styles['CustomHeading2']))
                
                # Procesar el texto en párrafos
                paragraphs = extracted_text.split('\n\n')
                for para_text in paragraphs:
                    if para_text.strip():
                        para = Paragraph(
                            para_text.strip().replace('\n', ' '),
                            self.styles['CustomBody']
                        )
                        story.append(para)
                        story.append(Spacer(1, 0.1*inch))
            
            # Pie de página con información de generación
            story.append(Spacer(1, 0.3*inch))
            footer_text = f"Documento generado por EvaluaLite - {datetime.now().strftime('%d/%m/%Y %H:%M')}"
            footer = Paragraph(footer_text, self.styles['MetaInfo'])
            story.append(footer)
            
            # Construir el PDF
            doc.build(story)
            return True
            
        except Exception as e:
            print(f"Error generando PDF: {e}")
            return False
    
    def generate_document_pdf(
        self,
        output_path: str,
        title: str,
        content: str,
        metadata: Optional[Dict] = None,
        include_guidelines: bool = False,
        guideline_name: str = ""
    ) -> bool:
        """
        Genera un PDF a partir de contenido de documento con opciones avanzadas.
        
        Args:
            output_path: Ruta donde guardar el PDF
            title: Título del documento
            content: Contenido principal
            metadata: Diccionario con metadatos (autor, asunto, etc.)
            include_guidelines: Incluir sección de directrices
            guideline_name: Nombre de la directriz aplicada
            
        Returns:
            True si se generó exitosamente, False en caso contrario
        """
        try:
            doc = SimpleDocTemplate(
                output_path,
                pagesize=self.page_size,
                rightMargin=0.75*inch,
                leftMargin=0.75*inch,
                topMargin=0.75*inch,
                bottomMargin=0.75*inch
            )
            
            story = []
            
            # Encabezado con título
            story.append(Paragraph("EvaluaLite", self.styles['Normal']))
            story.append(Paragraph(title, self.styles['CustomTitle']))
            story.append(Spacer(1, 0.2*inch))
            
            # Metadatos
            if metadata:
                meta_text = self._create_metadata_table(metadata)
                story.append(meta_text)
                story.append(Spacer(1, 0.2*inch))
            
            # Sección de directrices
            if include_guidelines and guideline_name:
                guideline_para = Paragraph(
                    f"<b>Directriz Aplicada:</b> {guideline_name}",
                    self.styles['MetaInfo']
                )
                story.append(guideline_para)
                story.append(Spacer(1, 0.2*inch))
            
            # Contenido principal
            story.append(Paragraph("Contenido", self.styles['CustomHeading2']))
            
            paragraphs = content.split('\n\n')
            for para_text in paragraphs:
                if para_text.strip():
                    para = Paragraph(
                        para_text.strip().replace('\n', ' '),
                        self.styles['CustomBody']
                    )
                    story.append(para)
                    story.append(Spacer(1, 0.1*inch))
            
            # Pie de página
            story.append(Spacer(1, 0.3*inch))
            footer_text = f"Generado el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}"
            footer = Paragraph(footer_text, self.styles['MetaInfo'])
            story.append(footer)
            
            doc.build(story)
            return True
            
        except Exception as e:
            print(f"Error generando PDF: {e}")
            return False
    
    def _create_metadata_section(
        self,
        source_image: Optional[str] = None,
        description: str = ""
    ) -> List:
        """
        Crea la sección de metadatos del PDF.
        
        Returns:
            Lista de elementos de ReportLab para agregar al documento
        """
        elements = []
        
        metadata_items = []
        
        if source_image and os.path.exists(source_image):
            metadata_items.append(f"<b>Fuente:</b> {os.path.basename(source_image)}")
        
        metadata_items.append(f"<b>Fecha de Escaneo:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        
        if description:
            metadata_items.append(f"<b>Descripción:</b> {description}")
        
        metadata_items.append(f"<b>Aplicación:</b> EvaluaLite v1.0")
        
        for item in metadata_items:
            para = Paragraph(item, self.styles['MetaInfo'])
            elements.append(para)
        
        return elements
    
    def _create_metadata_table(self, metadata: Dict) -> List:
        """
        Crea una tabla con los metadatos.
        
        Args:
            metadata: Diccionario de metadatos
            
        Returns:
            Lista con tabla de metadatos
        """
        elements = []
        
        if not metadata:
            return elements
        
        # Preparar datos de la tabla
        table_data = [["Campo", "Valor"]]
        for key, value in metadata.items():
            table_data.append([str(key), str(value)])
        
        # Crear tabla
        table = Table(table_data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2e5c8a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')])
        ]))
        
        elements.append(table)
        return elements


# Función utilitaria global
def generate_pdf_from_ocr(
    image_path: str,
    extracted_text: str,
    output_path: str,
    document_name: str = "Documento Escaneado"
) -> bool:
    """
    Función de conveniencia para generar un PDF desde texto OCR.
    
    Args:
        image_path: Ruta de la imagen escaneada
        extracted_text: Texto extraído
        output_path: Donde guardar el PDF
        document_name: Nombre del documento
        
    Returns:
        True si se generó exitosamente
    """
    generator = PDFGenerator()
    return generator.generate_ocr_pdf(
        output_path=output_path,
        extracted_text=extracted_text,
        document_name=document_name,
        source_image=image_path,
        include_metadata=True
    )
