import joblib
from features import extract_features

model = joblib.load("models/medicine_svm.pkl")

image_path = input("Enter medicine image path: ")

features = extract_features(image_path)

features = features.reshape(1, -1)

prediction = model.predict(features)

print("\nPredicted Medicine:", prediction[0])