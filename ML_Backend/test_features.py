import os
from features import extract_features

folder = "dataset/Pharmassist/raw"

for category in os.listdir(folder):
    category_path = os.path.join(folder, category)

    if os.path.isdir(category_path):
        for file in os.listdir(category_path):
            image_path = os.path.join(category_path, file)

            try:
                features = extract_features(image_path)

                print("Medicine:", category)
                print("Feature shape:", features.shape)

                break

            except Exception:
                continue

        break