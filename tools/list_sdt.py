# -*- coding: utf-8 -*-
import zipfile
import xml.etree.ElementTree as ET

z = zipfile.ZipFile(r"C:\Users\nikol\OneDrive\Desktop\учеб 11\Otchyot o vyipolnenii proekta.docx")
root = ET.fromstring(z.read("word/document.xml"))
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
n = 0
for sdt in root.iter(W + "sdt"):
    pr = sdt.find(W + "sdtPr")
    tag = pr.find(W + "tag")
    alias = pr.find(W + "alias")
    tval = tag.get(W + "val") if tag is not None else ""
    aval = alias.get(W + "val") if alias is not None else ""
    texts = []
    content = sdt.find(W + "sdtContent")
    if content is not None:
        for t in content.iter(W + "t"):
            if t.text:
                texts.append(t.text)
    joined = " ".join(texts).replace("\n", " ")
    print(f"{n}|{tval}|{aval}|{joined[:100]}")
    n += 1
print("TOTAL", n)
