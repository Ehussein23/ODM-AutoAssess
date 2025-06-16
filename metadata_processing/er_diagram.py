import xml.etree.ElementTree as ET
from graphviz import Digraph

# Funktion zum Parsen der XML-Datei
def parse_metadata_er_diagram(xml_file, ODMFileName, language='de'):
    tree = ET.parse(xml_file)
    root = tree.getroot()
    namespaces = {'odm': 'http://www.cdisc.org/ns/odm/v1.3'}  # XML-Namespace

    entities = []
    relationships = []
    conditions = {}
    methods = {}

    # Hilfsfunktion zum Abrufen von übersetztem Text
    def get_translated_text(element, language='de'):
        """Holt den übersetzten Text für die angegebene Sprache."""
        for translated_text in element.findall(".//odm:TranslatedText", namespaces):
            lang = translated_text.attrib.get('{http://www.w3.org/XML/1998/namespace}lang', '')
            if lang == language:
                return translated_text.text
        # Fallback: Ersten verfügbaren Text nehmen
        first_text = element.find(".//odm:TranslatedText", namespaces)
        return first_text.text if first_text is not None else ""

    # Farbzuordnung für verschiedene Entitätsarten
    entity_colors = {
        "Study": "#A3C1AD",        # dunkelgrün
        "StudyEvent": "#FFB6C1",   # hellrot
        "Form": "#FFDAB9",         # hellorange
        "ItemGroup": "#C2DFFF",    # hellblau
        "Item": "#D8BFD8",         # flieder
        "CodeList": "#B8E986",     # hellgrün
        "CodeListItem": "#FFE4E1", # rosa
        "Method": "#FFFACD"        # gelb
    }

    # Conditions auslesen (OID → Name + Formal Expression)
    for condition in root.findall(".//odm:ConditionDef", namespaces):
        condition_oid = condition.attrib["OID"]
        condition_name = condition.attrib["Name"]
        condition_expression = condition.find(".//odm:FormalExpression", namespaces).text
        conditions[condition_oid] = {"name": condition_name, "expression": condition_expression}

    # Methoden auslesen (OID → Name + Formal Expression)
    for method in root.findall(".//odm:MethodDef", namespaces):
        method_oid = method.attrib["OID"]
        method_name = method.attrib["Name"]
        method_expression = method.find(".//odm:FormalExpression", namespaces).text
        methods[method_oid] = {"name": method_name, "expression": method_expression}

    # Study als oberste Entität
    study = root.find(".//odm:Study", namespaces)
    study_name = study.find(".//odm:StudyName", namespaces).text
    study_oid = study.attrib["OID"]
    entities.append({"type": "Study", "name": study_name, "oid": study_oid})

    # StudyEventDef Entitäten
    study_event_oids = []
    for event in root.findall(".//odm:StudyEventDef", namespaces):
        event_oid = event.attrib["OID"]
        event_name = event.attrib.get("Name", event_oid)
        entities.append({"type": "StudyEvent", "name": event_name, "oid": event_oid})
        relationships.append((study_oid, event_oid, None, None))
        study_event_oids.append(event_oid)

    # FormDef Entitäten
    form_oids = []
    for form in root.findall(".//odm:FormDef", namespaces):
        form_oid = form.attrib["OID"]
        form_name = form.attrib.get("Name", form_oid)
        entities.append({"type": "Form", "name": form_name, "oid": form_oid})
        form_oids.append(form_oid)

        for event in root.findall(".//odm:StudyEventDef", namespaces):
            for form_ref in event.findall(".//odm:FormRef", namespaces):
                if form_ref.attrib["FormOID"] == form_oid:
                    condition_oid = form_ref.attrib.get("CollectionExceptionConditionOID")
                    if condition_oid:
                        condition = conditions.get(condition_oid)
                        condition_label = f"{condition_oid}\\n{condition['name']}\\n{condition['expression']}"
                        relationships.append((event.attrib["OID"], form_oid, condition_label, condition_oid))
                    else:
                        relationships.append((event.attrib["OID"], form_oid, None, None))

    # ItemGroupDef Entitäten
    item_group_oids = []
    for group in root.findall(".//odm:ItemGroupDef", namespaces):
        group_oid = group.attrib["OID"]
        group_name = group.attrib.get("Name", group_oid)
        entities.append({"type": "ItemGroup", "name": group_name, "oid": group_oid})
        item_group_oids.append(group_oid)

        for form in root.findall(".//odm:FormDef", namespaces):
            for group_ref in form.findall(".//odm:ItemGroupRef", namespaces):
                if group_ref.attrib["ItemGroupOID"] == group_oid:
                    condition_oid = group_ref.attrib.get("CollectionExceptionConditionOID")
                    if condition_oid:
                        condition = conditions.get(condition_oid)
                        condition_label = f"{condition_oid}\\n{condition['name']}\\n{condition['expression']}"
                        relationships.append((form.attrib["OID"], group_oid, condition_label, condition_oid))
                    else:
                        relationships.append((form.attrib["OID"], group_oid, None, None))

    # ItemDef Entitäten
    item_oids = []
    for item in root.findall(".//odm:ItemDef", namespaces):
        item_oid = item.attrib["OID"]
        item_name = item.attrib.get("Name", item_oid)
        
        # Versuche, die übersetzte Frage zu bekommen
        question_elem = item.find(".//odm:Question", namespaces)
        if question_elem is not None:
            item_question = get_translated_text(question_elem, language)
            # Verwende die Frage als Name, falls verfügbar
            if item_question:
                item_name = item_question[:50] + "..." if len(item_question) > 50 else item_question
        
        entities.append({"type": "Item", "name": item_name, "oid": item_oid})
        item_oids.append(item_oid)

        for group in root.findall(".//odm:ItemGroupDef", namespaces):
            for item_ref in group.findall(".//odm:ItemRef", namespaces):
                if item_ref.attrib["ItemOID"] == item_oid:
                    condition_oid = item_ref.attrib.get("CollectionExceptionConditionOID")
                    method_oid = item_ref.attrib.get("MethodOID")

                    if condition_oid:
                        condition = conditions.get(condition_oid)
                        condition_label = f"{condition_oid}\\n{condition['name']}\\n{condition['expression']}"
                        relationships.append((group.attrib["OID"], item_oid, condition_label, condition_oid))
                    else:
                        relationships.append((group.attrib["OID"], item_oid, None, None))

                    if method_oid and method_oid in methods:
                        method = methods[method_oid]
                        entities.append({"type": "Method", "name": method["name"], "oid": method_oid, "expression": method["expression"]})
                        relationships.append((item_oid, method_oid, None, None))

    # CodeList & CodeListItem Entitäten
    codelist_oids = []
    for codelist in root.findall(".//odm:CodeList", namespaces):
        codelist_oid = codelist.attrib["OID"]
        codelist_name = codelist.attrib.get("Name", codelist_oid)
        entities.append({"type": "CodeList", "name": codelist_name, "oid": codelist_oid})
        codelist_oids.append(codelist_oid)

        for item in root.findall(".//odm:ItemDef", namespaces):
            for codelist_ref in item.findall(".//odm:CodeListRef", namespaces):
                if codelist_ref.attrib["CodeListOID"] == codelist_oid:
                    relationships.append((item.attrib["OID"], codelist_oid, None, None))

        for codelist_item in codelist.findall(".//odm:CodeListItem", namespaces):
            coded_value = codelist_item.attrib["CodedValue"]
            
            # Versuche, den übersetzten Decode-Text zu bekommen
            decode_elem = codelist_item.find(".//odm:Decode", namespaces)
            decode_text = coded_value  # Fallback
            if decode_elem is not None:
                translated_decode = get_translated_text(decode_elem, language)
                if translated_decode:
                    decode_text = translated_decode
            
            codelist_item_oid = f"{codelist_oid}_{coded_value}"
            entities.append({"type": "CodeListItem", "name": decode_text, "oid": codelist_item_oid})
            relationships.append((codelist_oid, codelist_item_oid, None, None))

    generate_er_diagram(entities, relationships, study_event_oids, form_oids, item_group_oids, item_oids, codelist_oids, entity_colors, ODMFileName)

# Diagramm mit Graphviz erstellen
def generate_er_diagram(entities, relationships, study_event_oids, form_oids, item_group_oids, item_oids, codelist_oids, entity_colors, output_file):
    dot = Digraph(comment="ER Diagram")
    dot.attr(rankdir="LR")

    for entity in entities:
        label = f"{entity['type']}\\n{entity['name']}\\n(OID: {entity['oid']})"
        if entity["type"] == "Method":
            label += f"\\nFormal Expression: {entity['expression']}"
        color = entity_colors.get(entity["type"], "#FFFFFF")
        dot.node(entity["oid"], label=label, shape="rectangle", style="filled", fillcolor=color)

    # Subgraphen für gleiche vertikale Position der Entitäten
    with dot.subgraph() as sub:
        sub.attr(rank="same")
        for oid in study_event_oids:
            sub.node(oid)

    with dot.subgraph() as sub:
        sub.attr(rank="same")
        for oid in form_oids:
            sub.node(oid)

    with dot.subgraph() as sub:
        sub.attr(rank="same")
        for oid in item_group_oids:
            sub.node(oid)

    with dot.subgraph() as sub:
        sub.attr(rank="same")
        for oid in item_oids:
            sub.node(oid)

    with dot.subgraph() as sub:
        sub.attr(rank="same")
        for oid in codelist_oids:
            sub.node(oid)

    # Beziehungen hinzufügen
    for source, target, label, condition_oid in relationships:
        if label:
            dot.node(condition_oid, label=label, shape="ellipse", fontsize="10", style="filled", fillcolor="lightgray")
            dot.edge(source, condition_oid)
            dot.edge(condition_oid, target)
        else:
            dot.edge(source, target)

    # Legende als separater Subgraph 
    with dot.subgraph(name="cluster_legend") as sub:
        sub.attr(label="Legend", color="black")  # 'TB' für Top-Bottom oder 'LR' für Left-Right

        # Reihenfolge: Study zuerst, CodeListItem zuletzt
        legend_order = ["CodeListItem", "CodeList", "Method", "Item", "ItemGroup", "Form", "StudyEvent", "Study"]

        for entity_type in legend_order:
            color = entity_colors.get(entity_type, "#FFFFFF")
            sub.node(f"legend_{entity_type}", 
                    label=f"<<TABLE BORDER='0' CELLBORDER='0' CELLPADDING='2'>"
                        f"<TR><TD BGCOLOR='{color}' WIDTH='20' HEIGHT='20'></TD>"
                        f"<TD>{entity_type}</TD></TR></TABLE>>",
                    shape="plaintext")

    dot.render(output_file, format="svg", cleanup=True)
    #print(f"Das Diagramm wurde als {output_file}.svg gespeichert.")
