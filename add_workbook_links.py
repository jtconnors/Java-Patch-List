#!/usr/bin/env python3
"""Add native Excel hyperlinks and filtering to the generated XLSX."""

import json
from pathlib import Path
import sys
from xml.dom import minidom
from zipfile import ZIP_DEFLATED, ZipFile


OFFICE_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
SHEET = "xl/worksheets/sheet1.xml"
SHEET_REL = "xl/worksheets/_rels/sheet1.xml.rels"


def add_links(source, output, releases):
    links = [("B7", "https://ops.java/releases/")]
    for row, release in enumerate(releases, start=10):
        links.extend(((f"I{row}", release["tracker"]), (f"J{row}", release["releaseNotes"])))

    with ZipFile(source) as archive:
        sheet = minidom.parseString(archive.read(SHEET))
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

        if SHEET_REL in archive.namelist():
            raise ValueError("Generated sheet already has relationships")
        with ZipFile(output, "w", compression=ZIP_DEFLATED) as linked:
            for name in archive.namelist():
                payload = sheet.toxml(encoding="utf-8") if name == SHEET else archive.read(name)
                linked.writestr(name, payload)
            linked.writestr(SHEET_REL, relationships.toxml(encoding="utf-8"))


if __name__ == "__main__":
    data, source, output = map(Path, sys.argv[1:])
    add_links(source, output, json.loads(data.read_text(encoding="utf-8"))["releases"])
