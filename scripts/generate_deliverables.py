"""Gera relatório PDF e apresentação de slides do projeto."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak


ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"


def make_report() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    path = DOCS / "Relatorio_Projeto_Otimizacao_Velocidade.pdf"
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleCustom", parent=styles["Title"], alignment=TA_CENTER, fontSize=22, leading=28, textColor=colors.HexColor("#183A63")))
    styles.add(ParagraphStyle(name="HeadingCustom", parent=styles["Heading1"], fontSize=15, leading=18, textColor=colors.HexColor("#183A63"), spaceBefore=8))
    styles.add(ParagraphStyle(name="BodyCustom", parent=styles["BodyText"], fontSize=10, leading=14))

    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=1.7*cm, leftMargin=1.7*cm, topMargin=1.5*cm, bottomMargin=1.5*cm)
    story = []

    story += [Spacer(1, 3*cm), Paragraph("Projeto 2º Bimestre", styles["TitleCustom"]),
              Paragraph("Otimização da Velocidade Média", styles["TitleCustom"]), Spacer(1, 0.8*cm),
              Paragraph("Resolução Diferencial de Problemas", styles["Heading2"]),
              Spacer(1, 2*cm), Paragraph("Curso de Ciência da Computação — CESUPA", styles["Heading2"]),
              Paragraph("Sistema full stack com FastAPI, SymPy, SQLite e React", styles["BodyCustom"]),
              PageBreak()]

    story += [Paragraph("1. Introdução", styles["HeadingCustom"]),
              Paragraph("Uma empresa de entregas regionais precisa definir uma velocidade que balanceie combustível e custo de operação. A decisão proposta é calculada pela minimização de uma função objetivo que combina consumo, distância, preço do combustível e custo/hora do motorista.", styles["BodyCustom"]),
              Paragraph("O objetivo é entregar uma solução mínima e completa: dados reais para ajustar o consumo, cálculo diferencial com SymPy, API persistente, interface gráfica e documentação reproduzível.", styles["BodyCustom"]),
              Paragraph("2. Persona e contexto", styles["HeadingCustom"]),
              Paragraph("<b>Cliente:</b> gestor(a) de frota de uma distribuidora regional.", styles["BodyCustom"]),
              Paragraph("As decisões devem respeitar os limites mínimo e máximo da via. O sistema fornece velocidade ótima, custo mínimo, consumo esperado, tempo de viagem e justificativa matemática.", styles["BodyCustom"]),
              PageBreak()]

    story += [Paragraph("3. Base científica e dados reais", styles["HeadingCustom"]),
              Paragraph("A modelagem é baseada em trabalhos sobre otimização conjunta de rota e velocidade e em estratégia de consumo sob condições dependentes do tempo. O projeto usa como referência a base OBD-2 Vehicular Dataset Trace, coletada em Itabira-MG.", styles["BodyCustom"]),
              Paragraph("O recorte foi Vehicle 2 e Scenary 7, velocidades de 25 a 108 km/h e consumo de 1 a 30 L/100 km. Foram usadas 30.526 linhas limpas e medianas em 17 bins de 5 km/h.", styles["BodyCustom"]),
              Table([["Métrica", "Valor"], ["Linhas limpas", "30.526"], ["Bins usados", "17"], ["R² por bins", "0,4515"]],
                    colWidths=[7*cm, 6*cm], style=TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#183A63")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.5,colors.grey)])),
              Spacer(1, 0.5*cm),
              Paragraph("4. Modelagem matemática", styles["HeadingCustom"]),
              Paragraph("O consumo foi ajustado como F(v) = k1v² + k2v + k3 + k4/v. Os coeficientes disponíveis são k1 = 1,000000018×10⁻⁵, k2 = -0,001755870, k3 = 0,150926106 e k4 = 0,100000004.", styles["BodyCustom"]),
              Paragraph("A função objetivo é J(v) = αF(v)d + β(d/v), em que v é a velocidade, d a distância, α o preço do combustível e β o custo por hora.", styles["BodyCustom"]),
              PageBreak()]

    story += [Paragraph("5. Derivadas e critério de mínimo", styles["HeadingCustom"]),
              Paragraph("O sistema SymPy monta J(v), calcula J'(v) e J''(v), resolve pontos críticos reais e avalia todos os candidatos. A comparação inclui v_min, v_max e os pontos críticos interiores.", styles["BodyCustom"]),
              Paragraph("Quando J''(v*) > 0, o ponto crítico é localmente mínimo. Como os extremos também são comparados no domínio fechado [v_min, v_max], o candidato com menor J(v) é considerado o mínimo global do conjunto analisado.", styles["BodyCustom"]),
              Paragraph("Sensibilidade: o sistema varia α e β em -20%, 0% e +20%, permitindo observar como alterações no preço do combustível ou no custo/hora mudam a velocidade ótima.", styles["BodyCustom"]),
              Paragraph("Exemplo reproduzível: d = 350 km, α = R$ 5,89/L, β = R$ 45/h e limites de 40 a 110 km/h. O experimento imprime as expressões simbólicas, o ponto crítico, J''(v*) e o comparativo de fronteiras.", styles["BodyCustom"]),
              PageBreak()]

    story += [Paragraph("6. Arquitetura do sistema", styles["HeadingCustom"]),
              Table([
                  ["Camada", "Tecnologia", "Responsabilidade"],
                  ["Interface", "React + Vite", "Formulário e histórico"],
                  ["Visualização", "Recharts + Tailwind", "Gráfico e layout responsivo"],
                  ["Serviço", "FastAPI", "Validação e endpoints"],
                  ["Cálculo", "SymPy", "Derivadas e candidatos"],
                  ["Persistência", "SQLite", "Histórico e JSON completo"],
              ], colWidths=[3*cm,5*cm,6*cm], style=TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#183A63")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.5,colors.grey),("FONTSIZE",(0,0),(-1,-1),8)])),
              Spacer(1, 0.5*cm),
              Paragraph("7. Implementação e validação", styles["HeadingCustom"]),
              Paragraph("A suíte pytest possui testes para mínimo interior, mínimo na fronteira, custo/hora zero, endpoint de otimização, rejeição de limites inválidos, persistência, importação/exportação e saúde do banco.", styles["BodyCustom"]),
              Paragraph("Todos os testes existentes foram executados e passaram: 8 testes no total.", styles["BodyCustom"]),
              PageBreak()]

    story += [Paragraph("8. Interface e uso", styles["HeadingCustom"]),
              Paragraph("A tela principal permite informar descrição, distância, preço do combustível, custo/hora e limites da via. Após o cálculo, o sistema mostra velocidade ótima, custo mínimo e combustível esperado.", styles["BodyCustom"]),
              Paragraph("O gráfico destaca o ponto ótimo com uma linha de referência. O card “Como a solução foi escolhida” apresenta as expressões de J'(v), J''(v) e os passos da decisão.", styles["BodyCustom"]),
              Paragraph("O histórico oferece listagem e exclusão. Os botões de importação e exportação permitem carregar cenários ou baixar o banco em CSV/JSON.", styles["BodyCustom"]),
              Paragraph("9. Limites e trabalhos futuros", styles["HeadingCustom"]),
              Paragraph("O modelo não incorpora congestionamentos, aclives, clima, carga do veículo ou consumo por mudança de marcha. Os coeficientes representam um recorte específico da base e devem ser recalibrados em uma frota real.", styles["BodyCustom"]),
              Paragraph("Trabalhos futuros: ajuste por tipo de veículo e horário, integração de mapas e tráfego em tempo real, comparação por rota e controle de erros com banco configurável por ambiente.", styles["BodyCustom"]),
              PageBreak()]

    story += [Paragraph("10. Conclusão", styles["HeadingCustom"]),
              Paragraph("O projeto conclui o ciclo mínimo solicitado: validação com dados reais, modelagem diferencial, cálculo simbólico, persistência, API, interface gráfica, testes e documentação.", styles["BodyCustom"]),
              Paragraph("A solução permite que o gestor simule cenários antes da viagem e visualize como velocidade, combustível e custo/hora influenciam o custo total.", styles["BodyCustom"]),
              Spacer(1, 1*cm),
              Paragraph("Reprodução rápida", styles["HeadingCustom"]),
              Paragraph("1. Instale o back-end e execute a API com uvicorn.", styles["BodyCustom"]),
              Paragraph("2. Instale o front-end e execute npm run dev.", styles["BodyCustom"]),
              Paragraph("3. Execute python scripts/run_sympy_experiment.py.", styles["BodyCustom"]),
              Paragraph("4. Execute python -m pytest backend/tests -q.", styles["BodyCustom"])]

    doc.build(story)
    print(path)


def add_slide(prs, title, bullets, footer="Otimizador de velocidade média"):
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    background = slide.background
    background.fill.solid()
    background.fill.fore_color.rgb = RGBColor(246, 248, 250)
    box = slide.shapes.add_textbox(Inches(0.7), Inches(0.45), Inches(11.8), Inches(0.7))
    p = box.text_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = RGBColor(24, 58, 99)
    box = slide.shapes.add_textbox(Inches(0.9), Inches(1.35), Inches(11.3), Inches(5.2))
    tf = box.text_frame
    tf.clear()
    for i, text in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = text
        p.level = 0
        p.font.size = Pt(21)
        p.font.color.rgb = RGBColor(48, 60, 68)
        p.space_after = Pt(14)
    foot = slide.shapes.add_textbox(Inches(0.8), Inches(6.95), Inches(11.5), Inches(0.25))
    p = foot.text_frame.paragraphs[0]
    p.text = footer
    p.font.size = Pt(9)
    p.font.color.rgb = RGBColor(130, 140, 145)
    p.alignment = PP_ALIGN.RIGHT


def make_slides() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(24, 58, 99)
    title = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(11), Inches(1.5))
    p = title.text_frame.paragraphs[0]
    p.text = "Otimizador de Velocidade Média"
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = RGBColor(255, 255, 255)
    p.alignment = PP_ALIGN.CENTER
    sub = slide.shapes.add_textbox(Inches(1), Inches(3.6), Inches(11), Inches(1))
    p = sub.text_frame.paragraphs[0]
    p.text = "Projeto 2º Bimestre — Resolução Diferencial de Problemas"
    p.font.size = Pt(24)
    p.font.color.rgb = RGBColor(220, 232, 239)
    p.alignment = PP_ALIGN.CENTER

    add_slide(prs, "Problema e persona", ["Gestor de frota regional.", "Andar devagar atrasa entregas e eleva o custo/hora.", "Andar rápido pode elevar o consumo.", "Objetivo: minimizar o custo total respeitando os limites da via."])
    add_slide(prs, "Dados reais", ["Base OBD-2: Itabira-MG.", "Vehicle 2 + Scenary 7.", "30.526 linhas limpas.", "17 bins de 5 km/h; R² = 0,4515."])
    add_slide(prs, "Modelo matemático", ["F(v) = k1v² + k2v + k3 + k4/v", "J(v) = α·F(v)·d + β·d/v", "α: preço do combustível.", "β: custo/hora; d: distância.", "v: variável no intervalo [v_min, v_max]."])
    add_slide(prs, "Cálculo diferencial", ["SymPy calcula J'(v) e J''(v).", "Igualar J'(v) = 0 fornece candidatos interiores.", "J''(v*) > 0 indica mínimo local.", "Também avaliamos v_min e v_max.", "Sensibilidade varia α e β em ±20%."])
    add_slide(prs, "Arquitetura", ["React + Vite: interface.", "Recharts: curva de custo.", "FastAPI: API REST.", "SymPy: cálculo simbólico.", "SQLite: persistência e JSON completo."])
    add_slide(prs, "Demonstração ao vivo", ["1. Informar distância, preços e limites.", "2. Calcular a velocidade ótima.", "3. Mostrar o gráfico e o ponto destacado.", "4. Abrir “Como a solução foi escolhida”.", "5. Consultar o histórico e exportar dados."])
    add_slide(prs, "Validação e testes", ["8 testes automatizados aprovados.", "Mínimo interior e de fronteira.", "Custo/hora zero.", "Validação Pydantic.", "Persistência e importação/exportação."])
    add_slide(prs, "Interface e requisitos", ["Formulário da persona.", "Histórico de simulações.", "Importar CSV/JSON.", "Exportar CSV/JSON.", "Justificativa matemática obrigatória."])
    add_slide(prs, "Limites e próximos passos", ["Modelo simplificado.", "Não considera tráfego, clima ou relevo.", "Coeficientes dependem do recorte.", "Trabalho futuro: recalibrar por veículo, horário e rota real."])
    add_slide(prs, "Conclusão", ["Dados reais ajustaram F(v).", "SymPy resolveu derivadas e fronteiras.", "API e SQLite persistiram cenários.", "Front-end apresentou custo e justificativa.", "Sistema pronto para demonstração mínima completa."])

    path = DOCS / "Apresentacao_Projeto_Otimizacao_Velocidade.pptx"
    prs.save(str(path))
    print(path)


if __name__ == "__main__":
    make_report()
    make_slides()
