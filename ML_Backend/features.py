import numpy as np
from PIL import Image
from skimage.feature import hog
from skimage.color import rgb2gray

def extract_features(image_path):

    image = Image.open(image_path).convert("RGB")
    image = image.resize((128, 128))

    image = np.array(image)

    gray = rgb2gray(image)

    hog_features = hog(
        gray,
        orientations=9,
        pixels_per_cell=(8, 8),
        cells_per_block=(2, 2)
    )

    color_features = []

    for i in range(3):
        hist = np.histogram(
            image[:, :, i],
            bins=16,
            range=(0, 256),
            density=True
        )[0]

        color_features.extend(hist)

    features = np.concatenate([hog_features, color_features])

    return features