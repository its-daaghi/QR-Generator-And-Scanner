from django.shortcuts import render, redirect
from .models import QrCode
import qrcode
from django.core.files.storage import FileSystemStorage
from io import BytesIO
from django.core.files.base import ContentFile
from django.conf import settings
from pathlib import Path
from PIL import Image
from pyzbar.pyzbar import decode

# Create your views here.


def generate(req):
    qr_image_url = None
    if req.method == "POST":
        m_number = req.POST.get("mobile_number")
        data = req.POST.get("qr_data")

        if not m_number or len(m_number) != 10 or not m_number.isdigit():
            return render(
                req, "scanner/generate.html", {"error": "Invalid Mobile Number"}
            )

        qr_content = f"{m_number}|{data}"
        qr = qrcode.make(qr_content)

        qr_image_io = BytesIO()

        qr.save(qr_image_io, format="PNG")
        qr_image_io.seek(0)

        qr_storage_path = settings.MEDIA_ROOT / "qr_codes"

        fs = FileSystemStorage(location=qr_storage_path, base_url="/media/qr_codes/")
        filename = f"{data}_{m_number}.png"

        qr_image_content = ContentFile(qr_image_io.read(), name=filename)

        file_path = fs.save(filename, qr_image_content)

        qr_image_url = fs.url(filename)

        QrCode.objects.create(data=data, m_number=m_number)

    return render(req, "scanner/generate.html", {"qr_image_url": qr_image_url})


def scan_qr(req):
    result = None

    if req.method == "POST" and req.FILES.get("qr_image"):
        mobile_number = req.POST.get("mobile_number")
        qr_image = req.FILES["qr_image"]

        if not mobile_number or len(mobile_number) != 10 or not mobile_number.isdigit():
            return render(
                req, "scanner/scanner.html", {"result": "Invalid Mobile Number"}
            )

        fs = FileSystemStorage()
        filename = fs.save(qr_image.name, qr_image)
        image_path = Path(fs.location) / filename

        try:
            image = Image.open(image_path).convert("RGB")
            decoded_objects = decode(image)

            if not decoded_objects:
                return render(
                    req,
                    "scanner/scanner.html",
                    {"result": "No QR Code detected in the image"},
                )

            qr_content = decoded_objects[0].data.decode("utf-8").strip()

            parts = qr_content.split("|")
            if len(parts) != 2:
                return render(
                    req, "scanner/scanner.html", {"result": "Invalid QR Code format"}
                )

            qr_data, qr_m_number = parts

            if qr_m_number != mobile_number:
                return render(
                    req,
                    "scanner/scanner.html",
                    {"result": "Mobile number does not match QR Code"},
                )

            qr_entry = QrCode.objects.filter(data=qr_data, m_number=qr_m_number).first()

            if qr_entry:
                qr_entry.delete()
                result = "✅ Scan Success: Valid QR Code"
            else:
                result = "❌ Scan Failed: QR Code not found"

        except Exception as e:
            result = f"Error processing image: {e}"

        finally:
            if image_path.exists():
                image_path.unlink()

        return render(req, "scanner/scanner.html", {"result": result})

    return render(req, "scanner/scanner.html")
