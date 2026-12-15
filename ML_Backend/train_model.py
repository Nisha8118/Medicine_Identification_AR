import os
import numpy as np
import joblib

from features import extract_features
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score, classification_report

dataset_path = "dataset/Pharmassist/raw"

selected_classes = [
    "Acemiz",
    "Meftal 250 DT",
    "Melecobalamine",
    "Montair",
    "Zincovit"
]

X = []
y = []

for medicine in selected_classes:

    folder_path = os.path.join(dataset_path, medicine)

    if not os.path.isdir(folder_path):
        print("Folder not found:", medicine)
        continue

    for image_name in os.listdir(folder_path):

        image_path = os.path.join(folder_path, image_name)

        try:
            features = extract_features(image_path)
            X.append(features)
            y.append(medicine)

        except Exception:
            print("Skipped:", image_name)

X = np.array(X)
y = np.array(y)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

model = make_pipeline(
    StandardScaler(),
    LinearSVC(class_weight="balanced", max_iter=5000)
)

model.fit(X_train, y_train)

predictions = model.predict(X_test)

print("Accuracy:", accuracy_score(y_test, predictions))

print(classification_report(y_test, predictions))

os.makedirs("models", exist_ok=True)

joblib.dump(model, "models/medicine_svm.pkl")

print("Model trained and saved successfully!")