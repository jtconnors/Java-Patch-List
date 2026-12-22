#!/usr/bin/env python3
"""Add native Excel hyperlinks and filtering to the generated XLSX."""

from collections import defaultdict
import json
from pathlib import Path, PurePosixPath
import sys
from xml.dom import minidom
from zipfile import ZIP_DEFLATED, ZipFile


OFFICE_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


def link_sheet(payload, releases):
    links = [("B7", "https://ops.java/releases/")]
    for row, release in enumerate(releases, start=10):
        links.extend(((f"I{row}", release["tracker"]), (f"J{row}", release["releaseNotes"])))

    sheet = minidom.parseString(payload)
    root = sheet.documentElement
    sheet_data = root.getElementsByTagNameNS(root.namespaceURI, "sheetData")[0]
    anchor = sheet_data.nextSibling
    auto_filter = sheet.createElementNS(root.namespaceURI, f"{root.prefix}:autoFilter")
    auto_filter.setAttribute("ref", f"B9:J{9 + len(releases)}")
    root.insertBefore(auto_filter, anchor)

    hyperlinks = sheet.createElementNS(root.namespaceURI, f"{root.prefix}:hyperlinks")
    root.insertBefore(hyperlinks, anchor)
    root.setAttribute("xmlns:r", OFFICE_REL)
    relationships = minidom.getDOMImplementation().createDocument(PACKAGE_REL, "Relationships", None)
    relationships.documentElement.setAttribute("xmlns", PACKAGE_REL)

    for number, (cell, url) in enumerate(links, start=1):
        link_id = f"rId{number}"
        hyperlink = sheet.createElementNS(root.namespaceURI, f"{root.prefix}:hyperlink")
        hyperlink.setAttribute("ref", cell)
        hyperlink.setAttributeNS(OFFICE_REL, "r:id", link_id)
        hyperlinks.appendChild(hyperlink)

        relationship = relationships.createElement("Relationship")
        relationship.setAttribute("Id", link_id)
        relationship.setAttribute("Type", f"{OFFICE_REL}/hyperlink")
        relationship.setAttribute("TargetMode", "External")
        relationship.setAttribute("Target", url)
        relationships.documentElement.appendChild(relationship)

    return sheet.toxml(encoding="utf-8"), relationships.toxml(encoding="utf-8")


def add_links(source, output, releases):
    families = defaultdict(list)
    for release in releases:
        families[f"JDK {release['family']}"].append(release)

    with ZipFile(source) as archive:
        book = minidom.parseString(archive.read("xl/workbook.xml"))
        book_relationships = minidom.parseString(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {
            rel.getAttribute("Id"): rel.getAttribute("Target")
            for rel in book_relationships.getElementsByTagNameNS(PACKAGE_REL, "Relationship")
        }
        replacements = {}
        for sheet in book.getElementsByTagNameNS(book.documentElement.namespaceURI, "sheet"):
            name = sheet.getAttribute("name")
            target = targets[sheet.getAttributeNS(OFFICE_REL, "id")]
            part = PurePosixPath(target.lstrip("/") if target.startswith("/") else f"xl/{target}")
            rel_path = str(part.parent / "_rels" / f"{part.name}.rels")
            if name not in families or rel_path in archive.namelist():
                raise ValueError(f"Unexpected sheet name or existing relationships: {name}")
            sheet_xml, rel_xml = link_sheet(archive.read(str(part)), families.pop(name))
            replacements[str(part)] = sheet_xml
            replacements[rel_path] = rel_xml
        if families:
            raise ValueError(f"Missing workbook tabs: {', '.join(families)}")

        with ZipFile(output, "w", compression=ZIP_DEFLATED) as linked:
            for name in archive.namelist():
                if name not in replacements:
                    linked.writestr(name, archive.read(name))
            for name, payload in replacements.items():
                linked.writestr(name, payload)


if __name__ == "__main__":
    data, source, output = map(Path, sys.argv[1:])
    add_links(source, output, json.loads(data.read_text(encoding="utf-8"))["releases"])
