#!/usr/bin/env python3
"""Merge a local-account "vaccine" into a Windows unattend.xml.

Usage: oobevax-merge.py IN_OR_DASH OUT --user NAME [--password PW]
                        [--cleanup-cmd CMD] [--no-privacy]

IN may be "-" to start from an empty answer file. Existing content (OEM
settings, other passes, comments) is kept; only the oobeSystem /
Microsoft-Windows-Shell-Setup component is touched.
"""
import argparse
import sys
import xml.etree.ElementTree as ET

NS = "urn:schemas-microsoft-com:unattend"
WCM = "http://schemas.microsoft.com/WMIConfig/2002/State"
ET.register_namespace("", NS)
ET.register_namespace("wcm", WCM)

def q(tag):
    return "{%s}%s" % (NS, tag)

COMPONENT_ATTRS = {
    "name": "Microsoft-Windows-Shell-Setup",
    "processorArchitecture": "amd64",
    "publicKeyToken": "31bf3856ad364e35",
    "language": "neutral",
    "versionScope": "nonSxS",
}

def child(parent, tag, create=True, first=False):
    el = parent.find(q(tag))
    if el is None and create:
        el = ET.Element(q(tag))
        if first:
            parent.insert(0, el)
        else:
            parent.append(el)
    return el

def set_text(parent, tag, value):
    child(parent, tag).text = value

def merge(root, user, password, cleanup_cmd, privacy):
    # <settings pass="oobeSystem">
    settings = None
    for s in root.findall(q("settings")):
        if s.get("pass") == "oobeSystem":
            settings = s
    if settings is None:
        settings = ET.SubElement(root, q("settings"), {"pass": "oobeSystem"})

    # <component name="Microsoft-Windows-Shell-Setup" ...> (amd64 one)
    comp = None
    for c in settings.findall(q("component")):
        if c.get("name") == "Microsoft-Windows-Shell-Setup" and \
           c.get("processorArchitecture", "amd64") == "amd64":
            comp = c
    if comp is None:
        comp = ET.SubElement(settings, q("component"), COMPONENT_ATTRS)

    # OOBE switches: no online account, no Wi-Fi nag, optionally no privacy pages
    oobe = child(comp, "OOBE")
    set_text(oobe, "HideOnlineAccountScreens", "true")
    set_text(oobe, "HideWirelessSetupInOOBE", "true")
    set_text(oobe, "HideEULAPage", "true")
    if privacy:
        set_text(oobe, "ProtectYourPC", "3")

    # Local admin account
    ua = child(comp, "UserAccounts")
    la_parent = child(ua, "LocalAccounts")
    for la in list(la_parent.findall(q("LocalAccount"))):
        name = la.find(q("Name"))
        if name is not None and (name.text or "").lower() == user.lower():
            la_parent.remove(la)  # replace a previous vaccine run
    la = ET.SubElement(la_parent, q("LocalAccount"), {"{%s}action" % WCM: "add"})
    ET.SubElement(la, q("Name")).text = user
    ET.SubElement(la, q("DisplayName")).text = user
    ET.SubElement(la, q("Group")).text = "Administrators"
    pw = ET.SubElement(la, q("Password"))
    ET.SubElement(pw, q("Value")).text = password
    ET.SubElement(pw, q("PlainText")).text = "true"

    # First logon: restore/remove the answer file so the password doesn't linger
    if cleanup_cmd:
        flc = child(comp, "FirstLogonCommands")
        orders = []
        for sc in flc.findall(q("SynchronousCommand")):
            o = sc.find(q("Order"))
            try:
                orders.append(int(o.text))
            except (AttributeError, TypeError, ValueError):
                pass
        sc = ET.SubElement(flc, q("SynchronousCommand"), {"{%s}action" % WCM: "add"})
        ET.SubElement(sc, q("Order")).text = str(max(orders, default=0) + 1)
        ET.SubElement(sc, q("CommandLine")).text = cleanup_cmd
        ET.SubElement(sc, q("Description")).text = "oobevax: remove plaintext answer file"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("infile")
    ap.add_argument("outfile")
    ap.add_argument("--user", required=True)
    ap.add_argument("--password", default="")
    ap.add_argument("--cleanup-cmd", default="")
    ap.add_argument("--no-privacy", action="store_true",
                    help="don't skip the privacy pages (ProtectYourPC)")
    a = ap.parse_args()

    if a.infile == "-":
        root = ET.Element(q("unattend"))
    else:
        parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
        try:
            root = ET.parse(a.infile, parser=parser).getroot()
        except ET.ParseError as e:
            sys.exit("existing answer file is not valid XML: %s" % e)
        if root.tag != q("unattend"):
            sys.exit("existing file is not a Windows answer file (root=%s)" % root.tag)

    merge(root, a.user, a.password, a.cleanup_cmd, not a.no_privacy)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(a.outfile, encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    main()
