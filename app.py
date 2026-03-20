from flask import Flask, request, send_file
from flask_cors import CORS
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from num2words import num2words
from datetime import datetime
import os

from flask import jsonify

@app.route("/customers")
def get_customers():
    return jsonify(load_customers())

@app.route("/items")
def get_items():
    return jsonify(load_items())

# -----------------------
# FILES
# -----------------------
CUSTOMER_FILE = "customers.txt"
ITEM_FILE = "items.txt"
INVOICE_FILE = "invoice_no.txt"

for file in [CUSTOMER_FILE, ITEM_FILE, INVOICE_FILE]:
    if not os.path.exists(file):
        with open(file, "w") as f:
            if file == INVOICE_FILE:
                f.write("1")

# -----------------------
# FUNCTIONS
# -----------------------
def get_invoice_no():
    try:
        with open(INVOICE_FILE, "r") as f:
            return int(f.read().strip())
    except:
        return 1

def save_invoice_no(no):
    with open(INVOICE_FILE, "w") as f:
        f.write(str(no))

def load_customers():
    customers = {}
    with open(CUSTOMER_FILE, "r") as f:
        for line in f:
            p = line.strip().split("|")
            if len(p) == 2:
                customers[p[0]] = p[1]
    return customers

def save_customer(name, address):
    customers = load_customers()
    if name and name not in customers:
        with open(CUSTOMER_FILE, "a") as f:
            f.write(f"{name}|{address}\n")

def load_items():
    items = {}
    with open(ITEM_FILE, "r") as f:
        for line in f:
            p = line.strip().split("|")
            if len(p) == 3:
                items[p[0]] = (p[1], p[2])
    return items

def save_item(desc, rate, unit):
    items = load_items()
    if desc and desc not in items:
        with open(ITEM_FILE, "a") as f:
            f.write(f"{desc}|{rate}|{unit}\n")
# -----------------------
# GET CUSTOMERS
# -----------------------
@app.route("/customers")
def get_customers():
    return load_customers()

# -----------------------
# GET ITEMS
# -----------------------
@app.route("/items")
def get_items():
    return load_items()            

# -----------------------
# PDF ROUTE
# -----------------------
@app.route("/generate", methods=["POST"])
def generate():

    data = request.json

    items = data["items"]
    customer = data.get("customer", "")
    address = data.get("address", "")

  
    # NEW ✅
    manual_invoice = data.get("invoice_no")

    if manual_invoice and str(manual_invoice).strip() != "":
        invoice_no = int(manual_invoice)
    else:
        invoice_no = get_invoice_no()
        date = data.get("date") or datetime.now().strftime("%d-%m-%Y")

        save_customer(customer, address)

    # font load
    base_dir = os.path.dirname(os.path.abspath(__file__))
    pdfmetrics.registerFont(TTFont("Verdana", os.path.join(base_dir, "verdana.ttf")))
    pdfmetrics.registerFont(TTFont("VerdanaBold", os.path.join(base_dir, "verdanab.ttf")))

    file = os.path.join(os.getcwd(), f"invoice_{invoice_no}.pdf")

    c = canvas.Canvas(file, pagesize=A4)
    width, height = A4

    # HEADER
    c.setFillColorRGB(0.25,0.45,0.75)
    c.rect(30,height-110,width-60,80,fill=1)

    center_x = 30 + (width-60)/2

    c.setFillColor(colors.white)
    c.setFont("VerdanaBold",22)
    c.drawCentredString(center_x,height-50,"G.S ENTERPRISES")

    c.setFont("Verdana",12)
    c.drawCentredString(center_x,height-70,"Plot NO-43 Ashokpura Sodala Jaipur ")

    c.setFont("Verdana",11)
    c.drawCentredString(center_x,height-85,"Mobile : 9982222711")

    c.setFont("Verdana",10)
    c.drawRightString(width-50,height-45,f"Invoice No : {invoice_no}")
    c.drawRightString(width-50,height-60,f"Date : {date}")

    # PARTY
    y = height-140

    c.setFillColor(colors.black)
    c.setFont("VerdanaBold",12)
    c.drawString(30,y,"Party Name")

    y-=20
    c.setFont("VerdanaBold",14)
    c.drawString(30,y,customer)

    y-=20
    c.setFont("Verdana",11)
    c.drawString(30,y,address)

    y-=30

    # TABLE
    table_x=[30,80,300,370,430,500,580]
    headers=["SR","Description","QTY","Unit","Rate","Amount"]

    c.setFillColorRGB(0.25,0.45,0.75)
    c.setFont("VerdanaBold",10)

    for i,h in enumerate(headers):
        c.rect(table_x[i],y-20,table_x[i+1]-table_x[i],20,fill=1)
        c.setFillColor(colors.white)
        c.drawCentredString((table_x[i]+table_x[i+1])/2,y-15,h)
        c.setFillColorRGB(0.25,0.45,0.75)

    y-=20

    total=0

    for index,item in enumerate(items,start=1):
        qty=item["qty"]
        rate=item["rate"]
        amt=qty*rate
        total+=amt

        save_item(item["item"], rate, item["unit"])

        row=[index,item["item"],qty,item["unit"],rate,amt]

        c.setFillColor(colors.black)

        for i,data in enumerate(row):
            c.rect(table_x[i],y-20,table_x[i+1]-table_x[i],20)

            text=str(data)
            if i in [4,5]:
                text=f"₹ {data}"

            if i==1:
                c.drawString(table_x[i]+5,y-15,text)
            else:
                c.drawCentredString((table_x[i]+table_x[i+1])/2,y-15,text)

        y-=20

    # TOTAL BOX
    y-=40
    box_width=320
    x_center=(width/2)-(box_width/2)

    c.setFillColorRGB(0.25,0.45,0.75)
    c.rect(x_center,y,box_width,40,fill=1)

    c.setFillColor(colors.white)
    c.setFont("VerdanaBold",16)
    c.drawCentredString(width/2,y+12,f"Grand Total ₹ {total}")

    # WORDS
    y-=60
    words=num2words(int(total)).title()+" Only"

    c.setFillColor(colors.black)
    c.setFont("VerdanaBold",12)
    c.drawString(30,y,f"Amount in Words : {words}")

    # SIGN
    c.drawString(width-180,60,"Authorized Signature")

    c.save()

    current = get_invoice_no()

    # अगर manual बड़ा है तो update करो
    if invoice_no >= current:
        save_invoice_no(invoice_no + 1)
    else:
        save_invoice_no(current)

    return send_file(file, as_attachment=True)

# -----------------------
# RUN
# -----------------------
if __name__ == "__main__":
    app.run(debug=True)
