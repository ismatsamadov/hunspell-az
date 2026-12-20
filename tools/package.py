"""Put the built dictionary into the LibreOffice package and zip it as an
extension.

libreoffice/az_AZ is laid out as in LibreOffice's dictionaries repository,
with libreoffice/Dictionary_az.mk beside it.  The .oxt made from it installs
in LibreOffice through Tools > Extensions.

Usage: python3 package.py OUTDIR [DIST]
"""
import os
import shutil
import sys
import zipfile
from xml.dom import minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "libreoffice", "az_AZ")
FILES = ["META-INF/manifest.xml", "description.xml", "dictionaries.xcu",
         "az_AZ.aff", "az_AZ.dic", "README_az_AZ.txt", "LICENSE_az_AZ.txt",
         "hyph_az_AZ.dic", "README_hyph_az_AZ.txt", "LICENSE_hyph_az_AZ.txt"]


def main(outdir, dist=os.path.join(ROOT, "dist")):
    for name in ("az_AZ.aff", "az_AZ.dic", "hyph_az_AZ.dic"):
        shutil.copyfile(os.path.join(outdir, name), os.path.join(PKG, name))
    for name in FILES:
        if name.endswith((".xml", ".xcu")):
            minidom.parse(os.path.join(PKG, name))  # raises if not well-formed
    version = minidom.parse(os.path.join(PKG, "description.xml")) \
        .getElementsByTagName("version")[0].getAttribute("value")
    os.makedirs(dist, exist_ok=True)
    oxt = os.path.join(dist, f"az_AZ-{version}.oxt")
    with zipfile.ZipFile(oxt, "w", zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            z.write(os.path.join(PKG, name), name)
    print(oxt)


if __name__ == "__main__":
    main(*sys.argv[1:3])
