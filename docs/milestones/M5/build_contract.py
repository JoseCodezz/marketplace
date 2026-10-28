"""Generate the API Contract Markdown and PDF from the runtime Swagger specification.

Documentation-only dependency: reportlab==4.4.9. Run from any working directory.
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether,
)

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE.parents[2] / 'backend/openapi.json').read_text(encoding='utf-8'))
BLUE = colors.HexColor('#17354b')
LIGHT = colors.HexColor('#edf3f6')
STYLES = getSampleStyleSheet()
STYLES.add(ParagraphStyle('Cover', fontName='Helvetica-Bold', fontSize=28, leading=32, textColor=BLUE, spaceAfter=18))
STYLES.add(ParagraphStyle('Route', fontName='Courier-Bold', fontSize=10, leading=14, textColor=BLUE, spaceBefore=10, spaceAfter=6, splitLongWords=True))
STYLES.add(ParagraphStyle('Copy', fontName='Helvetica', fontSize=9, leading=13, spaceAfter=7, alignment=TA_LEFT))
STYLES.add(ParagraphStyle('Cell', fontName='Helvetica', fontSize=8, leading=11, splitLongWords=True))


def paragraph(value, style='Copy'):
    return Paragraph(escape(str(value)), STYLES[style])


def type_name(schema):
    if '$ref' in schema:
        return schema['$ref'].split('/')[-1]
    value_type = schema['type']
    if value_type == 'array':
        value_type = type_name(schema['items']) + '[]'
    if schema.get('x-nullable'):
        value_type += ' | null'
    constraints = []
    if 'enum' in schema:
        constraints.append('one of: ' + ', '.join(schema['enum']))
    if 'minimum' in schema:
        constraints.append('>= ' + str(schema['minimum']))
    if schema.get('minLength'):
        constraints.append('nonblank')
    if schema.get('format'):
        constraints.append(schema['format'])
    if schema.get('pattern'):
        constraints.append('pattern: ' + schema['pattern'])
    return value_type + (' (' + '; '.join(constraints) + ')' if constraints else '')


def table(rows, widths):
    result = Table([[paragraph(cell, 'Cell') for cell in row] for row in rows],
                   colWidths=widths, repeatRows=1, hAlign='LEFT')
    result.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), LIGHT),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LINEBELOW', (0, 0), (-1, 0), 0.6, BLUE),
        ('LINEBELOW', (0, 1), (-1, -1), 0.3, colors.HexColor('#dce4e9')),
    ]))
    return result


def footer(canvas, document):
    canvas.saveState()
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(BLUE)
    canvas.drawString(0.65 * inch, 0.4 * inch, 'TEAM 27  /  MILESTONE 5  /  API CONTRACT v1.0.0')
    canvas.drawRightString(7.85 * inch, 0.4 * inch, str(document.page))
    canvas.restoreState()


OVERVIEW = [
    'CSE 2102 - Marketplace for Secondhand Items - October 28, 2026',
    'Base URL: http://127.0.0.1:5001. Requests and responses use application/json. All paths below are relative to this URL. Interactive documentation: /apidocs/. Machine-readable specification: /apispec_1.json.',
    'Scope: 30 application operations using in-memory mock data. There is no database or persistent storage. Restarting the API resets records. Authentication and payment endpoints are demonstrations, without real sessions or provider calls. Use fictional test data only.',
    'Conventions: IDs are positive integers. Money values are finite, nonnegative JSON numbers. Strings marked nonblank must contain non-whitespace text. All defined response fields are required. Arrays may be empty. Budget may be null. Timestamps are UTC ISO 8601 strings.',
    'Every endpoint below lists its typed path/query/body inputs and response schema. Object response names refer to the complete typed data models in the next section; a suffix [] means an array of that model. A request body marked object contains JSON properties, with required/optional status shown per property.',
    'Errors use the Error model: {"error": string}. Validation failures return 400. Unknown resources/routes return 404; unsupported methods return 405. Bodies above 1 MiB return 413. HEAD and OPTIONS are provided automatically by Flask and do not add business operations.',
    'Query parameters not documented for a route are ignored. Unknown JSON properties are ignored by handlers; protected identifiers and listing status cannot be changed through PATCH. Profile/listing PATCH bodies must be nonempty. IDs supplied by the caller are not authenticated identities.',
    'Design differences and remaining persistence, authorization, image-upload and payment work are recorded in docs/milestones/M5/README.md. The source specification is backend/openapi.json; this document is generated from it.',
]


def build():
    markdown = ['# Team 27 Marketplace - API Contract', '', 'Version 1.0.0', '']
    story = [Spacer(1, 0.25 * inch), paragraph('Marketplace API', 'Cover'), paragraph('Milestone 5 / API Contract', 'Heading1')]
    for item in OVERVIEW:
        markdown += [item, '']
        story.append(paragraph(item))
    story += [PageBreak(), paragraph('Typed response models', 'Heading1')]
    markdown += ['## Typed response models', '']
    for name, schema in SPEC['definitions'].items():
        rows = [['Field', 'JSON type and constraints']]
        for field, rule in schema['properties'].items():
            rows.append([field, type_name(rule)])
        story.append(KeepTogether([paragraph(name, 'Heading2'), table(rows, [150, 368]), Spacer(1, 9)]))
        markdown += ['### ' + name, '', '| Field | JSON type and constraints |', '| --- | --- |']
        markdown += ['| ' + field + ' | ' + type_name(rule).replace('|', '\\|') + ' |' for field, rule in schema['properties'].items()]
        markdown += ['']
    story += [PageBreak(), paragraph('Endpoint contract', 'Heading1')]
    markdown += ['## Endpoint contract', '']
    group = None
    for path, methods in SPEC['paths'].items():
        for method, operation in methods.items():
            tag = operation['tags'][0]
            block = []
            if group != tag:
                block.append(paragraph(tag, 'Heading1'))
                group = tag
            route = method.upper() + ' ' + path
            block += [paragraph(route, 'Route'), paragraph(operation['summary'])]
            markdown += ['### ' + route, '', operation['summary'], '']
            inputs = [['Input', 'Type / required']]
            for parameter in operation['parameters']:
                if parameter['in'] == 'body':
                    inputs.append(['body (JSON)', 'object; required'])
                    schema = parameter['schema']
                    for field, rule in schema['properties'].items():
                        requirement = 'required' if field in schema['required'] else 'optional'
                        inputs.append(['body.' + field, type_name(rule) + '; ' + requirement])
                else:
                    inputs.append([parameter['in'] + '.' + parameter['name'], type_name(parameter) + ('; required' if parameter['required'] else '; optional')])
            if len(inputs) == 1:
                inputs.append(['None', 'No request input'])
            block += [table(inputs, [170, 348]), Spacer(1, 6)]
            markdown += ['| Input | Type / required |', '| --- | --- |']
            markdown += ['| ' + row[0] + ' | ' + row[1].replace('|', '\\|') + ' |' for row in inputs[1:]]
            responses = [['HTTP status / output type', 'Meaning']]
            for status, response in operation['responses'].items():
                responses.append([status + ' / ' + type_name(response['schema']), response['description']])
            block += [table(responses, [170, 348])]
            markdown += ['', '| HTTP status / output type | Meaning |', '| --- | --- |']
            markdown += ['| ' + row[0] + ' | ' + row[1] + ' |' for row in responses[1:]]
            if operation.get('description'):
                block += [Spacer(1, 5), paragraph(operation['description'])]
                markdown += ['', operation['description']]
            markdown += ['']
            story += [KeepTogether(block), Spacer(1, 10)]
    (HERE / 'API-Contract.md').write_text('\n'.join(markdown).rstrip() + '\n', encoding='utf-8')
    document = SimpleDocTemplate(str(HERE / 'API-Contract.pdf'), pagesize=(612, 792),
        rightMargin=47, leftMargin=47, topMargin=42, bottomMargin=48,
        title='Team 27 Marketplace - Milestone 5 API Contract', author='CSE 2102 Team 27')
    document.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == '__main__':
    build()
