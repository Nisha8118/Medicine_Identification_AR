import requests

url = "http://127.0.0.1:5000/predict"

image_path = "dataset/Pharmassist/raw/Acemiz/Image_1_jpg.rf.4b1b51358e048d5f3d7a7953d8b608f5.jpg"

with open(image_path, "rb") as image:
    files = {"image": image}
    response = requests.post(url, files=files)

print("API Response:")
print(response.json())